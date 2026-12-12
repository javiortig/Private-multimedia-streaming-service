# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.66.0"]
# ///
"""Comprueba la reproducción de Ana en Moonfin con Firefox sin interfaz gráfica.

Instala el navegador con:
    uv tool run --from playwright==1.66.0 playwright install firefox

Ejecuta desde el repositorio con:
    uv run tests/aceptacion_moonfin.py
"""

import fcntl
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from playwright.sync_api import Error as BrowserError, sync_playwright


LOCAL = Path(__file__).resolve().parents[1] / ".local"


def authenticate(page, origin, password):
    page.goto(f"{origin}/Moonfin/Web/")
    # Flutter construye el árbol accesible al activar este control.
    page.locator("flt-semantics-placeholder").evaluate("control => control.click()")
    page.get_by_role("button", name=re.compile(r"^Laboratorio multimedia .*•")).click()
    page.get_by_role("button", name="Contraseña", exact=True).click()
    for label, value in (("Nombre de usuario", "ana"), ("Contraseña", password)):
        # Flutter puede sustituir el input al enfocarlo. Solo se envía el formulario completo.
        for _ in range(3):
            page.get_by_role("textbox", name=label, exact=True).click()
            field = page.locator(f'input[aria-label="{label}"]:focus')
            field.fill(value)
            if field.input_value() == value:
                break
        else:
            raise RuntimeError(f"El formulario no registró el campo {label}.")
        field.press("Tab")
    with page.expect_response(lambda response: urlsplit(response.url).path == "/Users/AuthenticateByName") as login:
        page.get_by_role("button", name="Iniciar sesión", exact=True).click()
    if not login.value.ok:
        raise RuntimeError(f"Moonfin rechazó el acceso de Ana con HTTP {login.value.status}.")
    session = login.value.json()
    user = session["User"]
    if user["Name"] != "ana" or user["Policy"]["IsAdministrator"]:
        raise RuntimeError("El formulario no abrió la sesión de invitada de Ana.")
    return session["AccessToken"]


def open_movie(page):
    skip = page.get_by_role("button", name="Omitir la configuración", exact=True)
    movies = page.get_by_role("button", name="Películas", exact=True)
    skip.or_(movies).first.wait_for()
    if skip.is_visible():
        skip.click()
    movies.click()
    page.get_by_role("group", name=re.compile(r"^Laboratorio 2026")).click()
    # La capa de semántica de Flutter superpone controles en la ficha.
    subtitles = page.get_by_role("button", name=re.compile(r"^Subtítulos"))
    subtitles.evaluate("control => control.click()")
    spanish = page.get_by_role("button", name=re.compile(r"(Spanish|Español).*SUBRIP"))
    spanish.evaluate("control => control.click()")


def play_movie(page):
    play = page.get_by_role("button", name=re.compile(r"^Reanudar desde|^Reproducir$"))
    with page.expect_response(lambda response: urlsplit(response.url).path.endswith("/PlaybackInfo")) as playback:
        play.evaluate("control => control.click()")
    if not playback.value.ok or not any(
        stream["Type"] == "Audio"
        for source in playback.value.json()["MediaSources"]
        for stream in source["MediaStreams"]
    ):
        raise RuntimeError("Jellyfin no ofreció una pista de audio para Laboratorio.")

    video = page.locator("video").first
    media = video.element_handle()
    page.wait_for_function(
        "video => !video.paused && video.readyState >= 2 && video.getVideoPlaybackQuality().totalVideoFrames > 0",
        arg=media,
    )
    start = video.evaluate("video => video.currentTime")
    page.wait_for_function("([video, start]) => video.currentTime > start + 0.6", arg=[media, start])
    current = video.evaluate("video => video.currentTime")
    print(f"Laboratorio reproduce fotogramas y avanza de {start:.2f} a {current:.2f} s.", flush=True)

    # El segundo subtítulo del vídeo generado está programado de 120 a 130 segundos.
    if not 120 <= current < 128:
        video.evaluate("video => { video.currentTime = 121; }")
    page.wait_for_function(
        """video => Array.from(video.textTracks).some(track =>
            track.mode === 'showing' && Array.from(track.activeCues || [])
                .some(cue => cue.text === 'Prueba de reanudación.'))""",
        arg=media,
    )
    screenshot = LOCAL / "aceptacion-moonfin.png"
    page.screenshot(path=screenshot)
    print(f"Subtítulo activo en Firefox. Captura guardada en {screenshot}")


def main():
    credentials = LOCAL / "cuentas.json"
    if credentials.stat().st_mode & 0o077:
        raise RuntimeError("Se requieren permisos 0600 para .local/cuentas.json.")
    password = json.loads(credentials.read_text())["ana"]
    origin = f"http://127.0.0.1:{int(os.getenv('JELLYFIN_PORT', '18096'))}"
    with (LOCAL / "reproductor.lock").open("a") as lock, sync_playwright() as playwright:
        fcntl.flock(lock, fcntl.LOCK_EX)
        browser = playwright.firefox.launch()
        page = browser.new_page(locale="es-ES", viewport={"width": 1365, "height": 900})
        page.set_default_timeout(30_000)
        token = authenticate(page, origin, password)
        try:
            print("Ana autenticada como invitada en Moonfin.", flush=True)
            open_movie(page)
            print("Ficha de Laboratorio abierta y subtítulo en español seleccionado.", flush=True)
            play_movie(page)
        finally:
            logout = page.request.post(f"{origin}/Sessions/Logout", headers={
                "Authorization": f'MediaBrowser Token="{token}"',
            })
            if not logout.ok:
                raise RuntimeError(f"Jellyfin rechazó el cierre de sesión con HTTP {logout.status}.")
            print("Sesión de Ana cerrada.")


if __name__ == "__main__":
    try:
        main()
    except BrowserError:
        # Los diagnósticos del navegador pueden incluir el formulario o URLs autenticadas.
        sys.exit("Firefox no completó la comprobación. Revisa la instalación y la última etapa mostrada.")
    except (OSError, RuntimeError) as error:
        sys.exit(str(error))
