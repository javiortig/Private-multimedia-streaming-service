# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.66.0"]
# ///
"""Comprueba la solicitud de Luis desde Firefox y su persistencia en Seerr.

Usa las cuentas locales, la película de ensayo de 1917 y la petición previa
de Ana. Comprueba que la respuesta del POST y el registro en Seerr acreditan
la autoaprobación por Luis. Muestra el resultado por consola y retira la
petición temporal si el registro coincide con la solicitud enviada.

Prepara el laboratorio con ``make iniciar`` y ``make probar``. Instala Firefox con
``uv tool run --from playwright==1.66.0 playwright install firefox``.
Ejecuta la prueba con ``uv run tests/solicitud_moonfin.py``.
"""

import fcntl
from pathlib import Path
import re
import sys
from urllib.error import HTTPError

from playwright.sync_api import Error as BrowserError, sync_playwright
from moonfin_browser import guest_session

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from reproductor import LOCAL, URL, accounts, check, session
from solicitudes import (
    GUEST_PERMISSIONS, PENDING, PROXY, TEST_MOVIE, TEST_TITLE,
    admin_seerr, auto_approved, no_download_services, same_identity,
)


LUIS_MOVIE = 174695
LUIS_RELEASE = "1917-01-01"


def request_snapshot(seerr):
    """Devuelve un diccionario de todas las solicitudes de Seerr por ID.

    Pagina con el cliente ``seerr`` autenticado y comprueba que el número
    de identificadores recogidos coincide con el total anunciado por la API.
    """
    take = 50
    skip = 0
    requests = {}
    while True:
        page = seerr.json(f"/request?filter=all&take={take}&skip={skip}")
        requests.update((item["id"], item) for item in page["results"])
        info = page["pageInfo"]
        if info["page"] >= info["pages"]:
            check(len(requests) == info["results"], "Cambió el listado de Seerr durante la consulta.")
            return requests
        skip += take


def standard_movie_request(request, movie_id, user_id):
    """Indica si ``request`` es la petición sin 4K de ``user_id`` para ``movie_id``."""
    return (request_for_movie(request, movie_id) and request["requestedBy"]["id"] == user_id
            and not request["is4k"])


def ana_request(request, user_id):
    """Acepta la petición estándar de Ana si es histórica pendiente o autoaprobada."""
    return (standard_movie_request(request, TEST_MOVIE, user_id)
            and (request["status"] == PENDING or auto_approved(request, user_id)))


def request_for_movie(request, movie_id):
    """Indica si ``request`` pide la película con ID de TMDB ``movie_id``."""
    return request["type"] == "movie" and request["media"]["tmdbId"] == movie_id


def target_movie(movie):
    """Indica si el ID, el título y el estreno de ``movie`` son los de ensayo."""
    return (movie["id"] == LUIS_MOVIE and movie["title"] == TEST_TITLE
            and movie["releaseDate"] == LUIS_RELEASE)


def watch_proxy(page, method, path):
    """Devuelve el contexto de espera de Playwright para una respuesta de Moonbase.

    Observa ``page`` y filtra por el método HTTP ``method`` y la ruta
    ``path`` del proxy, sin contar la cadena de consulta. Al salir del
    contexto se puede leer la respuesta capturada mediante ``value``.
    """
    return page.expect_response(lambda response: response.request.method == method
                                and response.url.split("?", 1)[0] == URL + PROXY + path)


def open_request_dialog(page, luis, luis_id):
    """Abre el diálogo de ensayo y devuelve el localizador del botón de envío.

    Busca el título en ``page``, la página de Moonfin autenticada como Luis
    con el área visible de 1365 × 900. Comprueba el año y el ID de TMDB de la
    ficha y coteja la identidad de Seerr con el usuario de Jellyfin ``luis``
    y el ID ``luis_id``.
    """
    skip = page.get_by_role("button", name="Omitir la configuración", exact=True)
    movies = page.get_by_role("button", name="Películas", exact=True)
    skip.or_(movies).first.wait_for()
    if skip.is_visible():
        skip.click()
    movies.wait_for()

    # La lupa carece de nombre accesible en la barra superior del viewport fijo.
    page.mouse.click(478, 40)
    search = page.get_by_role("textbox", name="Buscar...", exact=True)
    with watch_proxy(page, "GET", "/search") as results:
        search.fill(TEST_TITLE)
        search.press("Enter")
    check(results.value.ok and any(item["mediaType"] == "movie" and target_movie(item)
                                   for item in results.value.json()["results"]),
          "La búsqueda de Moonfin no devolvió la película de 1917.")
    print(f"Moonfin encontró «{TEST_TITLE}» de 1917 (TMDB #{LUIS_MOVIE}).", flush=True)

    match = f"{TEST_TITLE} {LUIS_RELEASE[:4]}"
    result = page.get_by_role("group", name="Seerr", exact=True).get_by_role("button", name=match, exact=True)
    with watch_proxy(page, "GET", "/auth/me") as identity, \
         watch_proxy(page, "GET", f"/movie/{LUIS_MOVIE}") as detail:
        # La capa de semántica de Flutter superpone controles en los resultados y en la ficha.
        result.evaluate("control => control.click()")
    check(detail.value.ok and target_movie(detail.value.json()), "Moonfin abrió otra ficha.")
    check(identity.value.ok, "Moonbase no devolvió una identidad de Seerr para Luis.")
    seerr_user = identity.value.json()
    check(seerr_user["id"] == luis_id and same_identity(seerr_user, luis)
          and seerr_user["permissions"] == GUEST_PERMISSIONS,
          "La interfaz no está vinculada a la cuenta de solicitudes de Luis.")
    movie_panel = page.get_by_role("group", name=re.compile(rf"^{re.escape(match)} .*No solicitado"))
    movie_panel.get_by_role("button", name="Solicitar", exact=True).evaluate("control => control.click()")
    submit = page.get_by_role("button", name="Enviar solicitud", exact=True)
    submit.wait_for()
    return submit


def submit_and_verify(page, submit, seerr, before, ana, luis_id):
    """Envía la solicitud de Luis y verifica su autoaprobación y persistencia.

    Pulsa ``submit`` en ``page``. Exige que el POST devuelva la petición de
    la película autoaprobada por ``luis_id`` y que ``seerr`` la haya guardado.
    Compara con ``before``, el listado inicial por ID, y ``ana``, la petición
    previa que debe conservarse.

    Al salir, retira solo una petición nueva cuyo ID y propiedades se puedan
    confirmar. La prueba falla si detecta peticiones nuevas sin confirmar,
    si cambia el inventario inicial o si hay gestores de descarga configurados.
    """
    request_id = None
    try:
        no_download_services(seerr)
        with watch_proxy(page, "POST", "/request") as submitted:
            submit.evaluate("control => control.click()")
        response = submitted.value
        check(response.status == 201, f"Moonbase devolvió HTTP {response.status} al enviar la solicitud.")
        sent = response.request.post_data_json
        check(sent["mediaType"] == "movie" and sent["mediaId"] == LUIS_MOVIE and sent["is4k"] is False,
              "El botón de Moonfin envió una petición para otro medio.")
        created = response.json()
        request_id = created["id"]
        check(type(request_id) is int and request_id > 0 and request_id not in before,
              "Moonbase no devolvió el identificador de una solicitud nueva.")
        check(standard_movie_request(created, LUIS_MOVIE, luis_id) and auto_approved(created, luis_id),
              "El POST de Moonbase no devolvió la solicitud de 1917 autoaprobada por Luis.")
        print(f"«Enviar solicitud» emitió POST {PROXY}/request con mediaId={LUIS_MOVIE} "
              f"y recibió HTTP {response.status} con la solicitud #{request_id} autoaprobada por Luis.", flush=True)
        persisted = seerr.json(f"/request/{request_id}")
        check(persisted["id"] == request_id and standard_movie_request(persisted, LUIS_MOVIE, luis_id)
              and auto_approved(persisted, luis_id),
              "Seerr no conservó la nueva solicitud autoaprobada por Luis.")
        print(f"Seerr confirmó la solicitud #{request_id} autoaprobada por Luis "
              f"(usuario #{luis_id}).", flush=True)
    finally:
        if type(request_id) is int and request_id > 0 and request_id not in before:
            path = f"/request/{request_id}"
            candidate = seerr.json(path)
            # La ficha de Moonfin ya vinculó este ID de TMDB con el título y el año de ensayo.
            check(candidate["id"] == request_id and standard_movie_request(candidate, LUIS_MOVIE, luis_id),
                  f"La solicitud #{request_id} no cumple las condiciones de limpieza.")
            seerr.json(path, "DELETE")
            try:
                seerr.json(path)
            except HTTPError as error:
                check(error.code == 404, "Seerr no confirmó la retirada de la solicitud.")
            else:
                raise RuntimeError(f"La solicitud de ensayo #{request_id} sigue en Seerr.")
            print(f"Se retiró únicamente la solicitud de ensayo #{request_id}.", flush=True)
        after = request_snapshot(seerr)
        unexplained = [f"#{item['id']}" for item in after.values() if item["id"] not in before
                       and request_for_movie(item, LUIS_MOVIE) and item["requestedBy"]["id"] == luis_id]
        check(not unexplained, "Quedaron peticiones nuevas de Luis para el título de ensayo sin "
              f"correlación con una respuesta de Moonbase ({', '.join(unexplained)}).")
        check(after == before and seerr.json(f"/request/{ana['id']}") == ana,
              "El listado final de Seerr difiere de los registros iniciales.")
        print(f"Seerr conserva todas las solicitudes previas ({len(before)}), incluida la petición "
              f"de Ana #{ana['id']}.", flush=True)
        no_download_services(seerr)


def main():
    """Ejecuta la prueba web con la cuenta de Luis bajo el bloqueo de solicitudes.

    Lee las cuentas del laboratorio y coteja las identidades de Ana y Luis
    en Jellyfin y Seerr. Comprueba las condiciones iniciales de la petición
    de Ana y la película de 1917, y abre Firefox para enviar y verificar la
    solicitud temporal de Luis. Informa del recorrido por consola.
    """
    credentials = accounts()
    with (LOCAL / "solicitudes.lock").open("a") as lock, sync_playwright() as playwright:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with session("admin", credentials["admin"], "solicitud-moonfin-admin") as admin:
            seerr, public = admin_seerr(admin, credentials["admin"])
            check(public["initialized"], "Seerr debe estar inicializado.")
            no_download_services(seerr)
            jellyfin_users = {user["Name"]: user for user in admin.json("/Users")}
            users = {name: seerr.json(f"/user/jellyfin/{jellyfin_users[name]['Id']}")
                     for name in ("ana", "luis")}
            check(all(same_identity(user, jellyfin_users[name]) and user["id"] != 1
                      for name, user in users.items()) and users["ana"]["id"] != users["luis"]["id"],
                  "Ana y Luis deben tener cuentas de Seerr distintas vinculadas a Jellyfin.")

        before = request_snapshot(seerr)
        ana_id = users["ana"]["id"]
        ana_matches = [item["id"] for item in before.values() if ana_request(item, ana_id)]
        check(len(ana_matches) == 1, "Falta la solicitud previa de Ana. Ejecuta make probar.")
        ana = seerr.json(f"/request/{ana_matches[0]}")
        check(ana["id"] == ana_matches[0] and ana_request(ana, ana_id),
              "La petición previa de Ana debe estar pendiente o autoaprobada a su nombre.")
        check(not any(request_for_movie(item, LUIS_MOVIE) for item in before.values()),
              "Ya existe una petición para la película de 1917.")
        print(f"Seerr conserva la petición de Ana #{ana['id']} (TMDB #{TEST_MOVIE}) y la película de "
              f"1917 carece de solicitudes. Radarr y Sonarr están sin configurar.", flush=True)

        browser = playwright.firefox.launch()
        page = browser.new_page(locale="es-ES", viewport={"width": 1365, "height": 900})
        page.set_default_timeout(30_000)
        with guest_session(page, URL, "luis", credentials["luis"]) as login:
            print("Luis autenticado como invitado en Moonfin.", flush=True)
            luis_id = users["luis"]["id"]
            submit = open_request_dialog(page, login["User"], luis_id)
            submit_and_verify(page, submit, seerr, before, ana, luis_id)
        print("Sesión de Luis cerrada.")


if __name__ == "__main__":
    try:
        main()
    except BrowserError:
        # Firefox puede incluir valores de controles y URLs autenticadas en los diagnósticos.
        sys.exit("Firefox no completó la comprobación. Revisa la última etapa mostrada.")
    except HTTPError as error:
        sys.exit(f"Falló una comprobación de la API con HTTP {error.code}.")
    except RuntimeError as error:
        sys.exit(str(error))
    except (OSError, KeyError, TypeError, ValueError) as error:
        sys.exit(f"No se pudo completar la comprobación ({type(error).__name__}).")
