# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.66.0"]
# ///
"""Mide el origen y verifica de forma independiente el destino del ensayo H5.

Lo invoca h5.restauracion con las rutas y puertos de una instancia H5.
La revisión del destino deshabilita a Ana después de acreditar la copia.
"""

from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit

from playwright.sync_api import Error as BrowserError, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from h3.aceptacion import progreso, subprocess_puente
from h3.puente import LOCAL, accounts, episodios_de_jellyfin, exigir_laboratorio, session, sonarr
from moonfin_browser import guest_session
from reproductor import Client, check, movie, wait_for
from solicitudes import PROXY, admin_seerr, connect_guest


TICKS = 650_000_000
TITULO = 2316
AUTORIZADA = [1]
POLITICA = ("IsHidden", "IsAdministrator", "IsDisabled", "EnableContentDeletion", "EnableContentDownloading")


def sqlite():
    """Comprueba la integridad y lee las filas de negocio sin escribir en SQLite."""
    uri = (LOCAL / "coordinador.sqlite").as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        check(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "SQLite no pasó integrity_check.")
        return {
            tabla: [list(row) for row in db.execute(f"SELECT * FROM {tabla} ORDER BY 1, 2")]
            for tabla in ("playback", "attempts", "attempt_episodes")
        }


def solicitud(guest, user_id, seerr):
    """Comprueba la autoría, la temporada y el estado de la petición que ve Ana."""
    registros = seerr.json("/request?take=50&skip=0&filter=all")["results"]
    elegidas = [r for r in registros if r["type"] == "tv" and r["media"]["tmdbId"] == TITULO]
    check(len(elegidas) == 1, "El ensayo debe tener una única petición de temporada.")
    registro = guest.json(f"{PROXY}/request/{elegidas[0]['id']}")
    check(registro["requestedBy"]["id"] == user_id and registro["status"] in (2, 5),
          "La petición recuperada debe estar aprobada y pertenecer a la invitada.")
    temporadas = [[fila["seasonNumber"], fila["status"]] for fila in registro["seasons"]]
    check([n for n, _ in temporadas] == AUTORIZADA, "La petición contiene otra temporada.")
    return {"id": registro["id"], "autor": user_id, "estado": registro["status"], "temporadas": temporadas}


def medir(credenciales, *, preparar=False):
    """Mide identidades, petición, progreso de Jellyfin y órdenes de Sonarr."""
    with session("admin", credenciales["admin"], "h5-admin") as admin, \
         session("ana", credenciales["ana"], "h5-medicion-ana") as ana, \
         session("luis", credenciales["luis"], "h5-medicion-luis") as luis:
        seerr, _ = admin_seerr(admin, credenciales["admin"])
        ana_id = connect_guest(ana, "ana", credenciales["ana"])
        persona = ana.json("/Users/Me")
        archivo = wait_for("la película sintética de H5", lambda: movie(ana))
        item = archivo["Id"]
        ruta = f"/UserItems/{item}/UserData"
        if preparar:
            evento = {"ItemId": item, "MediaSourceId": archivo["MediaSources"][0]["Id"],
                      "CanSeek": True, "PlayMethod": "DirectPlay", "PlaySessionId": "h5-verificacion"}
            ana.json("/Sessions/Playing", "POST", {**evento, "PositionTicks": 0})
            ana.json("/Sessions/Playing/Progress", "POST", {**evento, "PositionTicks": TICKS})
            ana.json("/Sessions/Playing/Stopped", "POST", {**evento, "PositionTicks": TICKS})
            wait_for("el progreso de Ana persistido", lambda: ana.json(ruta)["PlaybackPositionTicks"] == TICKS, 15)
        capturas = sorted(sonarr.conectar().capturas(), key=lambda fila: fila["historial"])
        return {
            "usuario": {"id": persona["Id"], "nombre": persona["Name"],
                        "politica": {key: persona["Policy"][key] for key in POLITICA}},
            "solicitud": solicitud(ana, ana_id, seerr),
            "progreso": {"item": item, "ticks": ana.json(ruta)["PlaybackPositionTicks"],
                         "ticks_luis": luis.json(ruta)["PlaybackPositionTicks"]},
            "coordinador": sqlite(),
            "capturas": capturas,
        }


def navegador(credenciales, antes, entrada):
    """Inicia Firefox con un perfil limpio y verifica la reanudación a 65 segundos."""
    with sync_playwright() as playwright, playwright.firefox.launch() as browser:
        page = browser.new_page(locale="es-ES", viewport={"width": 1365, "height": 900})
        page.set_default_timeout(30_000)
        with guest_session(page, entrada, "ana", credenciales["ana"]) as login:
            check(login["User"]["Id"] == antes["usuario"]["id"], "Firefox inició sesión con otra identidad.")
            skip = page.get_by_role("button", name="Omitir la configuración", exact=True)
            movies = page.get_by_role("button", name="Películas", exact=True)
            skip.or_(movies).first.wait_for()
            if skip.is_visible():
                skip.click()
            movies.click()
            page.get_by_role("group", name=re.compile(r"^Laboratorio 2026")).click()
            reanudar = page.get_by_role("button", name=re.compile(r"^Reanudar desde"))
            with page.expect_response(lambda response: urlsplit(response.url).path.endswith("/PlaybackInfo")) as info:
                reanudar.evaluate("control => control.click()")
            check(info.value.ok and antes["progreso"]["item"] in urlsplit(info.value.url).path,
                  "Moonfin no reanudó el medio recuperado.")
            video = page.locator("video").first.element_handle()
            page.wait_for_function(
                "video => !video.paused && video.readyState >= 2 && video.getVideoPlaybackQuality().totalVideoFrames > 0",
                arg=video,
            )
            posicion = video.evaluate("video => video.currentTime")
            esperado = antes["progreso"]["ticks"] / 10_000_000
            check(esperado - 2 <= posicion <= esperado + 8, "Firefox no retomó el punto guardado.")
            return round(posicion, 2)


def repetir(credenciales, antes):
    """Repite la reproducción H3 con el coordinador reiniciado y un gestor real."""
    gestor = sonarr.conectar()
    catalogo = gestor.catalogo()
    numeros = {row["number"]: row["id"] for row in catalogo if row["season"] == 1}
    wait_for("la cola E5 restaurada en Sonarr", lambda: numeros[5] in gestor.cola(), 90)
    with session("admin", credenciales["admin"], "h5-revision-admin") as admin, \
         session("ana", credenciales["ana"], "h5-revision-ana") as ana:
        def localizados():
            """Devuelve el índice cuando Jellyfin ve el E2 restaurado."""
            mapping = episodios_de_jellyfin(admin, catalogo)
            return mapping if any(local == numeros[2] for local, _ in mapping.values()) else None

        indices = wait_for("el episodio E2 restaurado", localizados, 60)
        progreso(admin, ana, indices, numeros[2], 10, "h5-revision")
        salida = subprocess_puente()
    actuales = sorted(gestor.capturas(), key=lambda fila: fila["historial"])
    check(salida["orders"] == [] and actuales == antes["capturas"], "La restauración repitió una captura.")
    check(Counter(row["episodio"] for row in actuales) == Counter(numeros[n] for n in (1, 3, 5, 6)),
          "Debe haber una captura por episodio E1, E3, E5 y E6.")
    return {"ordenes_nuevas": len(salida["orders"]), "capturas": len(actuales), "e5_en_cola": True}


def estado(sesion, ruta, metodo="GET", cuerpo=None, *, query=None):
    """Devuelve el código HTTP y cierra la respuesta en éxito o error."""
    try:
        with sesion.request(ruta, metodo, cuerpo, query=query) as res:
            return res.status
    except HTTPError as error:
        with error:
            return error.code


def revocar(credenciales, antes, entrada):
    """Deshabilita a Ana y comprueba su clave y token previos frente a las API."""
    ana = Client("h5-token-previo", origin=entrada)
    identidad = {"Username": "ana", "Pw": credenciales["ana"]}
    ana.token = ana.json("/Users/AuthenticateByName", "POST", identidad)["AccessToken"]
    connect_guest(ana, "ana", credenciales["ana"])
    item = antes["progreso"]["item"]
    ruta_video = f"/Videos/{item}/stream"
    ruta_peticion = f"{PROXY}/request"
    carga = {"mediaType": "tv", "mediaId": TITULO, "seasons": AUTORIZADA, "is4k": False}
    previos = {
        "video_token_cabecera": estado(ana, ruta_video, query={"Static": "true"}),
        "video_token_url": estado(Client(origin=entrada), ruta_video,
                                  query={"Static": "true", "api_key": ana.token}),
        "peticion": estado(ana, f"{ruta_peticion}/{antes['solicitud']['id']}"),
    }
    check(all(codigo == 200 for codigo in previos.values()),
          f"El token que se va a revocar no tenía todo el acceso previsto: {previos}.")
    with session("admin", credenciales["admin"], "h5-revocacion-admin") as admin:
        usuario = antes["usuario"]["id"]
        policy = admin.json(f"/Users/{usuario}")["Policy"]
        admin.json(f"/Users/{usuario}/Policy", "POST", {**policy, "IsDisabled": True})
    codigos = {
        "inicio_nuevo": estado(Client("h5-token-nuevo", origin=entrada), "/Users/AuthenticateByName", "POST", identidad),
        "token_previo": estado(ana, "/Users/Me"),
        "reproduccion": estado(ana, ruta_video, query={"Static": "true"}),
        "reproduccion_token_url": estado(Client(origin=entrada), ruta_video,
                                         query={"Static": "true", "api_key": ana.token}),
        "peticiones": estado(ana, ruta_peticion, "POST", carga),
    }
    check(all(codigo in (401, 403) for codigo in codigos.values()), f"Revocación incompleta: {codigos}.")
    with session("luis", credenciales["luis"], "h5-revocacion-luis") as luis:
        luis.origin = entrada
        connect_guest(luis, "luis", credenciales["luis"])
        check(estado(luis, ruta_video, query={"Static": "true"}) == 200, "Luis perdió la reproducción.")
        codigos["otro_invitado"] = estado(luis, PROXY + "/auth/me")
        check(codigos["otro_invitado"] == 200, "Luis perdió el acceso a Moonbase.")
    return codigos


def escribir(ruta, contenido):
    """Publica JSON de ensayo en su carpeta privada."""
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n")
    temporal.replace(ruta)


def main():
    """Registra el origen o valida copia, reanudación, deduplicación y revocación."""
    exigir_laboratorio()
    check(LOCAL.name.startswith("h5-"), "Se requiere una instancia desechable de H5.")
    os.umask(0o077)
    fase, observacion, *informe = sys.argv[1:]
    observacion = Path(observacion)
    credenciales = accounts()
    if fase == "origen":
        escribir(observacion, medir(credenciales, preparar=True))
    else:
        antes = json.loads(observacion.read_text())
        entrada = os.environ["H5_URL_VERIFICACION"]
        wait_for("la entrada local de Caddy", lambda: Client(origin=entrada).json("/System/Info/Public"))
        despues = medir(credenciales)
        for campo in antes:
            check(antes[campo] == despues[campo], f"El estado recuperado difiere en {campo}.")
        evidencia = {
            "verificado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "instancia": LOCAL.name,
            "usuario_y_permisos": despues["usuario"]["politica"],
            "solicitud": despues["solicitud"],
            "progreso": despues["progreso"],
            "segundos_reanudados_firefox": navegador(credenciales, antes, entrada),
            "integridad_sqlite": "ok",
            "filas_sqlite_restauradas": {tabla: len(filas) for tabla, filas in despues["coordinador"].items()},
            "coordinador": repetir(credenciales, antes),
            "revocacion_http": revocar(credenciales, antes, entrada),
        }
        escribir(Path(informe[0]), evidencia)
        print("H5: cuenta, petición, reanudación, SQLite, cola y revocación verificados.")


if __name__ == "__main__":
    try:
        main()
    except BrowserError:
        sys.exit("Firefox no pudo verificar la reanudación. Revisa la etapa y los controles del reproductor.")
    except (OSError, RuntimeError) as error:
        sys.exit(f"H5: {error}")
