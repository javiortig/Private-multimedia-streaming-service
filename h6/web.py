"""Sirve el formulario y los estados H6 en loopback con identidad de Jellyfin.

El navegador conserva solo una cookie HttpOnly de sesión. Cada consulta
verifica la cuenta en Jellyfin. Las peticiones se escriben en SQLite local.
"""

from html import escape
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import re
import secrets
from threading import Lock, Thread
from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs
import uuid

from reproductor import Client, URL
from . import peticiones
from .servicio import DB


PORT = int(os.environ.get("H6_PORT", "19680"))
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
SESIONES = {}
SESIONES_LOCK = Lock()
DURACION_SESION = 86400
ESTADOS = {
    "identificacion": "Espera identificación", "edicion": "Espera una edición",
    "cola": "En cola", "disponible": "Se puede reproducir",
}
ESTILO = """body{font:1rem/1.5 system-ui,sans-serif;background:#10131a;color:#ecedf4;margin:0}
main{width:min(43rem,calc(100% - 2rem));margin:3rem auto}
a{color:#9eead7}h1{line-height:1.15}h1,h2{letter-spacing:-.025em}
fieldset,article{border:1px solid #49516a;border-radius:12px;padding:1rem;margin:1rem 0;background:#1a2030}
label{display:block;margin:.75rem 0}input,select,button{box-sizing:border-box;font:inherit;border-radius:6px;padding:.6rem}
input,select{width:100%;margin-top:.25rem;color:inherit;background:#10131a;border:1px solid #697390}
button{color:#10251f;background:#9eead7;border:0;font-weight:650;cursor:pointer}
:focus-visible{outline:2px solid #ffdc80;outline-offset:3px}p[role=alert]{color:#ffcbab}
""".replace("\n", "")
FORMULARIO = """
<form method="post" action="/peticiones"><fieldset><legend>Solicitar por título</legend>
<label>Título <input name="titulo" required maxlength="200"></label>
<label for="tipo">Tipo</label><select id="tipo" name="tipo"><option value="movie">Película</option><option value="tv">Serie</option></select>
<label>Año, si se conoce <input type="number" inputmode="numeric" name="anio" min="1000" max="9999"></label>
<label>Temporada, si es una serie <input type="number" inputmode="numeric" name="temporada" min="0" max="999"></label>
<button>Registrar petición</button></fieldset></form>
"""
LOGIN = """
<form method="post" action="/entrar"><fieldset><legend>Cuenta de Jellyfin</legend>
<label>Usuario <input name="usuario" autocomplete="username" required></label>
<label>Contraseña <input type="password" name="clave" autocomplete="current-password" required></label>
<button>Entrar</button></fieldset></form>
"""


def invitado(user):
    """Indica si el usuario autenticado es un invitado privado habilitado."""
    politica = user["Policy"]
    return politica["IsHidden"] and not politica["IsAdministrator"] and not politica["IsDisabled"]


def tarjeta(fila):
    """Renderiza una petición propia y enlaza el contenido si Jellyfin lo indexó."""
    obra = escape(fila["titulo"])
    anio = f" ({fila['anio']})" if fila["anio"] else ""
    temporada = f" · Temporada {fila['temporada']}" if fila["tipo"] == "tv" else ""
    detalle = escape(fila["detalle"] or "")
    item = fila["item"]
    enlace = ""
    if item:
        destino = URL + "/Moonfin/Web/"
        # Moonfin resuelve los enlaces a ítems desde la búsqueda de su biblioteca.
        enlace = f'<p><a href="{destino}">Abrir Moonfin</a></p>'
    return (
        f"<article><strong>{obra}{anio}{temporada}</strong>"
        f"<div>{ESTADOS[fila['estado']]}</div><div>{detalle}</div>{enlace}</article>"
    )


def guardar_sesion(token):
    """Guarda el token Jellyfin solo en el servidor y devuelve un identificador de sesión."""
    clave = secrets.token_hex(32)
    ahora = monotonic()
    with SESIONES_LOCK:
        for id_sesion, (_, vence) in tuple(SESIONES.items()):
            if vence <= ahora:
                SESIONES.pop(id_sesion)
        SESIONES[clave] = (token, ahora + DURACION_SESION)
    return clave


class Portal(BaseHTTPRequestHandler):
    """Valida las sesiones y sirve HTML sin registrar credenciales ni títulos."""

    def log_message(self, *_):
        """Evita escribir en trazas las rutas visitadas o los datos de sesión."""

    def csrf(self):
        """Lee el código CSRF válido que está ligado al navegador."""
        entrada = SimpleCookie(self.headers.get("Cookie", "")).get("h6csrf")
        valor = entrada.value if entrada else ""
        return valor if re.fullmatch(r"[a-f0-9]{64}", valor) else None

    def responder(self, contenido="", *, status=200, token=None, location=None):
        """Envía una página local o una redirección con cabeceras restrictivas."""
        csrf = self.csrf() or secrets.token_hex(32)
        campo = f'<input type="hidden" name="csrf" value="{csrf}">'
        contenido = re.sub(
            r'(<form method="post" action="/(?:entrar|peticiones|salir)">)', r"\1" + campo, contenido
        )
        alerta = ""
        if self.path == "/" and status == 200:
            alerta = '<p><a href="' + URL + '/Moonfin/Web/">Moonfin</a></p>'
        payload = (
            '<!doctype html><html lang="es"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Peticiones multimedia</title><style>{ESTILO}</style>'
            f'<main><h1>Peticiones multimedia</h1>{alerta}{contenido}</main></html>'
        ).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'")
        if not self.csrf():
            self.send_header("Set-Cookie", f"h6csrf={csrf}; Path=/; HttpOnly; SameSite=Strict")
        if token is not None:
            cookie = SimpleCookie()
            cookie["h6"] = token
            cookie["h6"]["path"] = "/"
            cookie["h6"]["httponly"] = True
            cookie["h6"]["samesite"] = "Strict"
            cookie["h6"]["max-age"] = DURACION_SESION if token else 0
            self.send_header("Set-Cookie", cookie["h6"].OutputString())
        if location:
            self.send_header("Location", location)
        self.end_headers()
        self.wfile.write(payload)

    def cookie_sesion(self):
        """Recupera el identificador de sesión del portal de la cookie local."""
        session = SimpleCookie(self.headers.get("Cookie", "")).get("h6")
        return session.value if session else None

    def sesion(self):
        """Devuelve cliente y usuario de una sesión Jellyfin aún habilitada."""
        with SESIONES_LOCK:
            entrada = SESIONES.get(self.cookie_sesion())
        if entrada is None or entrada[1] <= monotonic():
            return None, None
        client = Client("h6-portal")
        client.token = entrada[0]
        try:
            user = client.json("/Users/Me")
        except HTTPError as error:
            if error.code not in (401, 403):
                raise
            return None, None
        return (client, user) if invitado(user) else (None, None)

    def do_GET(self):
        """Muestra la entrada o la lista privada, según la cuenta activa."""
        if self.headers.get("Host") not in ALLOWED_HOSTS or self.path != "/":
            self.responder(status=404)
            return
        try:
            _, user = self.sesion()
            if user is None:
                self.responder(LOGIN)
                return
            with peticiones.abrir(DB) as db:
                filas = peticiones.de_invitado(db, user["Id"].replace("-", "").lower())
            items = "".join(tarjeta(fila) for fila in filas) or "<p>Todavía no tienes peticiones.</p>"
            self.responder(
                f"<h2>Mis peticiones</h2>{items}{FORMULARIO}"
                '<form method="post" action="/salir"><button>Cerrar sesión</button></form>'
            )
        except (URLError, OSError):
            self.responder("<p role=alert>El servidor multimedia no responde.</p>", status=503)

    def do_POST(self):
        """Acepta formularios del mismo origen con un cuerpo acotado."""
        host = self.headers.get("Host")
        if host not in ALLOWED_HOSTS or self.headers.get("Sec-Fetch-Site") == "cross-site":
            self.responder(status=403)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 <= size <= 4096 or self.headers.get_content_type() != "application/x-www-form-urlencoded":
                self.responder(status=400)
                return
            campos = {k: v[0] for k, v in parse_qs(self.rfile.read(size).decode(), keep_blank_values=True).items()}
            csrf = self.csrf()
            if not csrf or not secrets.compare_digest(csrf, campos.get("csrf", "")):
                self.responder(status=403)
                return
            if self.path == "/entrar":
                client = Client(f"h6-portal-{uuid.uuid4()}")
                try:
                    data = client.json("/Users/AuthenticateByName", "POST", {
                        "Username": campos.get("usuario", ""), "Pw": campos.get("clave", ""),
                    })
                    if invitado(data["User"]):
                        self.responder(status=303, token=guardar_sesion(data["AccessToken"]), location="/")
                        return
                    client.token = data["AccessToken"]
                    client.json("/Sessions/Logout", "POST")
                except HTTPError as error:
                    if error.code not in (400, 401, 403):
                        raise
                self.responder("<p role=alert>La cuenta no pudo iniciar sesión.</p>" + LOGIN, status=401)
                return
            client, user = self.sesion()
            if user is None:
                self.responder(LOGIN, status=401)
            elif self.path == "/peticiones":
                with peticiones.abrir(DB) as db:
                    peticiones.registrar(db, user["Id"].replace("-", "").lower(), campos)
                self.responder(status=303, location="/")
            elif self.path == "/salir":
                client.json("/Sessions/Logout", "POST")
                with SESIONES_LOCK:
                    SESIONES.pop(self.cookie_sesion(), None)
                self.responder(status=303, token="", location="/")
            else:
                self.responder(status=404)
        except ValueError as error:
            self.responder(f"<p role=alert>{escape(str(error))}</p>{FORMULARIO}", status=400)
        except (URLError, OSError):
            self.responder("<p role=alert>El servidor multimedia no responde.</p>", status=503)


def servir(despachar):
    """Mantiene el coordinador activo junto al servidor de invitados local."""
    with ThreadingHTTPServer(("127.0.0.1", PORT), Portal) as server:
        Thread(target=despachar, daemon=True).start()
        print(f"Peticiones H6: http://127.0.0.1:{PORT}/", flush=True)
        server.serve_forever()
