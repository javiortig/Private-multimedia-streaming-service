# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.66.0"]
# ///
"""Prueba las adquisiciones de H5 en el navegador de un invitado.

Usa el Moonfin local de H5 y las credenciales ya preparadas. Comprueba
fotogramas y progreso de Sintel y Pioneer One en dos tamaños de ventana.
"""

import json
from pathlib import Path
import re
import sys

from playwright.sync_api import Error as BrowserError, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from moonfin_browser import guest_session


ORIGEN = "http://127.0.0.1:19196"
VENTANAS = {"ordenador": {"width": 1365, "height": 900}, "estrecha": {"width": 430, "height": 900}}


def abrir(page, biblioteca, titulo):
    """Abre desde su biblioteca la ficha concreta de un título de H5."""
    skip = page.get_by_role("button", name="Omitir la configuración", exact=True)
    link = page.get_by_role("button", name=re.compile(rf"^(?:{biblioteca.upper()} )?{biblioteca}$"))
    # Las series pueden anteponer el número de episodios sin ver al título.
    nombre = re.compile(rf"^(?:\d+\s+)?{re.escape(titulo)}(?:\s|$)", re.I)
    ficha = page.get_by_role("button", name=nombre)
    skip.or_(link).or_(ficha).first.wait_for()
    if skip.is_visible():
        skip.click()
    link.or_(ficha).first.wait_for()
    if not ficha.first.is_visible() and link.first.is_visible():
        link.first.evaluate("control => control.click()")
    ficha.first.evaluate("control => control.click()")


def reproducir(page, *, subtitulos=False):
    """Inicia el título seleccionado y comprueba que avanza con fotogramas reales."""
    if subtitulos:
        page.get_by_role("button", name=re.compile(r"^Subtítulos")).evaluate("control => control.click()")
        page.get_by_role("button", name=re.compile(r"(Spanish|Español)", re.I)).first.evaluate(
            "control => control.click()"
        )
    boton = page.get_by_role("button", name=re.compile(r"^(Reproducir$|Reanudar desde|Reproducir siguiente)"))
    boton.first.evaluate("control => control.click()")
    video = page.locator("video").first.element_handle()
    page.wait_for_function(
        "video => !video.paused && video.readyState >= 2 && video.getVideoPlaybackQuality().totalVideoFrames > 0",
        arg=video,
    )
    posicion = video.evaluate("video => video.currentTime")
    page.wait_for_function("([video, start]) => video.currentTime > start + 0.6", arg=[video, posicion])


def main():
    """Abre un contexto nuevo por prueba para evitar compartir el estado del navegador."""
    ruta = ROOT / ".local/h3/h5-pioneer/cuentas.json"
    if ruta.stat().st_mode & 0o077:
        raise RuntimeError("Las credenciales de H5 deben tener permisos privados.")
    clave = json.loads(ruta.read_text())["ana"]
    with sync_playwright() as pw, pw.firefox.launch() as browser:
        for dispositivo, viewport in VENTANAS.items():
            for biblioteca, titulo in (("Películas", "Sintel"), ("Series", "Pioneer One")):
                context = browser.new_context(locale="es-ES", viewport=viewport)
                try:
                    page = context.new_page()
                    page.set_default_timeout(30_000)
                    print(f"{dispositivo}: abriendo {titulo}.", flush=True)
                    with guest_session(page, ORIGEN, "ana", clave):
                        print(f"{dispositivo}: sesión de invitada iniciada.", flush=True)
                        abrir(page, biblioteca, titulo)
                        print(f"{dispositivo}: ficha de {titulo} abierta.", flush=True)
                        reproducir(page, subtitulos=titulo == "Sintel")
                    print(f"{dispositivo}: {titulo} reprodujo fotogramas y avanzó.", flush=True)
                finally:
                    context.close()


if __name__ == "__main__":
    try:
        main()
    except BrowserError:
        sys.exit("Firefox no completó la última comprobación indicada.")
    except (OSError, RuntimeError) as error:
        sys.exit(f"H5 navegador: {error}")
