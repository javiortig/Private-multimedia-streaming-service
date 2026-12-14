"""Configura y acredita la adquisición de la película sintética de H4.

El proyecto Compose ya arrancado debe tener radarr-h4, semilla-h4, descarga-h4
y fuente-h4. La API de Radarr se publica en loopback (H4_RADARR_PORT, 18478).
Las API de qBittorrent y Torznab se consultan desde la red privada de Compose.
H4_ESPACIO_MINIMO_MIB fija la reserva local (1024 MiB por defecto).

`configurar` prepara el cliente, la fuente y el importador, sin solicitar la
película. `verificar` espera la importación automática y devuelve evidencia
del historial, los peers y el sistema de archivos. Las claves quedan en los
volúmenes de configuración y en memoria durante las llamadas.
"""

import configparser
from dataclasses import dataclass, field
import json
import os
from pathlib import PurePosixPath
import re
import secrets
import subprocess
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, Request, build_opener
import xml.etree.ElementTree as ET


from .fuente import ACTUAL, EDICION


TMDB_ID = ACTUAL.tmdb
MEDIA = "/data"
BIBLIOTECA = f"{MEDIA}/biblioteca/peliculas"
TORRENTS = f"{MEDIA}/torrents"
FIXTURE = "/fixture"
RADARR = "radarr-h4"
SEMILLA = "semilla-h4"
DESCARGA = "descarga-h4"
FUENTE = "http://fuente-h4:8080"
TRACKER = f"{FUENTE}/announce"
CLIENTE = "qBittorrent H4"
INDEXADOR = "Fuente sintética H4" if ACTUAL.clave == "muestra" else "Blender Foundation H5"
CATEGORIA = "radarr-h4"
PERFIL = "HD-1080p"
MIB = 1024 ** 2

# Los cuerpos y las credenciales se entregan por stdin; stdout y stderr se capturan.
SOLICITUD_INTERNA = r"""
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, Request, build_opener

url, headers, form = json.load(sys.stdin)
data = urlencode(form).encode() if form is not None else None
try:
    with build_opener(ProxyHandler({})).open(Request(url, data=data, headers=headers), timeout=12) as res:
        sys.stdout.buffer.write(str(res.status).encode() + b"\n" + res.read())
except HTTPError as error:
    print(error.code)
except URLError:
    print(503)
"""

ALTA_CLAVE = """
import json
import sys
from http.cookiejar import CookieJar
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

url = "http://127.0.0.1:8080"
headers = {"Origin": url, "Referer": url + "/"}
opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))
login = urlencode({"username": "admin", "password": sys.stdin.read()}).encode()
with opener.open(Request(url + "/api/v2/auth/login", data=login, headers=headers), timeout=12):
    pass
with opener.open(Request(url + "/api/v2/app/rotateAPIKey", data=b"", headers=headers), timeout=12) as response:
    print(json.load(response)["apiKey"])
"""


@dataclass(frozen=True)
class Configuracion:
    """Lleva los ajustes de Radarr para Seerr y el contexto privado de verificación."""

    radarr_api_key: str = field(repr=False)
    root_folder: str
    quality_profile_id: int
    compose: tuple[str, ...]
    radarr_url: str
    info_hash: str
    bytes_edicion: int
    reserva_mib: int
    descarga_api_key: str = field(repr=False)
    semilla_api_key: str = field(repr=False)


class ErrorAPI(RuntimeError):
    """Identifica un fallo HTTP sin copiar el cuerpo de respuesta a la salida."""

    def __init__(self, servicio, ruta, codigo):
        """Conserva el código HTTP y describe el destino sin datos de autenticación."""
        super().__init__(f"{servicio} no completó {ruta} (HTTP {codigo}).")
        self.codigo = codigo


def _exigir(condicion, mensaje):
    """Interrumpe el ensayo con un diagnóstico si falla la condición."""
    if not condicion:
        raise RuntimeError(mensaje)


def _compose(compose, *argumentos, entrada=None):
    """Ejecuta un comando Compose y devuelve stdout sin propagar salidas sin filtrar."""
    try:
        resultado = subprocess.run(
            [*compose, *argumentos], input=entrada, capture_output=True, timeout=30, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise RuntimeError(f"No se pudo ejecutar Compose ({argumentos[0]}).") from None
    if resultado.returncode:
        raise RuntimeError(f"Compose no completó la operación ({argumentos[0]}).")
    return resultado.stdout


def _exec(compose, servicio, *argumentos, entrada=None):
    """Ejecuta dentro del servicio sin terminal, capturando la salida."""
    return _compose(compose, "exec", "-T", servicio, *argumentos, entrada=entrada)


def _esperar(consulta, etapa, segundos, reintentar=()):
    """Repite una consulta hasta obtener un resultado o agotar el plazo."""
    limite = time.monotonic() + segundos
    while True:
        try:
            resultado = consulta()
            if resultado:
                return resultado
        except reintentar:
            pass
        if time.monotonic() >= limite:
            raise RuntimeError(f"Se agotó el plazo para {etapa}.")
        time.sleep(2)


def _radarr(url, clave, ruta, metodo="GET", cuerpo=None):
    """Llama a la API de Radarr con su clave y devuelve JSON o None."""
    headers = {"X-Api-Key": clave, "Content-Type": "application/json"}
    data = json.dumps(cuerpo).encode() if cuerpo is not None else None
    solicitud = Request(f"{url}/api/v3/{ruta}", data=data, headers=headers, method=metodo)
    try:
        with build_opener(ProxyHandler({})).open(solicitud, timeout=20) as respuesta:
            datos = respuesta.read()
    except HTTPError as error:
        raise ErrorAPI(RADARR, ruta, error.code) from None
    return json.loads(datos) if datos else None


def _http_interno(compose, servicio, url, ruta, headers=None, form=None):
    """Consulta una ruta HTTP desde la red de Compose y devuelve el cuerpo sin filtrar."""
    entrada = json.dumps([f"{url}/{ruta}", headers or {}, form]).encode()
    resultado = _exec(compose, servicio, "python3", "-c", SOLICITUD_INTERNA, entrada=entrada)
    estado, _, datos = resultado.partition(b"\n")
    codigo = int(estado)
    if not 200 <= codigo < 300:
        raise ErrorAPI(servicio, ruta, codigo)
    return datos


def _qb(compose, servicio, clave, ruta, form=None):
    """Llama a la API del peer por loopback interno con su clave persistente."""
    datos = _http_interno(
        compose, servicio, "http://127.0.0.1:8080/api/v2", ruta,
        {"Authorization": f"Bearer {clave}"}, form,
    )
    return json.loads(datos) if datos else None


def _clave_qb(compose, servicio):
    """Reutiliza la clave del volumen o autentica una vez con la contraseña temporal."""
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(_exec(compose, servicio, "cat", "/config/qBittorrent/qBittorrent.conf").decode())
    clave = config.get("WebUI", "APIKey", fallback="")
    if not clave:
        logs = _compose(compose, "logs", "--no-color", servicio)
        temporales = re.findall(rb"temporary password is provided for this session: (\S+)", logs)
        _exigir(temporales, f"{servicio} no tiene clave de API ni contraseña temporal.")
        clave = _exec(compose, servicio, "python3", "-c", ALTA_CLAVE, entrada=temporales[-1]).decode().strip()
    _exigir(re.fullmatch(r"qbt_[A-Za-z0-9]{28}", clave), f"{servicio} no proporcionó una clave de API válida.")
    return clave, config.has_option("WebUI", "Password_PBKDF2")


def _configurar_qb(compose, servicio, carpeta):
    """Aplica preferencias privadas y devuelve la clave sin exponerla en consola."""
    clave, clave_ui_persistente = _esperar(
        lambda: _clave_qb(compose, servicio), f"el inicio de {servicio}", 45, (RuntimeError,),
    )
    actuales = _qb(compose, servicio, clave, "app/preferences")
    ajustes = {
        "save_path": carpeta, "dht": False, "pex": False, "lsd": False, "upnp": False,
        "queueing_enabled": False, "temp_path_enabled": False, "add_trackers_enabled": False,
        "rss_auto_downloading_enabled": False, "autorun_enabled": False,
        "max_ratio_enabled": False, "max_seeding_time_enabled": False,
        "max_inactive_seeding_time_enabled": False,
        "web_ui_domain_list": f"127.0.0.1;localhost;{servicio}",
    }
    cambios = {nombre: valor for nombre, valor in ajustes.items() if actuales.get(nombre) != valor}
    if not clave_ui_persistente:
        cambios["web_ui_password"] = secrets.token_urlsafe(27)
    if cambios:
        _qb(compose, servicio, clave, "app/setPreferences", {"json": json.dumps(cambios)})
        comprobados = _qb(compose, servicio, clave, "app/preferences")
        _exigir(all(comprobados.get(nombre) == valor for nombre, valor in ajustes.items()),
                f"{servicio} no conservó la configuración privada.")
    return clave


def _espacio(compose, reserva, edicion):
    """Comprueba que descargar la edición dejará en el volumen la reserva indicada."""
    bloques, bloque = _exec(compose, RADARR, "stat", "-f", "-c", "%a %S", MEDIA).split()
    libres = int(bloques) * int(bloque)
    _exigir(libres >= reserva * MIB + edicion,
            f"Espacio insuficiente para H4: {libres // MIB} MiB libres, "
            f"{reserva} MiB de reserva más el tamaño de la edición.")
    return libres


def _oferta(compose):
    """Lee identidad, descarga Torznab y tamaño de la única edición autorizada."""
    consulta = f"api?t=movie&tmdbid={TMDB_ID}"
    datos = _http_interno(compose, SEMILLA, FUENTE, consulta)
    items = ET.fromstring(datos).findall("./channel/item")
    _exigir(len(items) == 1 and items[0].findtext("title") == EDICION,
            "Torznab no ofreció exclusivamente la edición esperada.")
    atributos = {attr.attrib["name"]: attr.attrib["value"] for attr in items[0].findall("{*}attr")}
    info_hash = atributos.get("infohash", "")
    _exigir(re.fullmatch(r"[a-f0-9]{40}", info_hash), "Torznab no publicó el infohash de H4.")
    tamano = int(atributos["size"])
    _exigir(tamano > 0 and items[0].findtext("link") == f"{FUENTE}/release.torrent",
            "Torznab no publicó el tamaño o enlace local de H4.")
    return info_hash, tamano


def _torrent(compose, servicio, clave, info_hash):
    """Detecta descargas ajenas al ensayo y devuelve la única ficha del hash esperado."""
    torrents = _qb(compose, servicio, clave, "torrents/info")
    _exigir(all(torrent["hash"] == info_hash for torrent in torrents),
            f"{servicio} tiene torrents ajenos al ensayo H4.")
    return torrents[0] if torrents else None


def _tracker_privado(compose, servicio, clave, info_hash):
    """Exige un torrent privado sin opciones de descubrimiento fuera del tracker."""
    propiedades = _qb(compose, servicio, clave, f"torrents/properties?hash={info_hash}")
    trackers = _qb(compose, servicio, clave, f"torrents/trackers?hash={info_hash}")
    reales = [tracker["url"] for tracker in trackers if tracker["tier"] >= 0]
    _exigir(propiedades.get("private") is True and reales == [TRACKER],
            f"{servicio} no usa exclusivamente el tracker privado de H4.")
    _exigir(not _qb(compose, servicio, clave, f"torrents/webseeds?hash={info_hash}"),
            f"{servicio} tiene fuentes web ajenas al tracker de H4.")


def _sembrar(compose, clave, info_hash, tamano):
    """Comprueba por piezas el archivo semilla y espera a que se anuncie al tracker."""
    if not _torrent(compose, SEMILLA, clave, info_hash):
        _qb(compose, SEMILLA, clave, "torrents/add", {
            "urls": f"{FUENTE}/release.torrent", "savepath": FIXTURE, "autoTMM": "false",
            "contentLayout": "Original", "stopped": "false",
        })

    def disponible():
        """Confirma que la semilla validó el archivo y que funciona el tracker."""
        torrent = _torrent(compose, SEMILLA, clave, info_hash)
        if not torrent or torrent["progress"] != 1 or torrent["state"] not in ("uploading", "stalledUP", "forcedUP"):
            return False
        trackers = _qb(compose, SEMILLA, clave, f"torrents/trackers?hash={info_hash}")
        return any(tracker["url"] == TRACKER and tracker["status"] == 2 for tracker in trackers)

    _esperar(disponible, "la semilla verificada y anunciada al tracker", 90)
    torrent = _torrent(compose, SEMILLA, clave, info_hash)
    _exigir(torrent["content_path"] == f"{FIXTURE}/{EDICION}.mkv" and torrent["size"] == tamano,
            "La semilla no encontró el MKV sintético en /fixture.")
    _tracker_privado(compose, SEMILLA, clave, info_hash)


def _ajustar(radarr, ruta, cambios):
    """Actualiza una configuración de Radarr solo si difiere del estado pedido."""
    datos = radarr(ruta)
    if any(datos.get(nombre) != valor for nombre, valor in cambios.items()):
        radarr(f"{ruta}/{datos['id']}", "PUT", {**datos, **cambios})


def _proveedor(radarr, ruta, existentes, implementacion, ajustes, campos):
    """Registra o ajusta un proveedor de Radarr a partir de su esquema oficial."""
    actual = next((item for item in existentes if item["name"] == ajustes["name"]), None)
    if actual:
        _exigir(actual["implementation"] == implementacion,
                f"El proveedor {ajustes['name']} tiene otra implementación.")
        valores = {campo["name"]: campo.get("value") for campo in actual["fields"]}
        if all(actual.get(k) == v for k, v in ajustes.items()) and all(valores.get(k) == v for k, v in campos.items()):
            return actual
    datos = actual or next(item for item in radarr(f"{ruta}/schema") if item["implementation"] == implementacion)
    datos = {**datos, **ajustes}
    datos["fields"] = [
        {**campo, "value": campos[campo["name"]]} if campo["name"] in campos else campo
        for campo in datos["fields"]
    ]
    return radarr(f"{ruta}/{datos['id']}" if actual else ruta, "PUT" if actual else "POST", datos)


def _configurar_radarr(radarr, clave_descarga, reserva):
    """Asegura que Radarr solo use el cliente y la fuente de H4 y devuelve el ID del perfil."""
    clientes = radarr("downloadclient")
    indexadores = radarr("indexer")
    _exigir(all(item["name"] == CLIENTE for item in clientes) and
            all(item["name"] == INDEXADOR for item in indexadores),
            "Radarr tiene fuentes o clientes ajenos al laboratorio H4.")
    _exigir(not any(item["enableAutomaticAdd"] for item in radarr("importlist")),
            "Radarr tiene listas de importación automática ajenas al laboratorio H4.")
    host = radarr("config/host")
    if host["authenticationMethod"] == "none":
        password = secrets.token_urlsafe(27)
        _ajustar(radarr, "config/host", {
            "authenticationMethod": "forms", "authenticationRequired": "enabled",
            "username": "admin", "password": password, "passwordConfirmation": password,
        })
    raiz = radarr("rootfolder")
    if not any(item["path"] == BIBLIOTECA for item in raiz):
        radarr("rootfolder", "POST", {"path": BIBLIOTECA})
    perfil = next((item["id"] for item in radarr("qualityprofile") if item["name"] == PERFIL), None)
    _exigir(perfil, "Radarr no tiene el perfil HD-1080p previsto para el laboratorio.")
    _ajustar(radarr, "config/mediamanagement", {
        "copyUsingHardlinks": True, "minimumFreeSpaceWhenImporting": reserva,
        "skipFreeSpaceCheckWhenImporting": False,
    })
    _ajustar(radarr, "config/downloadclient", {"enableCompletedDownloadHandling": True})
    cliente = _proveedor(
        radarr, "downloadclient", clientes, "QBittorrent",
        {"name": CLIENTE, "enable": True, "removeCompletedDownloads": False, "removeFailedDownloads": False},
        {"host": DESCARGA, "port": 8080, "useSsl": False, "apiKey": clave_descarga,
         "movieCategory": CATEGORIA, "initialState": 0, "contentLayout": 1},
    )
    _proveedor(
        radarr, "indexer", indexadores, "Torznab",
        {"name": INDEXADOR, "enableAutomaticSearch": True, "enableInteractiveSearch": True,
         "enableRss": False, "downloadClientId": cliente["id"]},
        {"baseUrl": FUENTE, "apiPath": "/api", "categories": [2000, 2040], "minimumSeeders": 1},
    )
    return perfil


def configurar(compose=("docker", "compose")):
    """Prepara peers, almacenamiento, cliente e indexador sin añadir la película.

    `compose` es el prefijo del comando para el proyecto H4 en marcha. Devuelve
    la configuración para enlazar Seerr y verificar la transferencia después
    de la petición. Reutiliza el estado del laboratorio y falla con RuntimeError
    ante falta de espacio, un montaje incorrecto o recursos ajenos a H4.
    """
    compose = tuple(compose)
    try:
        puerto = int(os.getenv("H4_RADARR_PORT", "18478"))
        reserva = int(os.getenv("H4_ESPACIO_MINIMO_MIB", "1024"))
    except ValueError:
        raise RuntimeError("H4_RADARR_PORT y H4_ESPACIO_MINIMO_MIB deben ser enteros.") from None
    _exigir(1 <= puerto <= 65535 and reserva > 0, "Puerto de Radarr o reserva de H4 fuera de rango.")
    url = f"http://127.0.0.1:{puerto}"

    def obtener_clave_radarr():
        """Lee del volumen Compose la clave creada por Radarr al arrancar."""
        config = _exec(compose, RADARR, "cat", "/config/config.xml")
        return ET.fromstring(config).findtext("ApiKey")

    clave_radarr = _esperar(obtener_clave_radarr, "el inicio de Radarr", 45, (RuntimeError, ET.ParseError))

    def radarr(ruta, metodo="GET", cuerpo=None):
        """Opera sobre el Radarr de H4 autenticado con la clave local."""
        return _radarr(url, clave_radarr, ruta, metodo, cuerpo)

    _esperar(lambda: radarr("system/status"), "la API de Radarr", 45, (OSError, ErrorAPI))
    info_hash, tamano = _esperar(lambda: _oferta(compose), "la fuente de H4", 45, (ErrorAPI,))
    _espacio(compose, reserva, tamano)
    semilla = _configurar_qb(compose, SEMILLA, FIXTURE)
    descarga = _configurar_qb(compose, DESCARGA, TORRENTS)
    _torrent(compose, DESCARGA, descarga, info_hash)
    categorias = _qb(compose, DESCARGA, descarga, "torrents/categories")
    if CATEGORIA not in categorias:
        _qb(compose, DESCARGA, descarga, "torrents/createCategory", {"category": CATEGORIA, "savePath": TORRENTS})
    else:
        _exigir(categorias[CATEGORIA]["savePath"] == TORRENTS, "La categoría H4 apunta a otro directorio.")
    _sembrar(compose, semilla, info_hash, tamano)
    perfil = _configurar_radarr(radarr, descarga, reserva)
    return Configuracion(clave_radarr, BIBLIOTECA, perfil, compose, url, info_hash, tamano, reserva, descarga, semilla)


def _fichero(compose, servicio, ruta, raiz):
    """Lee identidad y SHA-256 de un archivo real dentro de su montaje previsto."""
    ruta_real = _exec(compose, servicio, "realpath", "-e", "--", ruta).decode().strip()
    _exigir(PurePosixPath(raiz) in PurePosixPath(ruta_real).parents,
            f"{servicio} devolvió un archivo fuera del montaje previsto.")
    info = _exec(compose, servicio, "stat", "-c", "%d %i %h %s", "--", ruta_real)
    dispositivo, inodo, enlaces, tamano = map(int, info.split())
    sha256 = _exec(compose, servicio, "sha256sum", "--", ruta_real).decode().split()[0]
    return dispositivo, inodo, enlaces, tamano, sha256


def verificar(configuracion, plazo=240):
    """Devuelve evidencia de transferencia real e importación automática de H4.

    Espera hasta `plazo` segundos. Correlaciona el infohash del historial con
    la descarga completa y los contadores de ambos peers. Comprueba el SHA-256
    frente a la semilla y el enlace duro entre la descarga e importación.
    Lanza RuntimeError si una condición falla o se agota el plazo.
    """
    cfg = configuracion
    compose = cfg.compose

    def importacion():
        """Consulta el estado de importación de la única película de ensayo."""
        peliculas = _radarr(cfg.radarr_url, cfg.radarr_api_key, f"movie?tmdbId={TMDB_ID}")
        pelicula = next((item for item in peliculas if item["tmdbId"] == TMDB_ID), None)
        if not pelicula or not pelicula["hasFile"]:
            return None
        historial = _radarr(cfg.radarr_url, cfg.radarr_api_key, f"history/movie?movieId={pelicula['id']}")
        eventos = {
            evento["eventType"]: evento for evento in historial
            if (evento.get("downloadId") or "").lower() == cfg.info_hash
        }
        if not {"grabbed", "downloadFolderImported"} <= eventos.keys():
            return None
        descarga = _torrent(compose, DESCARGA, cfg.descarga_api_key, cfg.info_hash)
        semilla = _torrent(compose, SEMILLA, cfg.semilla_api_key, cfg.info_hash)
        if (descarga and semilla and descarga["progress"] == 1 and descarga["amount_left"] == 0
                and descarga["downloaded"] >= cfg.bytes_edicion and semilla["uploaded"] >= cfg.bytes_edicion):
            return pelicula, eventos, descarga, semilla
        return None

    pelicula, eventos, descarga, semilla = _esperar(importacion, "la transferencia e importación automáticas de H4", plazo)
    _exigir(eventos["grabbed"]["data"].get("indexer") == INDEXADOR
            and eventos["downloadFolderImported"]["data"].get("downloadClientName") == CLIENTE,
            "El historial de Radarr no atribuye la adquisición a la fuente y al cliente de H4.")
    _tracker_privado(compose, DESCARGA, cfg.descarga_api_key, cfg.info_hash)
    _tracker_privado(compose, SEMILLA, cfg.semilla_api_key, cfg.info_hash)
    destino = pelicula["movieFile"]["path"]
    origen = descarga["content_path"]
    identidad_bib = _fichero(compose, RADARR, destino, BIBLIOTECA)
    identidad_desc = _fichero(compose, RADARR, origen, TORRENTS)
    identidad_semilla = _fichero(compose, SEMILLA, semilla["content_path"], FIXTURE)
    _exigir(identidad_bib == identidad_desc and identidad_bib[2] >= 2,
            "Radarr no conservó un enlace duro entre la descarga y la biblioteca.")
    _exigir(identidad_bib[3:] == identidad_semilla[3:] and identidad_bib[3] == cfg.bytes_edicion,
            "El tamaño o SHA-256 del archivo de biblioteca difiere del original.")
    return {
        "tmdb_id": TMDB_ID,
        "radarr_movie_id": pelicula["id"],
        "eventos_radarr": [eventos[tipo]["id"] for tipo in ("grabbed", "downloadFolderImported")],
        "info_hash": cfg.info_hash,
        "ruta_descarga": origen,
        "ruta_biblioteca": destino,
        "sha256": identidad_bib[4],
        "inodo": identidad_bib[1],
        "enlaces": identidad_bib[2],
        "bytes_archivo": cfg.bytes_edicion,
        "bytes_descargados": descarga["downloaded"],
        "bytes_subidos_semilla": semilla["uploaded"],
        "reserva_mib": cfg.reserva_mib,
        "bytes_libres": _espacio(compose, cfg.reserva_mib, 0),
    }
