# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.66.0"]
# ///
"""Comprueba la autoaprobación de una sola temporada desde Moonfin Web.

Ejecutar con uv run tests/peticion_h3_moonfin.py en el laboratorio H3 ya
inicializado. Usa MULTIMEDIA_LOCAL (por defecto .local/h3/aceptacion),
JELLYFIN_PORT (18596) y SEERR_PORT (18555). Requiere Firefox instalado con
uv tool run --from playwright==1.66.0 playwright install firefox.

Ana pide la T1 de The Office (EE. UU., 2005) en Firefox. La prueba informa
del resultado y conserva la solicitud en Seerr para el coordinador. En
una repetición comprueba la misma ficha, identidad y única solicitud
aprobada. Requiere Seerr sin Radarr ni Sonarr.
"""

import fcntl
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError

from playwright.sync_api import Error as BrowserError, sync_playwright

from moonfin_browser import guest_session

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MULTIMEDIA_LOCAL", str(ROOT / ".local/h3/aceptacion"))
os.environ.setdefault("JELLYFIN_PORT", "18596")
os.environ.setdefault("SEERR_PORT", "18555")
sys.path.insert(0, str(ROOT / "scripts"))

from reproductor import LOCAL, URL, accounts, check, session
from solicitud_moonfin import request_snapshot, watch_proxy
from solicitudes import (
    APPROVED, GUEST_PERMISSIONS, PROXY, admin_seerr, auto_approved,
    no_download_services, same_identity,
)

TMDB_ID = 2316
TVDB_ID = 73244
TITLE = "The Office"
FIRST_AIR_DATE = "2005-03-24"
DISPLAY_TITLE = f"{TITLE} {FIRST_AIR_DATE[:4]}"


def target_series(series):
    """Indica si la ficha del catálogo corresponde a la serie estadounidense de ensayo."""
    return (series["id"] == TMDB_ID and series["name"] == TITLE
            and series["firstAirDate"] == FIRST_AIR_DATE)


def series_requests(seerr):
    """Devuelve los IDs de todas las solicitudes de la serie en Seerr."""
    return {item["id"] for item in request_snapshot(seerr).values()
            if item["type"] == "tv" and item["media"]["tmdbId"] == TMDB_ID}


def verify_request(record, request_id, ana_id):
    """Exige la solicitud estándar de T1 con aprobación y autoría de Ana.

    Comprueba en el registro el ID de petición, los IDs de serie de
    TMDB y TVDB, la única temporada y ambos estados de aprobación.
    Lanza RuntimeError ante una diferencia.
    """
    check(type(request_id) is int and request_id > 0 and record["id"] == request_id
          and record["type"] == "tv" and record["media"]["tmdbId"] == TMDB_ID
          and record["media"]["tvdbId"] == TVDB_ID and record["is4k"] is False
          and auto_approved(record, ana_id)
          and [(row["seasonNumber"], row["status"]) for row in record["seasons"]] == [(1, APPROVED)],
          "Seerr debe devolver exactamente la T1 estándar autoaprobada por Ana.")


def open_series(page, jellyfin_user, ana_id):
    """Abre la ficha en la sesión de Ana y valida catálogo e identidad en el proxy.

    Omite la configuración inicial si aparece. Usa el buscador y coteja
    los datos de la ficha con los IDs de ensayo. Verifica que Moonbase
    emplea la identidad Jellyfin de la invitada y sus permisos en Seerr.
    """
    skip = page.get_by_role("button", name="Omitir la configuración", exact=True)
    series = page.get_by_role("button", name=re.compile(r"^(?:SERIES )?Series$"))
    skip.or_(series).first.wait_for()
    if skip.is_visible():
        skip.click()
    series.wait_for()

    # La lupa carece de nombre accesible en la barra superior del viewport fijo.
    page.mouse.click(478, 40)
    search = page.get_by_role("textbox", name="Buscar...", exact=True)
    with watch_proxy(page, "GET", "/search") as results:
        search.fill(TITLE)
        search.press("Enter")
    check(results.value.ok and any(item["mediaType"] == "tv" and target_series(item)
                                   for item in results.value.json()["results"]),
          "La búsqueda de Moonfin no devolvió The Office de 2005.")
    result = page.get_by_role("group", name="Seerr", exact=True).get_by_role(
        "button", name=DISPLAY_TITLE, exact=True)
    with watch_proxy(page, "GET", "/auth/me") as identity, \
         watch_proxy(page, "GET", f"/tv/{TMDB_ID}") as detail:
        # Flutter superpone capas de semántica en los resultados y en el diálogo.
        result.evaluate("control => control.click()")
    check(detail.value.ok and identity.value.ok, "Moonbase no devolvió la ficha y la identidad de Ana.")
    show = detail.value.json()
    counts = {row["seasonNumber"]: row["episodeCount"] for row in show["seasons"]}
    check(target_series(show) and show["externalIds"]["tvdbId"] == TVDB_ID
          and counts.get(1) == 6 and counts.get(2) == 22,
          "La ficha de Moonfin no coincide con la serie y las temporadas de ensayo.")
    user = identity.value.json()
    check(user["id"] == ana_id and same_identity(user, jellyfin_user)
          and user["permissions"] == GUEST_PERMISSIONS,
          "Moonbase no usa la cuenta de Seerr de Ana con permisos de invitada.")
    print(f"Moonfin abrió {DISPLAY_TITLE} (TMDB {TMDB_ID}, TVDB {TVDB_ID}) como Ana.", flush=True)


def first_season_payload(request):
    """Indica si la petición HTTP contiene solo la primera temporada estándar de la serie."""
    try:
        body = request.post_data_json
    except (BrowserError, ValueError):
        return False
    return (isinstance(body, dict) and body.get("mediaType") == "tv" and body.get("mediaId") == TMDB_ID
            and body.get("seasons") == [1] and type(body["seasons"][0]) is int
            and body.get("is4k") is False)


def guard_request(route):
    """Deja pasar la solicitud de T1 sin cambios y aborta un POST de alcance distinto."""
    if route.request.method != "POST" or first_season_payload(route.request):
        route.continue_()
    else:
        route.abort()


def submit_first_season(page, ana_id):
    """Selecciona T1 en Moonfin, valida la respuesta del POST y devuelve su ID.

    La selección manual parte de «Todas las temporadas». El POST debe
    contener solo T1. Seerr debe responder con HTTP 201 atribuyendo la
    solicitud y su autoaprobación a Ana.
    """
    panel = page.get_by_role("group", name=re.compile(rf"^{re.escape(DISPLAY_TITLE)} .*No solicitado"))
    panel.get_by_role("button", name="Solicitar", exact=True).evaluate("control => control.click()")
    page.get_by_role("button", name="Todas las temporadas", exact=True).evaluate("control => control.click()")
    page.get_by_role("button", name="T2", exact=True).wait_for()
    page.get_by_role("button", name="T1", exact=True).evaluate("control => control.click()")
    submit = page.get_by_role("button", name="Enviar solicitud", exact=True)
    # Protege el laboratorio si cambia el selector y pasa a pedir otra temporada.
    page.route(re.compile(rf"^{re.escape(URL + PROXY + '/request')}(?:\?.*)?$"), guard_request)
    print("Seleccionada solo T1 en el diálogo de Moonfin.", flush=True)
    with watch_proxy(page, "POST", "/request") as submitted:
        submit.evaluate("control => control.click()")
    response = submitted.value
    check(response.status == 201, f"Moonbase devolvió HTTP {response.status} al enviar la solicitud.")
    check(first_season_payload(response.request), "El POST de Moonfin no contiene solo la T1 estándar.")
    created = response.json()
    request_id = created["id"]
    verify_request(created, request_id, ana_id)
    print(f"El POST de Moonfin recibió HTTP 201 con la solicitud #{request_id} autoaprobada por Ana.",
          flush=True)
    return request_id


def main():
    """Verifica la solicitud desde Firefox y conserva el registro de Seerr.

    Serializa el ensayo con el bloqueo local de solicitudes. En cada
    ejecución autentica a Ana en Moonfin y confronta catálogo, identidad
    y estado. Un registro previo válido se verifica por su ID. La primera
    ejecución lo crea por la interfaz y lo vuelve a leer de Seerr.
    """
    credentials = accounts()
    with (LOCAL / "solicitudes.lock").open("a") as lock, sync_playwright() as playwright:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with session("admin", credentials["admin"], "h3-peticion-admin") as admin:
            seerr, public = admin_seerr(admin, credentials["admin"])
            check(public["initialized"], "Inicializa antes Jellyfin y Seerr en el laboratorio H3.")
            no_download_services(seerr)
            ana = next((user for user in admin.json("/Users") if user["Name"] == "ana"), None)
            check(ana is not None, "Falta la cuenta de Ana en Jellyfin.")
            registered = seerr.json(f"/user/jellyfin/{ana['Id']}")
            ana_id = registered["id"]
            check(same_identity(registered, ana) and ana_id != 1
                  and registered["permissions"] == GUEST_PERMISSIONS,
                  "La cuenta de Seerr de Ana debe estar vinculada a Jellyfin y tener permisos de invitada.")

        existing = series_requests(seerr)
        check(len(existing) <= 1, "Seerr ya contiene varias solicitudes de la serie.")
        request_id = next(iter(existing), None)
        if request_id is not None:
            verify_request(seerr.json(f"/request/{request_id}"), request_id, ana_id)
        episodes = seerr.json(f"/tv/{TMDB_ID}/season/1")["episodes"]
        check(sorted((item["seasonNumber"], item["episodeNumber"]) for item in episodes)
              == [(1, number) for number in range(1, 7)],
              "El catálogo de Seerr debe contener los seis episodios de T1.")

        browser = playwright.firefox.launch()
        page = browser.new_page(
            locale="es-ES", viewport={"width": 1365, "height": 900}, service_workers="block",
        )
        page.set_default_timeout(30_000)
        with guest_session(page, URL, "ana", credentials["ana"]) as login:
            print("Ana autenticada como invitada en Firefox.", flush=True)
            open_series(page, login["User"], ana_id)
            if request_id is None:
                no_download_services(seerr)
                request_id = submit_first_season(page, ana_id)

        verify_request(seerr.json(f"/request/{request_id}"), request_id, ana_id)
        check(series_requests(seerr) == {request_id}, "Seerr debe conservar una sola solicitud de la serie.")
        no_download_services(seerr)
        action = "reutilizada" if existing else "creada"
        print(f"Seerr conserva la solicitud #{request_id} ({action}) y su autoaprobación a nombre de Ana "
              f"(usuario #{ana_id}). T1E1–T1E6 autorizados, T2 excluida. "
              "Seerr sin gestores, cero órdenes de adquisición.")


if __name__ == "__main__":
    try:
        main()
    except BrowserError:
        # Los diagnósticos de Playwright pueden incluir credenciales o URLs autenticadas.
        sys.exit("Firefox no completó la comprobación. Revisa la última etapa mostrada.")
    except HTTPError as error:
        sys.exit(f"Falló una comprobación de la API con HTTP {error.code}.")
    except RuntimeError as error:
        sys.exit(str(error))
    except (OSError, KeyError, TypeError, ValueError) as error:
        sys.exit(f"No se pudo completar la comprobación ({type(error).__name__}).")
