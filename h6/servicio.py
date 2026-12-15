"""Revisa las peticiones de Seerr, adquiere ediciones y publica su estado.

El lanzador fija la instancia H6. `configurar` prepara los gestores,
`paso` reconcilia una vez y `servir` repite los pasos mientras atiende
el formulario de invitados. El inventario HTTPS vive en ediciones.json.
"""

import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
from urllib.error import HTTPError, URLError

from coordinator.integracion import coordinar

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from reproductor import LOCAL, accounts, check, session
from solicitudes import APPROVED, GUEST_PERMISSIONS, admin_seerr
from h3.fuente import ACTUAL
from h3.puente import COMPLETED, episodios_de_jellyfin, progreso_activo

from . import ediciones, gestores, peticiones


DB = LOCAL / "peticiones.sqlite"
ESTADOS_ACTIVOS = (APPROVED, COMPLETED)


@contextmanager
def servicios():
    """Abre sesiones administrativas de la instancia privada para la reconciliación."""
    check(LOCAL.parent == ROOT / ".local/h6" and
          os.getenv("COMPOSE_PROJECT_NAME") == f"multimedia-h6-{LOCAL.name}",
          "Usa scripts/laboratorio-h6 para utilizar sus bases y gestores aislados.")
    password = accounts()["admin"]
    with session("admin", password, f"h6-coordinador-{uuid.uuid4().hex}") as jellyfin:
        seerr, _ = admin_seerr(jellyfin, password)
        yield jellyfin, seerr


def aprobaciones(seerr):
    """Recorre las páginas de solicitudes para revelar solo aprobaciones estándar."""
    check(not seerr.json("/settings/sonarr"), "Seerr no puede conectar directamente a Sonarr en H6.")
    take, skip = 50, 0
    while True:
        page = seerr.json(f"/request?take={take}&skip={skip}&filter=all")
        for fila in page["results"]:
            if not fila["is4k"] and fila["status"] in ESTADOS_ACTIVOS and fila["type"] in ("movie", "tv"):
                yield fila
        skip += take
        if skip >= page["pageInfo"]["results"]:
            break


def sincronizar(seerr):
    """Registra las aprobaciones por identidad de catálogo y devuelve trabajo por obra."""
    fichas = {}
    series = {}
    detalles = {}
    for fila in aprobaciones(seerr):
        tipo = fila["type"]
        tmdb = fila["media"]["tmdbId"]
        clave = (tipo, tmdb)
        if clave not in detalles:
            detalles[clave] = seerr.json(f"/{tipo}/{tmdb}")
        detalle = detalles[clave]
        titulo = detalle.get("title") or detalle["name"]
        original = detalle.get("originalTitle") or detalle.get("originalName") or titulo
        fecha = detalle.get("releaseDate") or detalle.get("firstAirDate") or ""
        anio = int(fecha[:4]) if fecha[:4].isdigit() else None
        solicitante = fila["requestedBy"]
        usuario = solicitante.get("jellyfinUserId")
        if not usuario:
            usuario = seerr.json(f"/user/{solicitante['id']}").get("jellyfinUserId")
        temporadas = [0] if tipo == "movie" else [
            r["seasonNumber"] for r in fila["seasons"] if r["status"] in ESTADOS_ACTIVOS
        ]
        tvdb = fila["media"].get("tvdbId") or (detalle.get("externalIds") or {}).get("tvdbId")
        with peticiones.abrir(DB) as db:
            for temporada in temporadas:
                obra = (tipo, tmdb, temporada)
                fichas[obra] = titulo
                db.execute("""
                    INSERT INTO fichas (tipo, tmdb, temporada, titulo, alias, anio) VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT (tipo, tmdb, temporada) DO UPDATE
                    SET titulo = excluded.titulo, alias = excluded.alias, anio = excluded.anio
                """, (*obra, titulo, peticiones.normalizar(original), anio))
                if usuario:
                    db.execute("INSERT OR IGNORE INTO seguidores VALUES (?, ?, ?, ?)",
                               (usuario.replace("-", "").lower(), *obra))
                if tipo == "tv" and tvdb:
                    series[obra] = int(tvdb)
            peticiones.enlazar(db)
    return fichas, series


def identificar(jellyfin, seerr, ofertas):
    """Tramita entradas libres con correspondencia exacta en las fuentes H6.

    Compara título y año con la edición y la ficha de Seerr, comprueba los
    permisos actuales del invitado y encarga la solicitud bajo esa identidad.
    El registro libre se conserva y se enlaza cuando Seerr confirma la ficha.
    """
    candidatos = {("tv", peticiones.normalizar(ACTUAL.titulo), ACTUAL.anio): {ACTUAL.tmdb}}
    for tmdb, variantes in ofertas.items():
        for fila in variantes:
            if type(fila.get("anio")) is int:
                clave = ("movie", peticiones.normalizar(fila["titulo"]), fila["anio"])
                candidatos.setdefault(clave, set()).add(tmdb)
    with peticiones.abrir(DB) as db:
        pendientes = db.execute("SELECT * FROM entradas WHERE tmdb IS NULL AND anio > 0").fetchall()
    usuarios = None
    for fila in pendientes:
        tipo, temporada = fila["tipo"], fila["temporada"]
        ids = candidatos.get((tipo, fila["normal"], fila["anio"]), set())
        if len(ids) != 1:
            continue
        tmdb, = ids
        try:
            detalles = seerr.json(f"/{tipo}/{tmdb}")
        except HTTPError as error:
            if error.code == 404:
                continue
            raise
        titulos = [detalles.get(k) for k in ("title", "originalTitle", "name", "originalName")]
        fecha = detalles.get("releaseDate") or detalles.get("firstAirDate") or ""
        if (fila["normal"] not in {peticiones.normalizar(t) for t in titulos if t}
                or str(fila["anio"]) != fecha[:4]):
            continue
        if tipo == "tv" and not any(
            t["seasonNumber"] == temporada for t in detalles.get("seasons", [])
        ):
            continue
        if usuarios is None:
            usuarios = {user["Id"].replace("-", "").lower() for user in jellyfin.json("/Users")
                        if user["Policy"]["IsHidden"] and not user["Policy"]["IsDisabled"]
                        and not user["Policy"]["IsAdministrator"]}
        if fila["usuario"] not in usuarios:
            continue
        try:
            remitente = seerr.json(f"/user/jellyfin/{fila['usuario']}")
        except HTTPError as error:
            if error.code == 404:
                continue
            raise
        if remitente["permissions"] & GUEST_PERMISSIONS != GUEST_PERMISSIONS:
            continue
        solicitudes = [r for r in (detalles.get("mediaInfo") or {}).get("requests", [])
                       if not r["is4k"] and r["status"] in ESTADOS_ACTIVOS]
        if tipo == "tv":
            solicitudes = [r for r in solicitudes if any(
                t["seasonNumber"] == temporada and t["status"] in ESTADOS_ACTIVOS for t in r["seasons"]
            )]
        if not solicitudes:
            cuerpo = {"mediaId": tmdb, "mediaType": tipo, "is4k": False, "userId": remitente["id"]}
            if tipo == "tv":
                cuerpo["seasons"] = [temporada]
            try:
                registro = seerr.json("/request", "POST", cuerpo)
            except HTTPError as error:
                if error.code not in (404, 409):
                    raise
                continue
            if registro.get("status") not in ESTADOS_ACTIVOS:
                # Si Seerr recibió otra petición entre GET y POST la próxima
                # reconciliación debe observar la original antes de enlazar.
                continue
        with peticiones.abrir(DB) as db:
            db.execute("""
                UPDATE entradas SET tmdb = ?
                WHERE usuario = ? AND tipo = ? AND normal = ? AND anio = ? AND temporada = ?
            """, (tmdb, fila["usuario"], tipo, fila["normal"], fila["anio"], temporada))


def mostrar(obra, estado, detalle=None, item=None):
    """Publica el estado visible y, cuando existe, el identificador de reproducción."""
    with peticiones.abrir(DB) as db:
        db.execute("""UPDATE fichas SET estado = ?, detalle = ?, item = ?
                      WHERE tipo = ? AND tmdb = ? AND temporada = ?""",
                   (estado, detalle, item, *obra))


def pelicula_indexada(jellyfin, tmdb):
    """Obtiene el ítem de Jellyfin con fuente multimedia para el TMDB exacto."""
    consulta = jellyfin.json("/Items", Recursive="true", IncludeItemTypes="Movie",
                             AnyProviderIdEquals=f"Tmdb.{tmdb}", Fields="ProviderIds,MediaSources")
    return next((fila["Id"] for fila in consulta["Items"] if fila.get("MediaSources") and
                 any(k.lower() == "tmdb" and str(v) == str(tmdb) for k, v in fila["ProviderIds"].items())), None)


def escanear(jellyfin):
    """Solicita una lectura de biblioteca, como máximo una vez cada 20 segundos."""
    with peticiones.abrir(DB) as db:
        marca = db.execute("SELECT instante FROM control WHERE clave = 'escaneo'").fetchone()
        ahora = time.time()
        if marca and ahora - marca["instante"] < 20:
            return
        jellyfin.json("/Library/Refresh", "POST")
        db.execute("INSERT OR REPLACE INTO control VALUES ('escaneo', ?)", (ahora,))


def pelicula(jellyfin, api, obra, movie, ofertas):
    """Reutiliza la película importada o descarga y ordena una edición HTTPS por identidad."""
    tmdb = obra[1]
    item = pelicula_indexada(jellyfin, tmdb)
    if item:
        mostrar(obra, "disponible", item=item)
        return
    if movie and movie["hasFile"]:
        mostrar(obra, "cola", "Jellyfin está incorporando el archivo.")
        escanear(jellyfin)
        return
    with peticiones.abrir(DB) as db:
        anterior = db.execute("SELECT * FROM peliculas WHERE tmdb = ?", (tmdb,)).fetchone()
        if anterior and anterior["comando"]:
            try:
                estado = api(f"command/{anterior['comando']}")["status"]
            except gestores.descargas.ErrorAPI as error:
                if error.codigo != 404:
                    raise
                estado = "eliminado"
            if estado in ("queued", "started"):
                mostrar(obra, "cola", "Radarr está importando la edición.")
                return
            db.execute("INSERT OR IGNORE INTO descartes VALUES (?, ?)", (tmdb, anterior["sha"]))
            db.execute("DELETE FROM peliculas WHERE tmdb = ?", (tmdb,))
        descartes = {fila["sha"] for fila in db.execute("SELECT sha FROM descartes WHERE tmdb = ?", (tmdb,))}
    edicion = next((fila for fila in ofertas if fila["sha256"] not in descartes), None)
    if edicion is None:
        detalle = "Las ediciones anteriores no se pudieron importar." if descartes else None
        mostrar(obra, "edicion", detalle)
        return
    if movie is None:
        mostrar(obra, "cola", "Radarr está incorporando la ficha.")
        return
    mostrar(obra, "cola", "Descarga HTTPS e importación en Radarr.")
    with peticiones.abrir(DB) as db:
        db.execute("INSERT OR REPLACE INTO peliculas (tmdb, sha, comando) VALUES (?, ?, NULL)",
                   (tmdb, edicion["sha256"]))
    ruta = ediciones.preparar(LOCAL, edicion, gestores.RESERVA)
    comando = gestores.orden_importacion(api, movie, ruta)
    with peticiones.abrir(DB) as db:
        db.execute("UPDATE peliculas SET comando = ? WHERE tmdb = ?", (comando, tmdb))


def temporadas(jellyfin, ids):
    """Coordina las series aprobadas y calcula la disponibilidad por temporada."""
    aprobadas = [{"series": tvdb, "season": obra[2]} for obra, tvdb in ids.items()]
    if not aprobadas:
        return None
    gestor = gestores.Series(aprobadas)
    catalogo = gestor.catalogo()
    biblioteca = episodios_de_jellyfin(jellyfin, catalogo)
    eventos = progreso_activo(jellyfin, biblioteca)
    cola = gestor.cola()
    resultado = coordinar(LOCAL / "coordinador.sqlite", catalogo, aprobadas, cola, eventos, gestor)
    pendientes = cola | set(resultado["uncertain"]) | {
        episodio for orden in resultado["orders"] for episodio in orden["episode_ids"]
    }
    disponibles = {posicion[0]: item for item, posicion in biblioteca.items()}
    if any(fila["has_file"] and fila["id"] not in disponibles for fila in catalogo):
        escanear(jellyfin)
    for obra, tvdb in ids.items():
        episodios = sorted(
            (fila for fila in catalogo if (fila["series"], fila["season"]) == (tvdb, obra[2]) and fila["aired"]),
            key=lambda fila: fila["number"],
        )
        visibles = [disponibles[fila["id"]] for fila in episodios if fila["id"] in disponibles]
        if visibles:
            mostrar(obra, "disponible", f"{len(visibles)} de {len(episodios)} episodios emitidos.", visibles[0])
        elif any(fila["has_file"] or fila["id"] in pendientes for fila in episodios):
            mostrar(obra, "cola")
        else:
            mostrar(obra, "edicion")
    return resultado


def paso(jellyfin, seerr):
    """Reconcilia importaciones y reservas bajo un bloqueo de la instancia."""
    with (LOCAL / "servicio.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ofertas = ediciones.cargar(LOCAL / "ediciones.json")
        identificar(jellyfin, seerr, ofertas)
        fichas, ids = sincronizar(seerr)
        for obra in fichas:
            if obra[0] == "tv" and obra not in ids:
                mostrar(obra, "identificacion", "La ficha de serie todavía no tiene correspondencia con Sonarr.")
        resultado = temporadas(jellyfin, ids)
        api, _ = gestores.radarr()
        peliculas = {movie["tmdbId"]: movie for movie in api("movie")}
        for obra in fichas:
            if obra[0] == "movie":
                try:
                    pelicula(jellyfin, api, obra, peliculas.get(obra[1]), ofertas.get(obra[1], []))
                except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                    mostrar(obra, "edicion", "La edición no se pudo descargar o importar. El servicio reintentará.")
                    print(f"Radarr H6 ({obra[1]}): {error}", file=sys.stderr, flush=True)
        return resultado


def bucle():
    """Actualiza el estado cada pocos segundos y se recupera de fallos transitorios."""
    while True:
        try:
            with servicios() as (jellyfin, seerr):
                while True:
                    paso(jellyfin, seerr)
                    time.sleep(4)
        except (RuntimeError, ValueError, OSError, URLError) as error:
            print(f"H6: {error}", file=sys.stderr, flush=True)
            time.sleep(4)


def main():
    """Ejecuta la acción elegida desde el lanzador H6."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=("configurar", "paso", "servir"))
    args = parser.parse_args()
    if args.accion == "servir":
        from .web import servir
        servir(bucle)
    else:
        with servicios() as (jellyfin, seerr):
            if args.accion == "configurar":
                gestores.configurar(seerr)
                gestores.sembrar_fuente()
            else:
                print(json.dumps(paso(jellyfin, seerr), ensure_ascii=False))


if __name__ == "__main__":
    main()
