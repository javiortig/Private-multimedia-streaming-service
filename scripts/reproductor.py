#!/usr/bin/env python3
"""Arranque y prueba local de Moonfin con Jellyfin.

La CLI recibe `iniciar` o `probar` y usa la biblioteca estándar de Python.
Lee `cuentas.json` en `MULTIMEDIA_LOCAL`, que por defecto es `.local`.
Elige el puerto en 127.0.0.1 mediante `JELLYFIN_PORT`.
`iniciar` prepara Moonbase, Jellyfin y las cuentas y bibliotecas de ensayo.
`probar` comprueba el acceso al MP4 y actualiza el progreso de Ana.
Cada acción imprime su resultado o termina con un error.
"""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import uuid
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LOCAL = Path(os.getenv("MULTIMEDIA_LOCAL", ROOT / ".local")).resolve()
ACCOUNTS = LOCAL / "cuentas.json"
URL = f"http://127.0.0.1:{int(os.getenv('JELLYFIN_PORT', '18096'))}"
PLUGIN_URL = "https://github.com/Moonfin-Client/Plugin/releases/download/3.1.1/Moonfin.Server-3.1.1.0.zip"
PLUGIN_SHA = "b1bef7a0bf806c13ae16e1d5777ccdccdb991f4eedbefbbb08612d8cd65df5b2"
GUESTS = ("ana", "luis")


def digest(path):
    """Devuelve el SHA-256 hexadecimal del archivo en `path`."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def install_plugin():
    """Instala la versión fijada de Moonbase en el directorio local de Jellyfin.

    Reutiliza el ZIP de `.local` si su SHA-256 coincide. Conserva una
    instalación previa si la DLL coincide con la del ZIP y existe el
    índice web. Lanza RuntimeError si detecta un paquete descargado o
    un directorio ya instalado que difieren de lo esperado.
    """
    archive = LOCAL / "plugin.zip"
    if not archive.is_file() or digest(archive) != PLUGIN_SHA:
        with tempfile.NamedTemporaryFile(dir=LOCAL) as download:
            with urlopen(PLUGIN_URL, timeout=90) as response:
                shutil.copyfileobj(response, download)
            download.flush()
            if digest(Path(download.name)) != PLUGIN_SHA:
                raise RuntimeError("La descarga de Moonbase no coincide con el SHA-256 fijado.")
            shutil.copyfile(download.name, archive)
    plugins = LOCAL / "jellyfin" / "plugins"
    plugins.mkdir(parents=True, exist_ok=True)
    target = plugins / "Moonfin"
    with zipfile.ZipFile(archive) as zip_file:
        if target.exists():
            dll = target / "Moonfin.Server.dll"
            if (dll.is_file() and digest(dll) == hashlib.sha256(zip_file.read(dll.name)).hexdigest()
                    and (target / "frontend/index.html").is_file()):
                return
            raise RuntimeError("La instalación existente de Moonbase difiere del paquete esperado.")
        with tempfile.TemporaryDirectory(dir=LOCAL) as staging:
            prepared = Path(staging) / "Moonfin"
            zip_file.extractall(prepared)
            # Publica el directorio entero para evitar una instalación parcial.
            prepared.rename(target)


def accounts(create=False):
    """Devuelve las claves de ensayo por nombre de usuario.

    Si `create` es verdadero y falta el archivo, genera las contraseñas
    y publica el JSON mediante un reemplazo atómico en `.local`. Lanza
    RuntimeError si el archivo falta o concede permisos al grupo u otros.
    """
    if not ACCOUNTS.exists() and create:
        passwords = {user: secrets.token_urlsafe(24) for user in ("admin", *GUESTS)}
        with tempfile.NamedTemporaryFile(mode="w", dir=LOCAL, delete=False) as out:
            json.dump(passwords, out, indent=2)
            out.write("\n")
        os.replace(out.name, ACCOUNTS)
    if not ACCOUNTS.is_file():
        raise RuntimeError("Falta .local/cuentas.json. Inicie primero el laboratorio.")
    if ACCOUNTS.stat().st_mode & 0o077:
        raise RuntimeError("Ajuste los permisos de .local/cuentas.json a 0600.")
    return json.loads(ACCOUNTS.read_text())


class Client:
    """Envía peticiones a Jellyfin con identidad de dispositivo y token opcional."""

    def __init__(self, device="setup", *, origin=URL):
        """Crea un cliente sin token para el origen y dispositivo indicados."""
        self.token = None
        self.device = device
        self.origin = origin

    def request(self, path, method="GET", body=None, query=None, headers=None):
        """Abre una respuesta HTTP para `path` en el Jellyfin local.

        Usa el verbo `method`, codifica `body` como JSON y añade `query`
        a la URL. Los `headers` de la llamada pueden sobrescribir los
        predeterminados. El llamante cierra la respuesta. Propaga errores
        HTTP y de conexión, con un timeout de 20 segundos para la E/S.
        """
        auth = f'MediaBrowser Client="Laboratorio", Device="Ensayo", DeviceId="{self.device}", Version="1.0"'
        if self.token:
            auth += f', Token="{self.token}"'
        address = self.origin + path
        if query:
            address += "?" + urlencode(query)
        data = json.dumps(body).encode() if body is not None else None
        return urlopen(Request(address, method=method, data=data, headers={
            "Content-Type": "application/json", "Authorization": auth, **(headers or {})
        }), timeout=20)

    def json(self, path, method="GET", body=None, **query):
        """Lee el JSON para `path` con `method`, `body` y parámetros `query`.

        Cierra la respuesta y devuelve su contenido decodificado o None
        si está vacía. Propaga errores HTTP y de decodificación.
        """
        with self.request(path, method, body, query=query) as response:
            payload = response.read()
        return json.loads(payload) if payload else None


@contextmanager
def session(user, password, device):
    """Abre una sesión de Jellyfin para `user` con su `password` desde `device`.

    Entrega un Client autenticado y solicita el cierre de sesión al salir
    del contexto, incluso si falla su bloque.
    """
    client = Client(device)
    result = client.json("/Users/AuthenticateByName", "POST", {"Username": user, "Pw": password})
    client.token = result["AccessToken"]
    try:
        yield client
    finally:
        client.json("/Sessions/Logout", "POST")


def wait_for(description, check, timeout=100):
    """Devuelve el primer resultado verdadero de `check()`.

    Espera un segundo antes de reintentar ante un resultado falso,
    un error HTTP 5xx o un fallo de red. Propaga los errores HTTP con
    código inferior a 500. Comprueba el plazo `timeout` en segundos
    entre intentos y, al agotarse, lanza RuntimeError con `description`.
    """
    end = time.monotonic() + timeout
    while True:
        try:
            result = check()
            if result:
                return result
        except HTTPError as exc:
            if exc.code < 500:
                raise
        except (URLError, TimeoutError, ConnectionError):
            pass
        if time.monotonic() >= end:
            raise RuntimeError(f"Se agotó la espera de {description}.")
        time.sleep(1)


def start():
    """Arranca Jellyfin en Compose y prepara el laboratorio local.

    Instala Moonbase y espera al endpoint público de Jellyfin. Completa
    el asistente inicial cuando procede, reutiliza las cuentas y
    bibliotecas existentes y aplica la política de invitado. Si una
    biblioteca esperada apunta a otra ruta, lanza RuntimeError. Solicita
    un refresco e imprime la URL de Moonfin y la ruta de las credenciales.
    """
    install_plugin()
    subprocess.run(["docker", "compose", "up", "-d", "jellyfin"], cwd=ROOT, check=True)
    public = Client()

    def ready_info():
        """Devuelve la información pública con el estado del asistente, o None."""
        info = public.json("/System/Info/Public")
        return info if isinstance(info, dict) and "StartupWizardCompleted" in info else None

    info = wait_for("Jellyfin", ready_info)
    creds = accounts(create=not info["StartupWizardCompleted"])
    if not info["StartupWizardCompleted"]:
        public.json("/Startup/Configuration", "POST", {
            "ServerName": "Laboratorio multimedia", "UICulture": "es",
            "MetadataCountryCode": "ES", "PreferredMetadataLanguage": "es",
        })
        public.json("/Startup/User")
        public.json("/Startup/User", "POST", {"Name": "admin", "Password": creds["admin"]})
        public.json("/Startup/RemoteAccess", "POST", {"EnableRemoteAccess": True})
        public.json("/Startup/Complete", "POST")
    with session("admin", creds["admin"], "laboratorio-admin") as admin:
        existing = {u["Name"]: u for u in admin.json("/Users")}
        for name in GUESTS:
            user = existing.get(name)
            if user is None:
                user = admin.json("/Users/New", "POST", {"Name": name, "Password": creds[name]})
            policy = dict(user["Policy"])
            updates = {"IsHidden": True, "IsAdministrator": False, "EnableContentDeletion": False,
                       "EnableContentDownloading": False, "EnablePublicSharing": False,
                       "EnableRemoteControlOfOtherUsers": False}
            if any(policy.get(k) != v for k, v in updates.items()):
                policy.update(updates)
                admin.json(f"/Users/{user['Id']}/Policy", "POST", policy)
        folders = {f["Name"]: f for f in admin.json("/Library/VirtualFolders")}
        for name, kind, path in (("Películas", "movies", "/media/peliculas"), ("Series", "tvshows", "/media/series")):
            if name in folders:
                if path not in folders[name]["Locations"]:
                    raise RuntimeError(f"La biblioteca {name} existe con una ruta distinta de {path}.")
                continue
            opts = {"EnableInternetProviders": False, "EnableRealtimeMonitor": True}
            admin.json("/Library/VirtualFolders", "POST", {"LibraryOptions": opts},
                       name=name, collectionType=kind, paths=path, refreshLibrary="false")
        admin.json("/Library/Refresh", "POST")
    print(f"Moonfin: {URL}/Moonfin/Web/\nCredenciales de ensayo: {ACCOUNTS}")


def movie(client):
    """Busca con `client` la ficha de «Laboratorio» con sinopsis y carátula.

    Devuelve la ficha o None si no aparece entre los resultados.
    """
    items = client.json("/Items", Recursive="true", IncludeItemTypes="Movie",
                        SearchTerm="Laboratorio", Fields="MediaSources,Overview", Limit=10)["Items"]
    return next((item for item in items if item["Name"] == "Laboratorio"
                 and item.get("Overview") and item.get("ImageTags", {}).get("Primary")), None)


def check(condition, message):
    """Lanza RuntimeError con `message` si `condition` es falsa."""
    if not condition:
        raise RuntimeError(message)


def smoke():
    """Comprueba la página de Moonfin y las API de reproducción de Jellyfin.

    Con las cuentas locales, valida permisos, metadatos, carátula, pistas
    y los primeros bytes del MP4. Envía eventos de reproducción y deja
    guardado un nuevo punto de reanudación de Ana. Comprueba que se lee
    en un segundo cliente y que Luis conserva el suyo. Imprime el éxito
    o lanza RuntimeError si falla una comprobación. La reproducción en
    Firefox se prueba con `make navegador`.
    """
    creds = accounts()
    public = Client()
    with public.request("/Moonfin/Web/") as response:
        html = response.read().decode()
        check("Moonfin" in html and "/Moonfin/Web/" in html, "Falta la interfaz web de Moonfin.")
    with session("ana", creds["ana"], "laboratorio-prueba-ana-1") as ana, \
         session("luis", creds["luis"], "laboratorio-prueba-luis") as luis:
        for guest in (ana, luis):
            check(not guest.json("/Users/Me")["Policy"]["IsAdministrator"], "La cuenta invitada es administradora.")
        film = wait_for("la película de ensayo", lambda: movie(ana))
        item = film["Id"]
        check("Vídeo sintético" in film["Overview"], "Falta la sinopsis de la muestra.")
        with ana.request(f"/Items/{item}/Images/Primary", query={"maxWidth": "80", "format": "Jpg"}) as image:
            check(image.read(2) == b"\xff\xd8", "La carátula de prueba no es un JPEG.")
        source = film["MediaSources"][0]
        streams = source["MediaStreams"]
        check(any(s["Type"] == "Audio" for s in streams), "Falta la pista de audio.")
        check(any(s["Type"] == "Subtitle" for s in streams), "Falta la pista de subtítulos.")
        with ana.request(f"/Videos/{item}/stream", query={"Static": "true"},
                         headers={"Range": "bytes=0-63"}) as response:
            check(response.status == 206 and b"ftyp" in response.read(64), "El streaming no devolvió bytes MP4.")
        state_url = f"/UserItems/{item}/UserData"
        old = ana.json(state_url)["PlaybackPositionTicks"]
        other = luis.json(state_url)["PlaybackPositionTicks"]
        # La lectura del segundo cliente debe demostrar un cambio de progreso.
        position = 1_200_000_000 if old != 1_200_000_000 else 1_300_000_000
        event = {"ItemId": item, "MediaSourceId": source["Id"], "CanSeek": True,
                 "PlayMethod": "DirectPlay", "PlaySessionId": uuid.uuid4().hex}
        ana.json("/Sessions/Playing", "POST", {**event, "PositionTicks": 0})
        event["PositionTicks"] = position
        ana.json("/Sessions/Playing/Progress", "POST", event)
        ana.json("/Sessions/Playing/Stopped", "POST", event)
        with session("ana", creds["ana"], "laboratorio-prueba-ana-2") as second:
            wait_for("el progreso de Ana en un segundo cliente",
                     lambda: second.json(state_url)["PlaybackPositionTicks"] == position, 12)
        check(luis.json(state_url)["PlaybackPositionTicks"] == other, "Cambió el progreso de Luis.")
    print("OK: Moonfin web, invitados sin privilegios, película, carátula, sinopsis, audio, subtítulos, bytes MP4 y reanudación individual.")


def main():
    """Ejecuta la acción indicada por la CLI bajo un bloqueo local."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("iniciar", "probar"))
    args = parser.parse_args()
    LOCAL.mkdir(mode=0o700, exist_ok=True)
    # Evita carreras al preparar las cuentas o modificar el progreso de ensayo.
    with (LOCAL / "reproductor.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        (start if args.action == "iniciar" else smoke)()


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"Error en el laboratorio: {error}")
