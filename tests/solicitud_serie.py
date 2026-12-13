"""Comprueba la autoaprobación de una temporada en el laboratorio básico.

Usa las cuentas locales y la ficha de catálogo de una serie de ensayo.
Crea una petición de Ana por Moonbase, publica el resultado por consola y
retira solo el registro de ensayo. Requiere Seerr sin gestores de descarga.
"""

import fcntl
from pathlib import Path
import sys
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from reproductor import LOCAL, accounts, check, session
from solicitudes import (
    APPROVED, PENDING, PROXY, admin_seerr, auto_approved, connect_guest,
    no_download_services,
)


TMDB_SERIE = 2316
TEMPORADA = 1


def es_peticion_de_ensayo(request, request_id, ana_id):
    """Indica si el registro corresponde a la petición temporal de una temporada."""
    return (
        request["id"] == request_id
        and request["requestedBy"]["id"] == ana_id
        and request["type"] == "tv"
        and request["media"]["tmdbId"] == TMDB_SERIE
        and not request["is4k"]
        and [row["seasonNumber"] for row in request["seasons"]] == [TEMPORADA]
    )


def probar_temporada(seerr, ana, ana_id):
    """Crea y comprueba la petición de Ana por Moonbase y la limpia por su ID."""
    no_download_services(seerr)
    serie = seerr.json(f"/tv/{TMDB_SERIE}")
    check(serie["id"] == TMDB_SERIE and
          {1, 2} <= {season["seasonNumber"] for season in serie["seasons"]},
          "El catálogo de ensayo debe contener al menos las dos temporadas.")
    check(not (serie.get("mediaInfo") or {}).get("requests"),
          "La serie de ensayo ya tiene peticiones. El ensayo conserva ese historial.")

    created = ana.json(PROXY + "/request", "POST", {
        "mediaType": "tv", "mediaId": TMDB_SERIE, "seasons": [TEMPORADA], "is4k": False,
    })
    request_id = created["id"]
    path = f"/request/{request_id}"
    try:
        check(created["status"] == APPROVED, "Seerr no creó en estado aprobado la petición de Ana.")
        stored = seerr.json(path)
        check(es_peticion_de_ensayo(stored, request_id, ana_id)
              and auto_approved(stored, ana_id)
              and stored["seasons"][0]["status"] == APPROVED,
              "Seerr no conservó la autoaprobación de la única temporada pedida por Ana.")
    finally:
        no_download_services(seerr)
        candidate = seerr.json(path)
        check(es_peticion_de_ensayo(candidate, request_id, ana_id)
              and candidate["status"] in (PENDING, APPROVED),
              f"La petición #{request_id} no cumple las condiciones de limpieza.")
        seerr.json(path, "DELETE")
    remaining = (seerr.json(f"/tv/{TMDB_SERIE}").get("mediaInfo") or {}).get("requests", [])
    check(not remaining, "La ficha de ensayo conserva peticiones tras la limpieza.")
    print(f"OK: petición #{request_id} de Ana, temporada {TEMPORADA} autoaprobada y retirada.")


def main():
    """Usa identidades verificadas de Jellyfin y serializa las pruebas de Seerr."""
    creds = accounts()
    with (LOCAL / "solicitudes.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with session("admin", creds["admin"], "serie-admin") as admin, \
             session("ana", creds["ana"], "serie-ana") as ana:
            seerr, public = admin_seerr(admin, creds["admin"])
            check(public["initialized"], "Inicializa el laboratorio básico con make iniciar.")
            probar_temporada(seerr, ana, connect_guest(ana, "ana", creds["ana"]))


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        sys.exit(f"Falló una comprobación de la API con HTTP {error.code}.")
    except (OSError, RuntimeError) as error:
        sys.exit(str(error))
