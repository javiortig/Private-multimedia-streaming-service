"""Publique la película sintética de H4 como fuente Torznab y torrent privado.

Lea el único MKV de /fixture al arrancar y construya el torrent en memoria.
Sirva HTTP en el puerto 8080 de la red interna de Compose como fuente-h4.
Los anuncios de pares IPv4 locales caducan en memoria y no se guardan en disco.
"""

import re
import os
import struct
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import format_datetime
from hashlib import sha1
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
from threading import Lock
from time import monotonic
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree as ET


ORIGEN = "http://fuente-h4:8080"
TORRENT_URL = f"{ORIGEN}/release.torrent"
CATEGORIAS = {"2000", "2040"}
PIEZA = 256 * 1024
INTERVALO = 30
# libtorrent puede espaciar los anuncios más de lo que pide el tracker.
VIGENCIA_PAR = 15 * 60
REDES_PRIVADAS = tuple(
    IPv4Network(red) for red in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)

TORZNAB = "http://torznab.com/schemas/2015/feed"
ET.register_namespace("torznab", TORZNAB)


@dataclass(frozen=True)
class Pelicula:
    """Identifica la edición aprobada y las pistas esperadas en su MKV."""

    clave: str
    titulo: str
    anio: int
    tmdb: int
    nombre: str
    alto: int
    audio: tuple[str, ...]
    codec: str
    descripcion: str


PELICULAS = {
    "muestra": Pelicula("muestra", "A Trip to the Moon", 1917, 174695,
                        "A.Trip.to.the.Moon.1917.1080p.WEB-DL.AAC2.0.H264-LABH4",
                        1080, ("es", "en"), "aac", "Película sintética de H4."),
    "sintel": Pelicula("sintel", "Sintel", 2010, 45745, "Sintel.2010.1080p.WEB-DL.DD5.1.H264-LABH5",
                       818, ("en",), "ac3", "Sintel (2010), Blender Foundation | CC BY 3.0."),
}
ACTUAL = PELICULAS[os.getenv("H4_PELICULA", "muestra")]
TITULO, ANIO, TMDB, EDICION = ACTUAL.titulo, str(ACTUAL.anio), str(ACTUAL.tmdb), ACTUAL.nombre
PELICULA = Path("/fixture", f"{EDICION}.mkv")


def bencode(valor):
    """Codifique enteros, bytes y diccionarios de claves bytes en orden canónico."""
    if isinstance(valor, int):
        return f"i{valor}e".encode("ascii")
    if isinstance(valor, bytes):
        return str(len(valor)).encode("ascii") + b":" + valor
    return b"d" + b"".join(
        bencode(clave) + bencode(valor[clave]) for clave in sorted(valor)
    ) + b"e"


@dataclass(frozen=True)
class Edicion:
    """Contenga la metainformación inmutable que comparte el índice y el tracker."""

    torrent: bytes
    info_hash: bytes
    tamano: int
    fecha: str

    @classmethod
    def cargar(cls, pelicula, tracker_url=f"{ORIGEN}/announce"):
        """Calcule el torrent privado v1 de `pelicula` para el tracker indicado."""
        piezas = bytearray()
        tamano = 0
        with pelicula.open("rb") as archivo:
            while bloque := archivo.read(PIEZA):
                piezas.extend(sha1(bloque).digest())
                tamano += len(bloque)
        if not tamano:
            raise ValueError(f"El archivo de ensayo está vacío: {pelicula}")

        info = {
            b"length": tamano,
            b"name": pelicula.name.encode("utf-8"),
            b"piece length": PIEZA,
            b"pieces": bytes(piezas),
            b"private": 1,
        }
        torrent = bencode({b"announce": tracker_url.encode("ascii"), b"info": info})
        fecha = format_datetime(datetime.now(timezone.utc), usegmt=True)
        return cls(torrent, sha1(bencode(info)).digest(), tamano, fecha)


@dataclass(frozen=True)
class Par:
    """Guarde el extremo anunciado y el estado temporal de un cliente BitTorrent."""

    extremo: bytes
    restante: int
    caducidad: float


class Tracker:
    """Mantenga exclusivamente los pares con anuncios vigentes para esta edición."""

    def __init__(self, info_hash):
        """Prepare una tabla de pares en memoria protegida entre peticiones HTTP."""
        self.info_hash = info_hash
        self.pares = {}
        self.bloqueo = Lock()

    def _activos(self, ahora):
        """Retire los pares caducados y devuelva una instantánea con el bloqueo tomado."""
        self.pares = {
            peer_id: par for peer_id, par in self.pares.items() if par.caducidad > ahora
        }
        return tuple(self.pares.values())

    def recuento(self):
        """Devuelva los pares completos e incompletos que figuran en el tracker."""
        with self.bloqueo:
            activos = self._activos(monotonic())
        completos = sum(par.restante == 0 for par in activos)
        return completos, len(activos) - completos

    def anunciar(self, ip, consulta):
        """Registre un par local o su salida y devuelva un anuncio IPv4 compacto.

        La consulta se descodifica en Latin-1 para conservar los bytes del hash y
        del identificador de par. Use la IP de la conexión, sin confiar en la URL.
        """
        try:
            parametros = parse_qs(consulta, encoding="latin-1")
            direccion = IPv4Address(ip)
            info_hash = parametros["info_hash"][0].encode("latin-1")
            peer_id = parametros["peer_id"][0].encode("latin-1")
            puerto = int(parametros["port"][0])
            restante = int(parametros["left"][0])
            limite = min(max(int(parametros.get("numwant", ["50"])[0]), 0), 50)
        except (KeyError, ValueError):
            return {b"failure reason": b"Anuncio no valido"}
        if self.info_hash != info_hash:
            return {b"failure reason": b"Torrent desconocido"}
        if not (direccion.is_loopback or any(direccion in red for red in REDES_PRIVADAS)):
            return {b"failure reason": b"Solo se admiten pares IPv4 locales"}
        if len(peer_id) != 20 or not 1 <= puerto <= 65535 or restante < 0:
            return {b"failure reason": b"Anuncio no valido"}

        extremo = direccion.packed + struct.pack("!H", puerto)
        evento = parametros.get("event", [""])[0]
        with self.bloqueo:
            ahora = monotonic()
            if evento == "stopped":
                self.pares.pop(peer_id, None)
            else:
                self.pares[peer_id] = Par(extremo, restante, ahora + VIGENCIA_PAR)
            activos = self._activos(ahora)

        completos = sum(par.restante == 0 for par in activos)
        pares = [par.extremo for par in activos if par.extremo != extremo]
        return {
            b"complete": completos,
            b"incomplete": len(activos) - completos,
            b"interval": INTERVALO,
            b"peers": b"".join(pares[:limite]),
        }


def capacidades():
    """Declare las búsquedas y categorías de películas compatibles con el índice."""
    caps = ET.Element("caps")
    ET.SubElement(caps, "server", version="1.0", title="Fuente local H4")
    ET.SubElement(caps, "limits", max="1", default="1")
    busquedas = ET.SubElement(caps, "searching")
    ET.SubElement(busquedas, "search", available="yes", supportedParams="q")
    ET.SubElement(
        busquedas, "movie-search", available="yes", supportedParams="q,tmdbid,year"
    )
    categorias = ET.SubElement(caps, "categories")
    cine = ET.SubElement(categorias, "category", id="2000", name="Movies")
    ET.SubElement(cine, "subcat", id="2040", name="HD")
    return caps


def coincide(parametros):
    """Indique si el título, año, TMDB y categorías solicitados admiten la edición."""
    categoria = parametros.get("cat", [""])[0]
    if categoria and CATEGORIAS.isdisjoint(map(str.strip, categoria.split(","))):
        return False
    tmdb = parametros.get("tmdbid", [""])[0]
    anio = parametros.get("year", [""])[0]
    if (tmdb and tmdb != TMDB) or (anio and anio != ANIO):
        return False

    palabras = re.findall(r"\w+", parametros.get("q", [""])[0].casefold())
    titulo = re.findall(r"\w+", f"{TITULO} {ANIO}".casefold())
    return set(palabras).issubset(titulo)


def buscar(parametros, edicion, tracker):
    """Construya un canal RSS válido con cero o un ítem y estadísticas vigentes."""
    try:
        offset = max(int(parametros.get("offset", ["0"])[0]), 0)
        limite = max(int(parametros.get("limit", ["1"])[0]), 0)
    except ValueError:
        return ET.Element("error", code="201", description="Paginación no válida")

    rss = ET.Element("rss", version="2.0")
    canal = ET.SubElement(rss, "channel")
    ET.SubElement(canal, "title").text = "Fuente local H4"
    ET.SubElement(canal, "link").text = f"{ORIGEN}/api"
    ET.SubElement(canal, "description").text = ACTUAL.descripcion
    total = int(coincide(parametros))
    ET.SubElement(canal, f"{{{TORZNAB}}}response", offset=str(offset), total=str(total))
    if not total or offset or not limite:
        return rss

    item = ET.SubElement(canal, "item")
    ET.SubElement(item, "title").text = EDICION
    ET.SubElement(item, "guid", isPermaLink="false").text = edicion.info_hash.hex()
    ET.SubElement(item, "link").text = TORRENT_URL
    ET.SubElement(item, "description").text = ACTUAL.descripcion
    ET.SubElement(item, "pubDate").text = edicion.fecha
    ET.SubElement(item, "category").text = "Movies/HD"
    ET.SubElement(item, "size").text = str(edicion.tamano)
    ET.SubElement(
        item, "enclosure", url=TORRENT_URL, length=str(edicion.tamano),
        type="application/x-bittorrent",
    )
    completos, incompletos = tracker.recuento()
    atributos = (
        ("category", "2000"), ("category", "2040"), ("tmdbid", TMDB),
        ("size", edicion.tamano), ("infohash", edicion.info_hash.hex()),
        ("seeders", completos), ("leechers", incompletos),
        ("peers", completos + incompletos),
    )
    for nombre, valor in atributos:
        ET.SubElement(item, f"{{{TORZNAB}}}attr", name=nombre, value=str(valor))
    return rss


class Servidor(ThreadingHTTPServer):
    """Comparta un torrent y su tracker entre los manejadores de peticiones."""

    def __init__(self, direccion, edicion):
        """Prepare el tracker, abra el puerto y asocie las peticiones al manejador."""
        self.edicion = edicion
        self.tracker = Tracker(edicion.info_hash)
        super().__init__(direccion, Fuente)


class Fuente(BaseHTTPRequestHandler):
    """Atienda el índice, el tracker, el torrent y la comprobación de salud."""

    def log_request(self, code="-", size="-"):
        """Registre la ruta y el estado HTTP sin incluir los parámetros."""
        self.log_message("%s %s %s %s", self.command, self.path.partition("?")[0], code, size)

    def responder(self, tipo, cuerpo, cabeceras=()):
        """Envíe una respuesta HTTP 200 con longitud y tipo de contenido explícitos."""
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        for nombre, valor in cabeceras:
            self.send_header(nombre, valor)
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        """Sirva una ruta GET conocida o devuelva HTTP 404."""
        destino = urlsplit(self.path)
        if destino.path == "/health":
            self.responder("text/plain; charset=utf-8", b"ok\n")
        elif destino.path == "/release.torrent":
            self.responder(
                "application/x-bittorrent",
                self.server.edicion.torrent,
                (("Content-Disposition", f'attachment; filename="{EDICION}.torrent"'),),
            )
        elif destino.path == "/announce":
            anuncio = self.server.tracker.anunciar(self.client_address[0], destino.query)
            self.responder("text/plain", bencode(anuncio))
        elif destino.path == "/api":
            self.servir_api(parse_qs(destino.query))
        else:
            self.send_error(404)

    def servir_api(self, parametros):
        """Devuelva las capacidades, los resultados o un error Torznab en XML."""
        accion = parametros.get("t", [""])[0]
        if accion == "caps":
            raiz = capacidades()
        elif accion in ("search", "movie"):
            raiz = buscar(parametros, self.server.edicion, self.server.tracker)
        else:
            raiz = ET.Element("error", code="202", description="Operación no disponible")
        self.responder(
            "application/xml; charset=utf-8",
            ET.tostring(raiz, encoding="utf-8", xml_declaration=True),
        )


def main():
    """Cargue el archivo de ensayo y sirva peticiones hasta detener el proceso."""
    with Servidor(("0.0.0.0", 8080), Edicion.cargar(PELICULA)) as servidor:
        servidor.serve_forever()


if __name__ == "__main__":
    main()
