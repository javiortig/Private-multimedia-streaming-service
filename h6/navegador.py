"""Verifica en Firefox Moonfin y el portal de H6 con cuentas independientes.

Los llamadores suministran las cuentas locales. Se valida el ID de la ficha
antes de enviar una petición y se mide reproducción de fotogramas reales.
"""

import re
import sys

from .servicio import ROOT

sys.path.insert(0, str(ROOT / "tests"))

from moonfin_browser import guest_session
from solicitud_moonfin import watch_proxy
from h5.navegador import abrir, reproducir

from reproductor import URL, check
from solicitudes import auto_approved
from .web import PORT


PORTAL = f"http://127.0.0.1:{PORT}/"


def solicitar(browser, password, invitado_id, titulo, anio, tipo, tmdb):
    """Envía una película o la única temporada de Pioneer One desde Moonfin Web."""
    page = browser.new_page(locale="es-ES", viewport={"width": 1365, "height": 900})
    try:
        with guest_session(page, URL, "ana", password):
            skip = page.get_by_role("button", name="Omitir la configuración", exact=True)
            listo = page.get_by_role("button", name=re.compile(r"^(?:PELÍCULAS )?Películas$"))
            skip.or_(listo).first.wait_for()
            if skip.is_visible():
                skip.click()
            listo.wait_for()
            page.mouse.click(478, 40)
            search = page.get_by_role("textbox", name="Buscar...", exact=True)
            with watch_proxy(page, "GET", "/search") as resultados:
                search.fill(titulo)
                search.press("Enter")
            check(any(r["id"] == tmdb and r["mediaType"] == tipo for r in resultados.value.json()["results"]),
                  f"Moonfin no encontró la ficha esperada de {titulo}.")
            resultado = page.get_by_role("group", name="Seerr", exact=True).get_by_role(
                "button", name=f"{titulo} {anio}", exact=True)
            ruta = "movie" if tipo == "movie" else "tv"
            with watch_proxy(page, "GET", f"/{ruta}/{tmdb}") as detail:
                resultado.evaluate("control => control.click()")
            check(detail.value.ok and detail.value.json()["id"] == tmdb, "Moonfin abrió otra ficha.")
            panel = page.get_by_role("group", name=re.compile(rf"^{re.escape(titulo)} {anio} .*No solicitado"))
            panel.get_by_role("button", name="Solicitar", exact=True).evaluate("control => control.click()")
            boton = page.get_by_role("button", name="Enviar solicitud", exact=True)
            with watch_proxy(page, "POST", "/request") as post:
                boton.evaluate("control => control.click()")
            enviada = post.value.request.post_data_json
            if tipo == "tv":
                check(enviada["seasons"] in ([1], "all") and
                      [f["season_number"] if "season_number" in f else f["seasonNumber"]
                       for f in detail.value.json()["seasons"] if (f.get("seasonNumber") or f.get("season_number"))]
                      == [1], "La serie de ensayo debe autorizar solo T1.")
            check(post.value.status == 201 and enviada["mediaId"] == tmdb and enviada["mediaType"] == tipo
                  and auto_approved(post.value.json(), invitado_id), "Falló la autoaprobación en Moonfin Web.")
            return post.value.json()["id"]
    finally:
        page.context.close()


def portal(browser, usuario, password, *, estrecho=False):
    """Inicia sesión en el portal como invitado y devuelve su página."""
    viewport = {"width": 412, "height": 860} if estrecho else {"width": 1365, "height": 900}
    page = browser.new_page(locale="es-ES", viewport=viewport)
    page.goto(PORTAL)
    page.get_by_label("Usuario", exact=True).fill(usuario)
    page.get_by_label("Contraseña", exact=True).fill(password)
    page.get_by_role("button", name="Entrar").click()
    page.get_by_role("heading", name="Mis peticiones").wait_for()
    return page


def registrar(page, titulo, tipo, anio=None, temporada=None):
    """Rellena el formulario de petición autenticado y envía la entrada."""
    page.get_by_label("Título", exact=True).fill(titulo)
    page.get_by_label("Tipo", exact=True).select_option(tipo)
    if anio is not None:
        page.get_by_label("Año, si se conoce").fill(str(anio))
    if temporada is not None:
        page.get_by_label("Temporada, si es una serie").fill(str(temporada))
    page.get_by_role("button", name="Registrar petición").click()
    page.get_by_text(titulo, exact=False).first.wait_for()


def estado(page, titulo, texto):
    """Recarga las peticiones del invitado y verifica el estado de un título."""
    page.reload()
    fila = page.get_by_role("article").filter(has_text=titulo)
    fila.get_by_text(texto, exact=True).wait_for(timeout=10_000)


def reproducir_en_firefox(browser, clave, titulo, biblioteca):
    """Reproduce la obra como invitado y devuelve el tiempo del primer fotograma."""
    page = browser.new_page(locale="es-ES", viewport={"width": 1365, "height": 900})
    try:
        with guest_session(page, URL, "ana", clave):
            abrir(page, biblioteca, titulo)
            return reproducir(page, subtitulos=titulo == "Sintel")
    finally:
        page.context.close()
