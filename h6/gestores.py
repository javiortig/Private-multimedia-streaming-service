"""Conecta H6 con Radarr, Sonarr y el coordinador H3 desde su Compose aislado.

Sonarr da de alta series por TVDB, sin monitorización ni búsquedas propias.
Radarr recibe las películas de Seerr sin búsqueda y solo importa las
ediciones verificadas que el coordinador de H6 le entrega por ruta.
"""

from functools import partial
import os
import secrets
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

from h3 import sonarr
from h3.fuente import ACTUAL
from h4 import descargas
from h4.solicitud import _configurar_radarr


COMPOSE = ("docker", "compose")
RESERVA_MIB = int(os.getenv("H6_RESERVA_MIB", "1024"))
RESERVA = RESERVA_MIB * 1024 ** 2


def radarr():
    """Devuelve un cliente para Radarr con su clave del volumen privado."""
    clave = ET.fromstring(descargas._exec(COMPOSE, "radarr-h4", "cat", "/config/config.xml")).findtext("ApiKey")
    url = f"http://127.0.0.1:{int(os.environ['H4_RADARR_PORT'])}"
    return partial(descargas._radarr, url, clave), clave


def configurar(seerr):
    """Configura los gestores y enlaza Seerr con Radarr en modo sin búsqueda."""
    if not seerr.json("/settings/main").get("enableSpecialEpisodes"):
        seerr.json("/settings/main", "POST", {"enableSpecialEpisodes": True})
    api, clave = descargas._esperar(radarr, "la configuración de Radarr", 45, (RuntimeError, ET.ParseError))
    descargas._esperar(lambda: api("system/status"), "Radarr H6", 45, (OSError, descargas.ErrorAPI))
    if api("config/host")["authenticationMethod"] == "none":
        password = secrets.token_urlsafe(27)
        descargas._ajustar(api, "config/host", {
            "authenticationMethod": "forms", "authenticationRequired": "enabled",
            "username": "admin", "password": password, "passwordConfirmation": password,
        })
    raiz = descargas.BIBLIOTECA
    if all(fila["path"] != raiz for fila in api("rootfolder")):
        api("rootfolder", "POST", {"path": raiz})
    descargas._ajustar(api, "config/naming", {
        "movieFolderFormat": "{Movie Title} ({Release Year}) [tmdbid-{TmdbId}]",
    })
    descargas._ajustar(api, "config/mediamanagement", {
        "minimumFreeSpaceWhenImporting": RESERVA_MIB, "skipFreeSpaceCheckWhenImporting": False,
    })
    perfil = next(p["id"] for p in api("qualityprofile") if p["name"] == descargas.PERFIL)
    config = descargas.Configuracion(clave, raiz, perfil, COMPOSE, "", "", 0, RESERVA_MIB, "", "")
    _configurar_radarr(seerr, config, prevent_search=True)
    sonarr.configurar(registrar_serie=False)
    descargas._ajustar(conectar_sonarr()[2], "config/mediamanagement", {
        "minimumFreeSpaceWhenImporting": RESERVA_MIB, "skipFreeSpaceCheckWhenImporting": False,
    })


def conectar_sonarr():
    """Verifica que los índices de Sonarr sean interactivos y sin fuentes alternativas."""
    url, clave, api = sonarr._conectar_api(COMPOSE)
    indices = api("indexer")
    if len(indices) != 1:
        raise RuntimeError("Sonarr debe tener solo la fuente interactiva de H6.")
    indice = indices[0]
    campos = {campo["name"]: campo.get("value") for campo in indice["fields"]}
    if (indice["name"] != sonarr.INDEXADOR or indice["implementation"] != "Torznab"
            or campos.get("baseUrl") != sonarr.FUENTE or campos.get("apiPath") != "/api"
            or indice["enableAutomaticSearch"] or indice["enableRss"] or not indice["enableInteractiveSearch"]
            or any(fila["enableAutomaticAdd"] for fila in api("importlist"))):
        raise RuntimeError("Sonarr debe tener solo la fuente interactiva de H6.")
    perfil = next(p["id"] for p in api("qualityprofile") if p["name"] == sonarr.PERFIL)
    return url, clave, api, perfil, indice["id"]


def sembrar_fuente():
    """Deja activas en la red privada solo las ediciones del perfil H6 elegido."""
    from h3.aceptacion import sembrar

    ofertas = tuple(ACTUAL.episodios)
    if ACTUAL.extension == "mkv":
        ofertas += ("S01E02", "S01E04")
    if os.getenv("H3_PIONEER_COMPLETA") == "1":
        ofertas += ("S01E05", "S01E06")
    sembrar(ofertas)
    return ofertas


class Series:
    """Agrupa los adaptadores Sonarr por serie y comprueba la reserva BitTorrent."""

    def __init__(self, aprobadas):
        """Reconcilia altas por TVDB y construye el catálogo de episodios administrados."""
        url, clave, api, perfil, indice = conectar_sonarr()
        existentes = {fila["tvdbId"]: fila for fila in api("series")}
        self.gestores = {}
        self.episodios = {}
        self.qb, _ = descargas._clave_qb(COMPOSE, sonarr.DESCARGA)
        for tvdb in sorted({fila["series"] for fila in aprobadas}):
            serie = existentes.get(tvdb)
            if serie is None:
                buscadas = api("series/lookup", consulta={"term": f"tvdb:{tvdb}"})
                ficha = next((fila for fila in buscadas if fila["tvdbId"] == tvdb), None)
                if ficha is None:
                    continue
                titulo = ACTUAL.titulo if tvdb == ACTUAL.tvdb else ficha["title"]
                directorio = f"{titulo.replace('/', ' ')} ({ficha['year']}) [tvdbid-{tvdb}]"
                serie = api("series", "POST", {
                    **ficha, "rootFolderPath": sonarr.BIBLIOTECA,
                    "path": f"{sonarr.BIBLIOTECA}/{directorio}",
                    "qualityProfileId": perfil, "monitored": False, "seasonFolder": True,
                    "addOptions": {"monitor": "none", "searchForMissingEpisodes": False,
                                   "searchForCutoffUnmetEpisodes": False},
                })
            if serie["monitored"]:
                raise RuntimeError("La serie de Sonarr tiene monitorización activa fuera del coordinador H6.")
            gestor = sonarr.Sonarr(url, clave, sonarr.BIBLIOTECA, perfil, serie["id"], indice, tvdb)
            self.gestores[tvdb] = gestor
            self.episodios.update((fila["id"], (gestor, fila)) for fila in gestor.catalogo())

    def catalogo(self):
        """Devuelve el catálogo combinado con los IDs locales de episodios."""
        return [fila for _, fila in self.episodios.values()]

    def cola(self):
        """Devuelve la unión de episodios en cola."""
        return set().union(*(gestor.cola() for gestor in self.gestores.values()))

    def ediciones(self, episodio):
        """Devuelve ofertas verificadas con espacio para la adquisición y las descargas pendientes."""
        torrents = descargas._qb(COMPOSE, sonarr.DESCARGA, self.qb, "torrents/info")
        pendiente = sum(max(0, fila["amount_left"]) for fila in torrents)
        bloques, bloque = descargas._exec(COMPOSE, sonarr.SONARR, "stat", "-f", "-c", "%a %S", "/data").split()
        disponible = int(bloques) * int(bloque) - RESERVA - pendiente
        gestor, _ = self.episodios[episodio]
        return [fila for fila in gestor.ediciones(episodio) if 0 < fila["bytes"] <= disponible]

    def solicitar(self, edicion):
        """Encarga al Sonarr correspondiente la edición reservada por el coordinador."""
        return self.episodios[edicion["buscado"]][0].solicitar(edicion)

    def observados(self, edicion):
        """Reconcilia episodios persistidos contra la cola, archivos e historial de Sonarr."""
        for episodio in edicion["episode_ids"]:
            if episodio in self.episodios:
                return self.episodios[episodio][0].observados(edicion)
        return set()


def orden_importacion(api, movie, ruta):
    """Recupera un comando activo para la ruta o solicita una importación única."""
    for comando in api("command"):
        if (comando.get("name") == "DownloadedMoviesScan" and comando["status"] in ("queued", "started")
                and (comando.get("body") or {}).get("path") == ruta):
            return comando["id"]
    candidatos = api("manualimport?" + urlencode({"folder": ruta.rsplit("/", 1)[0]}))
    if not any(fila["path"] == ruta and (fila.get("movie") or {}).get("id") == movie["id"]
               and not fila["rejections"] for fila in candidatos):
        raise RuntimeError("Radarr no aceptó la identidad, el archivo o la calidad de la edición HTTPS.")
    return api("command", "POST", {"name": "DownloadedMoviesScan", "path": ruta, "importMode": "Copy"})["id"]
