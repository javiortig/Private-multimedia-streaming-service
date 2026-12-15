"""Conserva peticiones y suscripciones de invitados en SQLite privado.

Las fichas de Seerr tienen una clave por TMDB y temporada. Las entradas
por título conservan lo declarado por el invitado y pueden seguir una ficha
identificada de forma inequívoca. Solo se exponen las filas de su cuenta.
"""

from contextlib import closing, contextmanager
import re
import sqlite3
import unicodedata


def normalizar(titulo):
    """Normaliza títulos conservando acentos y distinciones entre palabras."""
    return " ".join(unicodedata.normalize("NFKC", titulo).casefold().split())


@contextmanager
def abrir(ruta):
    """Abre una transacción con esquema H6 y cierra la conexión al terminar."""
    with closing(sqlite3.connect(ruta, timeout=30)) as db, db:
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE IF NOT EXISTS fichas (
                tipo TEXT NOT NULL, tmdb INTEGER NOT NULL, temporada INTEGER NOT NULL,
                titulo TEXT NOT NULL, alias TEXT NOT NULL, anio INTEGER,
                estado TEXT NOT NULL DEFAULT 'edicion', detalle TEXT, item TEXT,
                PRIMARY KEY (tipo, tmdb, temporada)
            );
            CREATE TABLE IF NOT EXISTS seguidores (
                usuario TEXT NOT NULL, tipo TEXT NOT NULL, tmdb INTEGER NOT NULL,
                temporada INTEGER NOT NULL, PRIMARY KEY (usuario, tipo, tmdb, temporada)
            );
            CREATE TABLE IF NOT EXISTS entradas (
                usuario TEXT NOT NULL, tipo TEXT NOT NULL, titulo TEXT NOT NULL,
                normal TEXT NOT NULL, anio INTEGER NOT NULL, temporada INTEGER NOT NULL,
                tmdb INTEGER, PRIMARY KEY (usuario, tipo, normal, anio, temporada)
            );
            CREATE TABLE IF NOT EXISTS peliculas (
                tmdb INTEGER PRIMARY KEY, sha TEXT NOT NULL, comando INTEGER
            );
            CREATE TABLE IF NOT EXISTS control (
                clave TEXT PRIMARY KEY, instante REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS descartes (
                tmdb INTEGER NOT NULL, sha TEXT NOT NULL, PRIMARY KEY (tmdb, sha)
            );
        """)
        yield db


def registrar(db, usuario, formulario):
    """Valida la entrada de invitado y la conserva una sola vez por identidad."""
    titulo = formulario.get("titulo", "").strip()
    tipo = formulario.get("tipo", "")
    anio = formulario.get("anio", "").strip()
    temporada = formulario.get("temporada", "").strip()
    if not 1 <= len(titulo) <= 200 or tipo not in ("movie", "tv"):
        raise ValueError("Escribe un título y elige película o serie.")
    if anio and not re.fullmatch(r"[1-9][0-9]{3}", anio):
        raise ValueError("Indica el año con cuatro cifras.")
    if tipo == "tv" and not re.fullmatch(r"0|[1-9][0-9]{0,2}", temporada):
        raise ValueError("Indica una temporada entre 0 y 999.")
    if tipo == "movie" and temporada:
        raise ValueError("La temporada solo corresponde a las series.")
    db.execute("""
        INSERT OR IGNORE INTO entradas (usuario, tipo, titulo, normal, anio, temporada)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (usuario, tipo, titulo, normalizar(titulo), int(anio or 0), int(temporada or 0)))
    enlazar(db)


def enlazar(db):
    """Asocia entradas a fichas ya aprobadas por título exacto y año conocido."""
    pendientes = db.execute("SELECT * FROM entradas WHERE tmdb IS NULL AND anio > 0").fetchall()
    for fila in pendientes:
        clave = (fila["tipo"], fila["temporada"], fila["anio"], fila["normal"])
        fichas = db.execute("""
            SELECT tmdb, titulo, alias FROM fichas
            WHERE tipo = ? AND temporada = ? AND anio = ?
        """, clave[:3]).fetchall()
        coincidencias = [ficha for ficha in fichas
                         if fila["normal"] in (ficha["alias"], normalizar(ficha["titulo"]))]
        if len(coincidencias) == 1:
            db.execute("""
                UPDATE entradas SET tmdb = ? WHERE tipo = ? AND temporada = ? AND anio = ? AND normal = ?
            """, (coincidencias[0]["tmdb"], *clave))


def de_invitado(db, usuario):
    """Devuelve las peticiones vistas por la cuenta, con estado e ítem reproducible."""
    return db.execute("""
        SELECT f.tipo, f.titulo, f.anio, f.temporada, f.estado, f.detalle, f.item
        FROM seguidores AS s JOIN fichas AS f USING (tipo, tmdb, temporada)
        WHERE s.usuario = ?
        UNION
        SELECT e.tipo, COALESCE(f.titulo, e.titulo), COALESCE(f.anio, NULLIF(e.anio, 0)),
               e.temporada, COALESCE(f.estado, 'identificacion'), f.detalle, f.item
        FROM entradas AS e LEFT JOIN fichas AS f USING (tipo, tmdb, temporada)
        WHERE e.usuario = ?
        ORDER BY titulo, temporada
    """, (usuario, usuario)).fetchall()
