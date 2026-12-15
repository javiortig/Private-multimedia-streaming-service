"""Sirve los torrents sintéticos de H3 a Sonarr y sus pares locales.

Lee los MKV de /fixture y ofrece un índice Torznab y trackers privados en
fuente-h3:8080. Cada edición tiene su propia tabla temporal de pares.
"""

from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree as ET

from h4.fuente import Edicion, TORZNAB, Tracker, bencode


ORIGEN = "http://fuente-h3:8080"


@dataclass(frozen=True)
class Serie:
    """Describe los episodios autorizados y los metadatos de su edición."""

    titulo: str
    anio: int
    tvdb: int
    tmdb: int
    prefijo: str
    sufijo: str
    extension: str
    episodios: dict[str, tuple[int, tuple[int, ...]]]
    nombre_fuente: str
    perfil: str
    calidad: str


SERIES = {
    "muestra": Serie(
        "The Office", 2005, 73244, 2316, "The.Office.US", "1080p.WEB-DL.AAC2.0.H264-H3", "mkv",
        {"S01E01": (1, (1,)), "S01E03": (1, (3,)), "S01E03E04": (1, (3, 4)),
         "S01E05": (1, (5,)), "S01E06": (1, (6,)), "S02E01": (2, (1,))},
        "Fuente sintética H3", "HD-1080p", "WEBDL-1080p",
    ),
    "pioneer-one": Serie(
        "Pioneer One", 2010, 170551, 33050, "Pioneer.One", "720p.WEB-DL.AAC2.0.H264-H5", "mp4",
        {f"S01E{numero:02d}": (1, (numero,)) for numero in range(1, 5)},
        "Pioneer One H5", "HD-720p", "WEBDL-720p",
    ),
}
ACTUAL = SERIES[os.getenv("H3_SERIE", "muestra")]
TVDB_ID, TMDB_ID, EPISODIOS = str(ACTUAL.tvdb), str(ACTUAL.tmdb), ACTUAL.episodios


@dataclass(frozen=True)
class Oferta:
    """Conserva el título, la cobertura y el torrent privado de una edición."""

    titulo: str
    temporada: int
    episodios: tuple[int, ...]
    edicion: Edicion
    tracker: Tracker


def capacidades():
    """Describe las búsquedas de serie y las categorías admitidas por el índice."""
    root = ET.Element("caps")
    ET.SubElement(root, "server", title=ACTUAL.nombre_fuente)
    ET.SubElement(root, "limits", max="50", default="50")
    searching = ET.SubElement(root, "searching")
    ET.SubElement(searching, "search", available="yes", supportedParams="q")
    ET.SubElement(searching, "tv-search", available="yes", supportedParams="q,tvdbid,tmdbid,season,ep")
    categories = ET.SubElement(root, "categories")
    television = ET.SubElement(categories, "category", id="5000", name="TV")
    ET.SubElement(television, "subcat", id="5040", name="TV/HD")
    return root


def coincide(oferta, params):
    """Indica si una edición coincide con la serie, temporada y episodio buscados."""
    if params.get("tvdbid", [TVDB_ID])[0] != TVDB_ID or params.get("tmdbid", [TMDB_ID])[0] != TMDB_ID:
        return False
    titulo = re.sub(r"[^a-z0-9]", "", params.get("q", [""])[0].casefold())
    esperado = re.sub(r"[^a-z0-9]", "", ACTUAL.titulo.casefold())
    if titulo and esperado not in titulo:
        return False
    try:
        temporada = int(params.get("season", [oferta.temporada])[0])
        episodio = params.get("ep", [None])[0]
        categoria = params.get("cat", ["5000"])[0].split(",")
        return (temporada == oferta.temporada and (episodio is None or int(episodio) in oferta.episodios)
                and bool({"5000", "5040"}.intersection(categoria)))
    except ValueError:
        return False


def resultados(ofertas, params):
    """Devuelve el RSS de las ediciones que coinciden con la búsqueda de Sonarr."""
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = ACTUAL.nombre_fuente
    ET.SubElement(channel, "link").text = ORIGEN
    ET.SubElement(channel, "description").text = "Episodios de ensayo"
    validas = [(key, oferta) for key, oferta in ofertas.items() if coincide(oferta, params)]
    ET.SubElement(channel, f"{{{TORZNAB}}}response", offset="0", total=str(len(validas)))
    for key, oferta in validas:
        url = f"{ORIGEN}/release/{key}.torrent"
        tamano = str(oferta.edicion.tamano)
        item = ET.SubElement(channel, "item")
        for field, value in (("title", oferta.titulo), ("guid", url), ("link", url),
                             ("pubDate", oferta.edicion.fecha), ("size", tamano)):
            ET.SubElement(item, field).text = value
        ET.SubElement(item, "enclosure", url=url, length=tamano, type="application/x-bittorrent")
        semillas, restantes = oferta.tracker.recuento()
        for name, value in (("category", 5040), ("tvdbid", TVDB_ID), ("size", tamano),
                            ("seeders", semillas), ("peers", semillas + restantes),
                            ("infohash", oferta.edicion.info_hash.hex())):
            ET.SubElement(item, f"{{{TORZNAB}}}attr", name=name, value=str(value))
    return rss


class Fuente(BaseHTTPRequestHandler):
    """Atiende el índice, los torrents y los anuncios de los pares del laboratorio."""

    def log_request(self, code="-", size="-"):
        """Registra estado y ruta sin incluir los parámetros del tracker."""
        self.log_message("%s %s %s %s", self.command, self.path.partition("?")[0], code, size)

    def responder(self, tipo, datos):
        """Escribe el cuerpo de respuesta con longitud y tipo explícitos."""
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        """Enruta salud, búsqueda, descarga o anuncio de pares de una edición."""
        url = urlsplit(self.path)
        ofertas = self.server.ofertas
        if url.path == "/health":
            self.responder("text/plain", b"ok\n")
        elif url.path == "/api":
            params = parse_qs(url.query)
            accion = params.get("t", [""])[0]
            if accion == "caps":
                xml = capacidades()
            elif accion in {"search", "tvsearch"}:
                xml = resultados(ofertas, params)
            else:
                xml = ET.Element("error", code="202", description="Operación no disponible")
            self.responder("application/xml", ET.tostring(xml, encoding="utf-8", xml_declaration=True))
        elif url.path.startswith("/release/") and (key := url.path[9:].removesuffix(".torrent")) in ofertas:
            self.responder("application/x-bittorrent", ofertas[key].edicion.torrent)
        elif url.path.startswith("/announce/") and (key := url.path[10:]) in ofertas:
            tracker = ofertas[key].tracker
            self.responder("text/plain", bencode(tracker.anunciar(self.client_address[0], url.query)))
        else:
            self.send_error(404)


def main():
    """Carga las ediciones de muestra y abre el servidor interno hasta su parada."""
    episodios_publicados = dict(EPISODIOS)
    if ACTUAL is SERIES["pioneer-one"] and os.getenv("H3_PIONEER_COMPLETA") == "1":
        episodios_publicados.update({"S01E05": (1, (5,)), "S01E06": (1, (6,))})
    if ACTUAL is SERIES["muestra"] and os.getenv("H3_SIN_EPISODIOS_PREVIOS") == "1":
        episodios_publicados.update({"S01E02": (1, (2,)), "S01E04": (1, (4,))})
    ofertas = {}
    for key, (temporada, episodios) in episodios_publicados.items():
        titulo = f"{ACTUAL.prefijo}.{key}.{ACTUAL.sufijo}"
        archivo = Path("/fixture", f"{titulo}.{ACTUAL.extension}")
        edicion = Edicion.cargar(archivo, f"{ORIGEN}/announce/{key}")
        ofertas[key] = Oferta(titulo, temporada, episodios, edicion, Tracker(edicion.info_hash))
    with ThreadingHTTPServer(("0.0.0.0", 8080), Fuente) as server:
        server.ofertas = ofertas
        server.serve_forever()


if __name__ == "__main__":
    main()
