# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.66.0"]
# ///
"""Prueba las adquisiciones de H5 en el navegador de un invitado.

Usa las credenciales de H5 y comprueba fotogramas y progreso de Sintel y
Pioneer One en dos tamaños de ventana. Con --remoto, usa HTTPS y el
cliente Tailscale temporal del ordenador a través de su SOCKS5 local.
"""

import argparse
import json
from pathlib import Path
import re
import sys

from playwright.sync_api import Error as BrowserError, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from h5.remoto import estado
from moonfin_browser import guest_session


ORIGEN = "http://127.0.0.1:19196"
VENTANAS = {"ordenador": {"width": 1365, "height": 900}, "estrecha": {"width": 430, "height": 900}}


def abrir(page, biblioteca, titulo):
    """Abre desde su biblioteca la ficha concreta de un título de H5."""
    skip = page.get_by_role("button", name="Omitir la configuración", exact=True)
    link = page.get_by_role("button", name=re.compile(rf"^(?:{biblioteca.upper()} )?{biblioteca}$"))
    # Las series pueden anteponer el número de episodios sin ver al título.
    nombre = re.compile(rf"^(?:\d+\s+)?{re.escape(titulo)}(?:\s|$)", re.I)
    ficha = page.get_by_role("button", name=nombre).or_(page.get_by_role("group", name=nombre))
    skip.or_(link).or_(ficha).first.wait_for()
    if skip.is_visible():
        skip.click()
    link.or_(ficha).first.wait_for()
    if not ficha.first.is_visible() and link.first.is_visible():
        link.first.evaluate("control => control.click()")
    ficha.first.click()


def reproducir(page, *, subtitulos=False, reanudar=False):
    """Reproduce y devuelve la posición de los primeros fotogramas observados."""
    if subtitulos:
        page.get_by_role("button", name=re.compile(r"^Subtítulos")).evaluate("control => control.click()")
        page.get_by_role("button", name=re.compile(r"(Spanish|Español)", re.I)).first.evaluate(
            "control => control.click()"
        )
    nombre = r"^Reanudar desde" if reanudar else r"^(Reproducir$|Reanudar desde|Reproducir siguiente)"
    boton = page.get_by_role("button", name=re.compile(nombre))
    boton.first.evaluate("control => control.click()")
    video = page.locator("video").first.element_handle()
    page.wait_for_function(
        "video => !video.paused && video.readyState >= 2 && video.getVideoPlaybackQuality().totalVideoFrames > 0",
        arg=video,
    )
    posicion = video.evaluate("video => video.currentTime")
    page.wait_for_function("([video, start]) => video.currentTime > start + 0.6", arg=[video, posicion])
    return posicion


def main():
    """Abre un contexto nuevo por prueba para evitar compartir el estado del navegador."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remoto", action="store_true", help="usa el cliente temporal de Tailscale del ordenador")
    parser.add_argument("--reanudar-sintel", type=float, metavar="SEGUNDOS",
                        help="comprueba en el ordenador la posición guardada desde el móvil")
    args = parser.parse_args()
    reanudar = args.reanudar_sintel
    if reanudar is not None and (not args.remoto or not 0 < reanudar < float("inf")):
        parser.error("--reanudar-sintel requiere --remoto y una posición positiva.")
    origen = ORIGEN
    opciones = {}
    if args.remoto:
        nodo = estado()
        nombre = nodo["Self"]["DNSName"].rstrip(".")
        if nodo["BackendState"] != "Running" or nombre not in (nodo.get("CertDomains") or []):
            raise RuntimeError("H5 remoto necesita un nodo asociado y con certificados HTTPS habilitados.")
        origen = f"https://{nombre}"
        opciones = {
            "proxy": {"server": "socks5://127.0.0.1:19081"},
            "firefox_user_prefs": {"network.proxy.socks_remote_dns": True},
        }
    ruta = ROOT / ".local/h3/h5-pioneer/cuentas.json"
    if ruta.stat().st_mode & 0o077:
        raise RuntimeError("Las credenciales de H5 deben tener permisos privados.")
    clave = json.loads(ruta.read_text())["ana"]
    ventanas = VENTANAS if reanudar is None else {"ordenador": VENTANAS["ordenador"]}
    titulos = [("Películas", "Sintel")]
    if reanudar is None:
        titulos.append(("Series", "Pioneer One"))
    with sync_playwright() as pw, pw.firefox.launch(**opciones) as browser:
        for dispositivo, viewport in ventanas.items():
            for biblioteca, titulo in titulos:
                context = browser.new_context(locale="es-ES", viewport=viewport)
                try:
                    page = context.new_page()
                    page.set_default_timeout(30_000)
                    print(f"{dispositivo}: abriendo {titulo}.", flush=True)
                    with guest_session(page, origen, "ana", clave):
                        print(f"{dispositivo}: sesión de invitada iniciada.", flush=True)
                        abrir(page, biblioteca, titulo)
                        print(f"{dispositivo}: ficha de {titulo} abierta.", flush=True)
                        posicion = reproducir(page, subtitulos=titulo == "Sintel", reanudar=reanudar is not None)
                        if reanudar is not None:
                            if not reanudar - 2 <= posicion <= reanudar + 8:
                                raise RuntimeError(f"Sintel reanudó a {posicion:.2f} s, se esperaban {reanudar:.2f} s.")
                            print(f"Sintel reanudó a {posicion:.2f} s. Posición guardada: {reanudar:.2f} s.", flush=True)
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
