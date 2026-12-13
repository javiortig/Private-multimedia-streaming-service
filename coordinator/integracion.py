"""Coordina la precarga con una instantánea del catálogo y un adaptador Sonarr.

Usa una base SQLite dedicada para conservar las ventanas y reservar la edición
con su cobertura antes de llamar a Sonarr. Devuelve evidencia serializable a
JSON sin exponer los datos de conexión del adaptador.
"""

import sqlite3
from contextlib import closing

from .simulacion import (
    aired_approved_episode_ids,
    create_playback_table,
    next_episode_ids,
    record_progress,
    snapshot_constraints,
    validated_catalog,
)


def _crear_tablas(db):
    """Inicializa el estado de integración y rechaza las bases de simulación."""
    if db.execute("SELECT 1 FROM sqlite_schema WHERE name = 'orders'").fetchone():
        raise ValueError("La integración requiere una base distinta de la simulación")
    create_playback_table(db)
    db.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            release_id TEXT NOT NULL PRIMARY KEY,
            info_hash TEXT COLLATE NOCASE UNIQUE,
            status TEXT NOT NULL CHECK (status IN ('uncertain', 'submitted'))
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS attempt_episodes (
            episode_id INTEGER PRIMARY KEY,
            release_id TEXT NOT NULL REFERENCES attempts (release_id),
            observed INTEGER NOT NULL DEFAULT 0
        )
    """)


def _primeros_emitidos(catalogo, elegibles):
    """Devuelve el primer episodio emitido en orden numérico de cada temporada aprobada."""
    primeros = {}
    for episodio in sorted((catalogo[ep] for ep in elegibles), key=lambda ep: ep["number"]):
        primeros.setdefault((episodio["series"], episodio["season"]), episodio["id"])
    return set(primeros.values())


def _pendientes(db, catalogo, primeros, admisibles):
    """Reúne los arranques y las ventanas, excluyendo lo disponible o reservado."""
    reservas = {episode_id for (episode_id,) in db.execute("SELECT episode_id FROM attempt_episodes")}
    return ((primeros | next_episode_ids(db, catalogo)) & admisibles) - reservas


def _reconciliar(db, catalogo, sonarr):
    """Marca los episodios ambiguos acreditados por importación o por la edición en Sonarr.

    Devuelve los IDs reconciliados en esta transacción. Una confirmación
    parcial conserva el resto de episodios en revisión, y toda reserva sigue
    vigente incluso si su evidencia desaparece de instantáneas posteriores.
    """
    archivos = {episode_id for episode_id, episodio in catalogo.items() if episodio["has_file"]}
    intentos = db.execute("""
        SELECT release_id, info_hash FROM attempts AS a
        WHERE status = 'uncertain' AND EXISTS (
            SELECT 1 FROM attempt_episodes AS e WHERE e.release_id = a.release_id AND e.observed = 0
        )
        ORDER BY release_id
    """).fetchall()
    reconciliados = []
    for release_id, info_hash in intentos:
        cobertura = db.execute("""
            SELECT episode_id, observed FROM attempt_episodes WHERE release_id = ? ORDER BY episode_id
        """, (release_id,)).fetchall()
        pendientes = {episode_id for episode_id, observado in cobertura if not observado}
        observados = pendientes & archivos
        if pendientes - observados:
            edicion = {
                "id": release_id,
                "info_hash": info_hash,
                "episode_ids": [episode_id for episode_id, _ in cobertura],
            }
            observados.update(pendientes.intersection(sonarr.observados(edicion)))
        db.executemany(
            "UPDATE attempt_episodes SET observed = 1 WHERE episode_id = ?",
            ((episode_id,) for episode_id in observados),
        )
        reconciliados.extend(observados)
    return sorted(reconciliados)


def _reservar(db, episodio, ediciones, pendientes):
    """Registra el primer candidato de cobertura íntegramente elegible, si existe.

    Devuelve la edición y sus IDs ordenados para el envío posterior al commit.
    La reserva ocupa el ID, el hash conocido y cada uno de los episodios.
    """
    for edicion in ediciones:
        release_id = edicion.get("id")
        cobertura = edicion.get("episode_ids")
        if not isinstance(release_id, str) or not release_id:
            continue
        if not isinstance(cobertura, (list, tuple, set, frozenset)):
            continue
        if any(type(episode_id) is not int for episode_id in cobertura):
            continue
        cobertura = set(cobertura)
        if episodio not in cobertura or not cobertura.issubset(pendientes):
            continue

        insertado = db.execute("""
            INSERT INTO attempts (release_id, info_hash, status) VALUES (?, ?, 'uncertain')
            ON CONFLICT DO NOTHING
        """, (release_id, edicion.get("info_hash") or None))
        if not insertado.rowcount:
            continue
        episode_ids = sorted(cobertura)
        db.executemany(
            "INSERT INTO attempt_episodes (episode_id, release_id) VALUES (?, ?)",
            ((episode_id, release_id) for episode_id in episode_ids),
        )
        return edicion, episode_ids
    return None


def _enviar(db, sonarr, edicion):
    """Envía una reserva persistida y devuelve el resultado del intento de POST.

    Mantiene el estado incierto ante excepciones del adaptador. Si otro
    proceso ya observó parte de esta edición, devuelve None sin enviar.
    """
    with db:
        # La búsqueda de otro coordinador no puede sustituir la edición en la
        # caché de Sonarr entre la revalidación del adaptador y el POST.
        db.execute("BEGIN IMMEDIATE")
        if db.execute("""
            SELECT 1 FROM attempt_episodes WHERE release_id = ? AND observed = 1
        """, (edicion["id"],)).fetchone():
            return None
        try:
            sonarr.solicitar(edicion)
        except Exception:
            return "uncertain"
        db.execute("UPDATE attempts SET status = 'submitted' WHERE release_id = ?", (edicion["id"],))
    return "submitted"


def coordinar(db_path, episodes, approved, queued, events, sonarr):
    """Procesa una instantánea y devuelve órdenes, pendientes e incertidumbre.

    `episodes`, `approved`, `queued` y `events` usan el formato de la
    simulación. Los IDs de episodio son los de Sonarr. `db_path` identifica
    una base dedicada a esta instancia de Sonarr, compartida entre ejecuciones
    y separada de la simulación.

    `sonarr.ediciones(episode_id)` devuelve candidatos por orden de preferencia
    con `id`, `episode_ids` e `info_hash` opcional. `sonarr.solicitar(edicion)`
    retorna tras confirmar el POST o lanza si falla. `sonarr.observados(edicion)`
    recibe esos tres campos y devuelve IDs acreditados por cola o historial.
    Se propagan los errores de lectura del adaptador y de SQLite.

    `orders` registra los intentos nuevos, `pending` los episodios admisibles
    sin reserva, `uncertain` los reservados sin confirmación y `reconciled`
    los que esta ejecución acreditó tras un intento sin respuesta confirmada.
    """
    events = list(events)
    catalogo = validated_catalog({"episodes": episodes, "events": events})
    temporadas, disponibles = snapshot_constraints(catalogo, approved, queued)
    elegibles = aired_approved_episode_ids(catalogo, temporadas)
    primeros = _primeros_emitidos(catalogo, elegibles)
    admisibles = elegibles - disponibles
    orders = []

    with closing(sqlite3.connect(db_path, timeout=30)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            db.execute("BEGIN IMMEDIATE")
            _crear_tablas(db)
            record_progress(db, events, catalogo)
            reconciled = _reconciliar(db, catalogo, sonarr)
            buscar = sorted(_pendientes(db, catalogo, primeros, admisibles))

        for episode_id in buscar:
            with db:
                db.execute("BEGIN IMMEDIATE")
                # Otro proceso pudo cambiar el progreso o registrar una reserva tras la última búsqueda.
                pendientes = _pendientes(db, catalogo, primeros, admisibles)
                if episode_id not in pendientes:
                    continue
                reserva = _reservar(db, episode_id, sonarr.ediciones(episode_id), pendientes)
            # Tras el commit, una caída conserva la reserva aunque el POST quede sin respuesta.
            if reserva is not None:
                edicion, episode_ids = reserva
                status = _enviar(db, sonarr, edicion)
                if status is not None:
                    orders.append({"release": edicion["id"], "episode_ids": episode_ids, "status": status})

        with db:
            db.execute("BEGIN")
            pending = sorted(_pendientes(db, catalogo, primeros, admisibles))
            uncertain = [episode_id for (episode_id,) in db.execute("""
                SELECT e.episode_id FROM attempt_episodes AS e
                JOIN attempts AS a ON e.release_id = a.release_id
                WHERE a.status = 'uncertain' AND e.observed = 0
                ORDER BY e.episode_id
            """)]
    return {"orders": orders, "pending": pending, "uncertain": uncertain, "reconciled": reconciled}
