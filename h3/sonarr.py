"""Configura Sonarr y conecta el coordinador H3 al laboratorio local.

El proyecto Compose ya arrancado monta la biblioteca y las descargas en
/data y expone la API de Sonarr en loopback (H3_SONARR_PORT, 18589).
La clave de Sonarr se obtiene de /config/config.xml y la de qBittorrent
de su propio volumen. Configurar registra la serie y permite la búsqueda
interactiva en el índice privado. Solo solicitar envía órdenes de descarga.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import partial
import json
import os
import re
import secrets
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import ProxyHandler, Request, build_opener
import xml.etree.ElementTree as ET

from h4.descargas import ErrorAPI, _ajustar, _configurar_qb, _esperar, _exec, _proveedor, _qb

from .fuente import ACTUAL

VERSION = "4.0.20.3014"
TVDB_ID = ACTUAL.tvdb
BIBLIOTECA = "/data/biblioteca/series"
RUTA_SERIE = f"{BIBLIOTECA}/{ACTUAL.titulo} ({ACTUAL.anio}) [tvdbid-{TVDB_ID}]"
TORRENTS = "/data/torrents"
SONARR = "sonarr-h3"
DESCARGA = "descarga-h3"
FUENTE = "http://fuente-h3:8080"
CLIENTE = "qBittorrent H3"
INDEXADOR = ACTUAL.nombre_fuente
CATEGORIA = "sonarr-h3"
PERFIL = ACTUAL.perfil
CALIDAD_FIXTURE = ACTUAL.calidad


def _api(url, clave, ruta, metodo="GET", cuerpo=None, *, consulta=None):
    """Llama a la API de Sonarr sin incluir credenciales en mensajes de error."""
    sufijo = f"?{urlencode(consulta, doseq=True)}" if consulta else ""
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    solicitud = Request(
        f"{url}/api/v3/{ruta}{sufijo}", data=datos, method=metodo,
        headers={"X-Api-Key": clave, "Content-Type": "application/json"},
    )
    try:
        with build_opener(ProxyHandler({})).open(solicitud, timeout=30) as respuesta:
            contenido = respuesta.read()
    except HTTPError as error:
        raise ErrorAPI(SONARR, ruta, error.code) from None
    return json.loads(contenido) if contenido else None


def _emitido(fecha, ahora):
    """Indica si una fecha de emisión UTC de Sonarr ya ha pasado."""
    if not fecha:
        return False
    emision = datetime.fromisoformat(fecha.replace("Z", "+00:00"))
    return emision <= ahora


def _cobertura(datos, episodios, series_id):
    """Comprueba la cobertura de una edición numerada contra el catálogo.

    Cada ficha mapeada debe identificar un episodio de la serie por su ID
    y por su posición. También se exige que todos los números que Sonarr
    obtuvo al analizar la edición se hayan mapeado. Un resultado parcial
    podría ocultar capítulos fuera de la ventana.
    """
    mapeados = datos.get("mappedEpisodeInfo")
    if datos.get("mappedSeriesId") != series_id or not mapeados:
        return []
    temporada = datos.get("seasonNumber")
    numeros = datos.get("episodeNumbers")
    if not numeros or datos.get("fullSeason") or any(type(numero) is not int for numero in numeros):
        return []

    cobertura = {}
    for mapeado in mapeados:
        episodio_id = mapeado.get("id")
        episodio = episodios.get(episodio_id)
        if (episodio is None or episodio["season"] != temporada
                or episodio["season"] != mapeado.get("seasonNumber")
                or episodio["number"] != mapeado.get("episodeNumber")):
            return []
        cobertura[episodio_id] = episodio["number"]
    if len(cobertura) != len(mapeados) or sorted(cobertura.values()) != sorted(numeros):
        return []
    return sorted(cobertura)


@dataclass(frozen=True)
class Sonarr:
    """Identifica la instancia H3 y adapta Sonarr a los IDs del coordinador."""

    url: str
    api_key: str = field(repr=False)
    root_folder: str
    quality_profile_id: int
    series_id: int
    indexer_id: int
    tvdb_id: int = TVDB_ID

    def api(self, ruta, metodo="GET", cuerpo=None, *, consulta=None):
        """Consulta la API v3 local y devuelve su respuesta JSON."""
        return _api(self.url, self.api_key, ruta, metodo, cuerpo, consulta=consulta)

    def catalogo(self):
        """Devuelve episodios con IDs Sonarr, serie TVDB, emisión y archivo."""
        ahora = datetime.now(timezone.utc)
        registros = self.api("episode", consulta={"seriesId": self.series_id})
        return [
            {
                "id": fila["id"],
                "series": self.tvdb_id,
                "tvdb_id": fila["tvdbId"],
                "season": fila["seasonNumber"],
                "number": fila["episodeNumber"],
                "aired": _emitido(fila.get("airDateUtc"), ahora),
                "has_file": fila["hasFile"],
            }
            for fila in registros
        ]

    def _paginados(self, ruta, orden):
        """Recorre todas las páginas de cola o historial de la serie H3."""
        pagina = 1
        while True:
            respuesta = self.api(ruta, consulta={
                "seriesIds": self.series_id, "page": pagina, "pageSize": 50,
                "sortKey": orden, "sortDirection": "ascending",
            })
            registros = respuesta["records"]
            yield from registros
            if pagina * respuesta["pageSize"] >= respuesta["totalRecords"]:
                return
            if not registros:
                raise RuntimeError(f"Sonarr omitió una página de {ruta}.")
            pagina += 1

    def cola(self):
        """Devuelve los IDs de los episodios que Sonarr mantiene en cola."""
        return {
            fila["episodeId"] for fila in self._paginados("queue", "added")
            if fila.get("episodeId") is not None
        }

    def capturas(self):
        """Devuelve las órdenes de descarga registradas para la serie de ensayo."""
        return [
            {"episodio": fila["episodeId"], "historial": fila["id"],
             "edicion": fila["sourceTitle"], "info_hash": fila["downloadId"]}
            for fila in self._paginados("history", "date")
            if fila.get("eventType") == "grabbed"
        ]

    def ediciones(self, episode_id):
        """Busca por episodio y devuelve ediciones aceptadas con cobertura completa.

        Conserva el orden de preferencia de Sonarr. Los IDs de episodio de
        la cobertura son de Sonarr. Cada edición lleva su GUID, indexador,
        infohash y el episodio con el que se puede repetir la búsqueda.
        """
        episodios = {episodio["id"]: episodio for episodio in self.catalogo()}
        if episode_id not in episodios:
            raise ValueError(f"El episodio {episode_id} no pertenece a la serie H3.")
        resultado = self.api("release", consulta={"episodeId": episode_id})
        ediciones = []
        for datos in resultado:
            if (datos.get("indexerId") != self.indexer_id or datos.get("protocol") != "torrent"
                    or datos.get("approved") is not True or datos.get("downloadAllowed") is not True):
                continue
            origen = urlsplit(datos.get("downloadUrl") or "")
            info_hash = (datos.get("infoHash") or "").lower()
            guid = datos.get("guid")
            if (f"{origen.scheme}://{origen.netloc}" != FUENTE or datos.get("magnetUrl")
                    or not guid or not re.fullmatch(r"[a-f0-9]{40}", info_hash)):
                continue
            episode_ids = _cobertura(datos, episodios, self.series_id)
            if episode_id in episode_ids:
                ediciones.append({
                    "id": f"{self.indexer_id}:{guid}", "guid": guid,
                    "indexer_id": self.indexer_id, "info_hash": info_hash,
                    "episode_ids": episode_ids, "title": datos["title"], "buscado": episode_id,
                    "bytes": datos.get("size", 0),
                })
        return ediciones

    def solicitar(self, edicion):
        """Revalida una edición de la búsqueda y la entrega a Sonarr.

        Sonarr resuelve el POST desde su caché de búsquedas interactivas.
        Se repite el GET y se comprueba identidad y cobertura justo antes
        de pedir el GUID con su indexador. Se propagan los errores de red
        o HTTP para que el coordinador pueda reconciliar la reserva.
        """
        candidatos = self.ediciones(edicion["buscado"])
        if edicion not in candidatos:
            raise RuntimeError("Cambió la edición elegida antes de solicitarla a Sonarr.")
        return self.api("release", "POST", {"guid": edicion["guid"], "indexerId": self.indexer_id})

    def observados(self, edicion):
        """Devuelve episodios reservados presentes en archivos, cola o historial.

        Los registros de descarga deben coincidir con el infohash. Para
        poder reconciliar tras un reinicio se aceptan ediciones reconstruidas
        a partir de episode_ids e info_hash persistidos.
        """
        esperados = set(edicion["episode_ids"])
        info_hash = edicion["info_hash"].lower()
        observados = {
            episodio["id"] for episodio in self.catalogo()
            if episodio["id"] in esperados and episodio["has_file"]
        }
        for ruta, orden in (("queue", "added"), ("history", "date")):
            for fila in self._paginados(ruta, orden):
                if ruta == "history" and fila.get("eventType") not in ("grabbed", "downloadFolderImported"):
                    continue
                episodio_id = fila.get("episodeId")
                if episodio_id in esperados and (fila.get("downloadId") or "").lower() == info_hash:
                    observados.add(episodio_id)
        return observados


def _configurar_descarga(compose):
    """Asegura las preferencias privadas y la ruta de la categoría de H3."""
    clave = _configurar_qb(compose, DESCARGA, TORRENTS)
    categorias = _qb(compose, DESCARGA, clave, "torrents/categories")
    if CATEGORIA not in categorias:
        _qb(compose, DESCARGA, clave, "torrents/createCategory", {"category": CATEGORIA, "savePath": TORRENTS})
    elif categorias[CATEGORIA]["savePath"] != TORRENTS:
        raise RuntimeError("La categoría de qBittorrent H3 apunta a otra ruta.")
    return clave


def _configurar_proveedores(api, clave_descarga):
    """Restringe la adquisición al cliente e indexador H3 y devuelve el ID del índice."""
    clientes = api("downloadclient")
    indexadores = api("indexer")
    if (any(item["name"] != CLIENTE for item in clientes)
            or any(item["name"] != INDEXADOR for item in indexadores)
            or any(item["enableAutomaticAdd"] for item in api("importlist"))):
        raise RuntimeError("Sonarr tiene proveedores de adquisición ajenos al laboratorio H3.")
    cliente = _proveedor(
        api, "downloadclient", clientes, "QBittorrent",
        {"name": CLIENTE, "enable": True, "removeCompletedDownloads": False, "removeFailedDownloads": False},
        {"host": DESCARGA, "port": 8080, "useSsl": False, "urlBase": None,
         "apiKey": clave_descarga, "username": None, "password": None, "tvCategory": CATEGORIA,
         "tvImportedCategory": None, "initialState": 0, "contentLayout": 1},
    )
    indexador = _proveedor(
        api, "indexer", indexadores, "Torznab",
        {"name": INDEXADOR, "enableAutomaticSearch": False, "enableInteractiveSearch": True,
         "enableRss": False, "downloadClientId": cliente["id"], "tags": []},
        {"baseUrl": FUENTE, "apiPath": "/api", "apiKey": None, "categories": [5000, 5040],
         "animeCategories": [], "additionalParameters": None, "minimumSeeders": 0},
    )
    return indexador["id"]


def _preparar_serie(api, perfil):
    """Crea la serie elegida sin búsqueda automática y devuelve su ID Sonarr."""
    series = api("series")
    if any(serie["tvdbId"] != TVDB_ID for serie in series):
        raise RuntimeError("Sonarr tiene series distintas de la del laboratorio H3.")
    if series:
        serie = series[0]
        if serie["path"] != RUTA_SERIE or serie["qualityProfileId"] != perfil or serie["monitored"]:
            raise RuntimeError("La serie de H3 tiene un directorio, perfil o monitorización inesperados.")
        return serie["id"]

    encontrados = api("series/lookup", consulta={"term": f"tvdb:{TVDB_ID}"})
    serie = next((fila for fila in encontrados if fila["tvdbId"] == TVDB_ID), None)
    if serie is None:
        raise RuntimeError(f"Skyhook no encontró {ACTUAL.titulo} por su ID de TVDB.")
    nueva = api("series", "POST", {
        **serie, "rootFolderPath": BIBLIOTECA, "path": RUTA_SERIE, "qualityProfileId": perfil,
        "monitored": False, "seasonFolder": True,
        "addOptions": {"monitor": "none", "searchForMissingEpisodes": False, "searchForCutoffUnmetEpisodes": False},
    })
    return nueva["id"]


def _preparar_calidad(api):
    """Permite las ediciones de ensayo con la calidad prevista."""
    definicion = next((fila for fila in api("qualitydefinition") if fila["title"] == CALIDAD_FIXTURE), None)
    if definicion is None:
        raise RuntimeError(f"Sonarr no tiene la definición {CALIDAD_FIXTURE} de H3.")
    if definicion["minSize"] != 0:
        api(f"qualitydefinition/{definicion['id']}", "PUT", {**definicion, "minSize": 0})


def _escanear_biblioteca(sonarr):
    """Espera un escaneo de archivos antes de entregar el catálogo al coordinador."""
    comando = sonarr.api("command", "POST", {"name": "RescanSeries", "seriesId": sonarr.series_id})

    def terminado():
        """Comprueba si Sonarr completó su escaneo o comunica que falló."""
        estado = sonarr.api(f"command/{comando['id']}")
        if estado["status"] in ("failed", "aborted", "cancelled"):
            raise RuntimeError("Falló el escaneo de la biblioteca de Sonarr H3.")
        return estado["status"] == "completed" and estado["result"] == "successful"

    _esperar(terminado, "el escaneo de la biblioteca de Sonarr", 45, (ErrorAPI, OSError))


def _conectar_api(compose):
    """Espera la versión local prevista y devuelve URL, clave y cliente HTTP."""
    try:
        puerto = int(os.getenv("H3_SONARR_PORT", "18589"))
    except ValueError:
        raise RuntimeError("H3_SONARR_PORT debe ser un puerto válido.") from None
    if not 1 <= puerto <= 65535:
        raise RuntimeError("H3_SONARR_PORT debe ser un puerto válido.")
    url = f"http://127.0.0.1:{puerto}"

    def leer_clave():
        """Lee del volumen Compose la clave creada por Sonarr al iniciar."""
        return ET.fromstring(_exec(compose, SONARR, "cat", "/config/config.xml")).findtext("ApiKey")

    clave = _esperar(leer_clave, "el inicio de Sonarr", 45, (RuntimeError, ET.ParseError))
    api = partial(_api, url, clave)
    estado = _esperar(lambda: api("system/status"), "la API de Sonarr", 45, (ErrorAPI, OSError))
    if estado["version"] != VERSION:
        raise RuntimeError(f"H3 requiere Sonarr {VERSION} para interpretar las ediciones.")
    return url, clave, api


def conectar(compose=("docker", "compose")):
    """Recupera el adaptador del Sonarr H3 ya configurado sin modificar servicios."""
    url, clave, api = _conectar_api(tuple(compose))
    indices = api("indexer")
    series = api("series")
    if len(indices) != 1 or len(series) != 1:
        raise RuntimeError("Sonarr debe tener un índice y una serie configurados para H3.")
    indice, serie = indices[0], series[0]
    campos = {campo["name"]: campo.get("value") for campo in indice["fields"]}
    if (indice["name"] != INDEXADOR or indice["implementation"] != "Torznab"
            or indice["enableRss"] or indice["enableAutomaticSearch"] or not indice["enableInteractiveSearch"]
            or campos["baseUrl"] != FUENTE or campos["apiPath"] != "/api"
            or serie["tvdbId"] != TVDB_ID or serie["path"] != RUTA_SERIE or serie["monitored"]):
        raise RuntimeError("La configuración de la fuente o serie de Sonarr no coincide con H3.")
    return Sonarr(url, clave, BIBLIOTECA, serie["qualityProfileId"], serie["id"], indice["id"])


def configurar(compose=("docker", "compose"), *, registrar_serie=True):
    """Prepara qBittorrent y Sonarr H3 y devuelve el adaptador autenticado.

    El prefijo Compose apunta al proyecto del laboratorio ya iniciado.
    La configuración desactiva RSS, búsquedas automáticas y reintentos de
    descargas fallidas. Sin registrar_serie devuelve URL, clave, perfil e
    índice. Con el valor predeterminado da de alta y escanea la serie H3.
    """
    compose = tuple(compose)
    url, clave, api = _conectar_api(compose)

    if api("config/host")["authenticationMethod"] == "none":
        password = secrets.token_urlsafe(27)
        _ajustar(api, "config/host", {
            "authenticationMethod": "forms", "authenticationRequired": "enabled",
            "username": "admin", "password": password, "passwordConfirmation": password,
        })
    _ajustar(api, "config/indexer", {"rssSyncInterval": 0})
    _ajustar(api, "config/downloadclient", {
        "enableCompletedDownloadHandling": True, "autoRedownloadFailed": False,
        "autoRedownloadFailedFromInteractiveSearch": False,
    })
    _ajustar(api, "config/mediamanagement", {
        "copyUsingHardlinks": True, "downloadPropersAndRepacks": "doNotPrefer",
    })
    if all(raiz["path"] != BIBLIOTECA for raiz in api("rootfolder")):
        api("rootfolder", "POST", {"path": BIBLIOTECA})
    perfil = next((fila["id"] for fila in api("qualityprofile") if fila["name"] == PERFIL), None)
    if perfil is None:
        raise RuntimeError(f"Sonarr no tiene el perfil {PERFIL} del laboratorio H3.")
    indexador = _configurar_proveedores(api, _configurar_descarga(compose))
    _preparar_calidad(api)
    if not registrar_serie:
        return url, clave, perfil, indexador
    serie = _preparar_serie(api, perfil)
    sonarr = Sonarr(url, clave, BIBLIOTECA, perfil, serie, indexador)
    _esperar(sonarr.catalogo, "el catálogo de Sonarr", 45, (ErrorAPI, OSError))
    _escanear_biblioteca(sonarr)
    return sonarr
