#!/usr/bin/env python3
"""Vincula y prueba las solicitudes del laboratorio a través de Moonbase.

La CLI recibe `iniciar` o `probar`. Lee `.local/cuentas.json` y se conecta
a Jellyfin y Seerr en 127.0.0.1, en los puertos `JELLYFIN_PORT` y
`SEERR_PORT`. `iniciar` vincula ambos servicios y da a los invitados
permiso para solicitar películas y series estándar con autoaprobación.
`probar` consulta el catálogo y comprueba la autoría, persistencia y
visibilidad de la solicitud de Ana. Reutiliza una petición histórica
pendiente o una aprobada automáticamente. Imprime las URL o el resultado
de la prueba y termina con un error si falla.
"""
import argparse
import fcntl
from http.cookiejar import CookieJar
import json
import os
import sys
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener

from reproductor import Client, GUESTS, LOCAL, URL, accounts, check, session, wait_for


SEERR = f"http://127.0.0.1:{int(os.getenv('SEERR_PORT', '15055'))}"
JELLYFIN_HOST = "jellyfin"
MOONBASE_URL = "http://seerr:5055"
MOONBASE = "/Moonfin/Seerr"
PROXY = MOONBASE + "/Api"
PLUGIN_CONFIGURATION = "/Plugins/8c5d0e914f2a4b6d9e3f1a7c8d9e0f2b/Configuration"
MEDIA_SERVER_JELLYFIN = 2
MEDIA_SERVER_UNCONFIGURED = 4
REQUEST_PERMISSION = 32
AUTO_APPROVE_PERMISSION = 128
GUEST_PERMISSIONS = REQUEST_PERMISSION | AUTO_APPROVE_PERMISSION
PENDING = 1
APPROVED = 2
TEST_TITLE = "A Trip to the Moon"
TEST_MOVIE = 775


class SeerrClient:
    """Llama a la API local de Seerr conservando las cookies de su sesión."""

    def __init__(self):
        """Crea un cliente con un almacén de cookies vacío."""
        self.cookies = CookieJar()
        self.opener = build_opener(HTTPCookieProcessor(self.cookies))

    def json(self, path, method="GET", body=None):
        """Envía `method` a la ruta `path` bajo `/api/v1` de Seerr.

        Codifica `body` como JSON cuando se proporciona y reenvía el
        token CSRF de la cookie en la cabecera esperada. Devuelve el JSON
        decodificado o None si el cuerpo está vacío. Propaga errores HTTP,
        de conexión y de decodificación.
        """
        headers = {"Content-Type": "application/json", "Origin": SEERR}
        csrf = next((cookie.value for cookie in self.cookies if cookie.name == "XSRF-TOKEN"), None)
        if csrf:
            headers["X-XSRF-TOKEN"] = csrf
        data = json.dumps(body).encode() if body is not None else None
        request = Request(f"{SEERR}/api/v1{path}", data=data, method=method, headers=headers)
        with self.opener.open(request, timeout=20) as response:
            payload = response.read()
        return json.loads(payload) if payload else None


def same_identity(seerr_user, jellyfin_user):
    """Indica si los IDs de Jellyfin coinciden, ignorando guiones y mayúsculas."""
    user_id = (seerr_user.get("jellyfinUserId") or "").replace("-", "").lower()
    return user_id == jellyfin_user["Id"].replace("-", "").lower()


def auto_approved(request, user_id):
    """Indica si Seerr atribuye la solicitud y su aprobación a `user_id`."""
    return (request["status"] == APPROVED and request["requestedBy"]["id"] == user_id
            and (request.get("modifiedBy") or {}).get("id") == user_id)


def no_download_services(seerr):
    """Lanza RuntimeError si `seerr` tiene configurados Radarr o Sonarr."""
    check(not seerr.json("/settings/radarr") and not seerr.json("/settings/sonarr"),
          "La prueba requiere que Seerr esté sin servicios Radarr y Sonarr.")


def admin_seerr(jellyfin_admin, password, setup=False):
    """Autentica al propietario de Seerr con la clave `password` de Jellyfin.

    Espera a Seerr y permite configurar el enlace inicial si `setup` es
    verdadero y el servidor está por configurar. Con `jellyfin_admin`
    verifica que el propietario de Seerr comparte identidad con el
    administrador local. Verifica también el destino del enlace y el ID
    del servidor Jellyfin. Devuelve el cliente autenticado y los ajustes
    públicos leídos antes de autenticar. Un vínculo inesperado provoca
    RuntimeError.
    """
    seerr = SeerrClient()
    wait_for("Seerr", lambda: seerr.json("/status"))
    public = seerr.json("/settings/public")
    server_type = public["mediaServerType"]
    credentials = {"username": "admin", "password": password}
    if setup and server_type == MEDIA_SERVER_UNCONFIGURED and not public["initialized"]:
        credentials.update(hostname=JELLYFIN_HOST, port=8096, useSsl=False, urlBase="",
                           serverType=MEDIA_SERVER_JELLYFIN)
    else:
        check(server_type == MEDIA_SERVER_JELLYFIN, "Seerr debe estar vinculado a Jellyfin.")
    user = seerr.json("/auth/jellyfin", "POST", credentials)
    check(user["id"] == 1 and same_identity(user, jellyfin_admin.json("/Users/Me")),
          "El propietario de Seerr no corresponde al administrador del Jellyfin local.")
    # Seerr llega a Jellyfin por la red de Compose. El ID confirma el destino.
    link = seerr.json("/settings/jellyfin")
    local_server = Client().json("/System/Info/Public")
    check(link["ip"] == JELLYFIN_HOST and link["port"] == 8096 and not link["useSsl"]
          and not link["urlBase"] and link["serverId"] == local_server["Id"],
          "La configuración de Seerr apunta a otro servidor Jellyfin.")
    return seerr, public


def imported_guest(seerr, user):
    """Devuelve la ficha en `seerr` correspondiente a `user` de Jellyfin.

    Importa la cuenta solo si la primera consulta devuelve HTTP 404,
    luego lee la ficha. Propaga los demás errores HTTP.
    """
    path = f"/user/jellyfin/{user['Id']}"
    try:
        return seerr.json(path)
    except HTTPError as error:
        if error.code != 404:
            raise
    seerr.json("/user/import-from-jellyfin", "POST", {"jellyfinUserIds": [user["Id"]]})
    return seerr.json(path)


def start(creds):
    """Configura Seerr y el proxy de Moonbase con las cuentas de Jellyfin.

    Usa `creds` para autenticar a `admin` en el laboratorio ya arrancado.
    Importa los invitados que falten, habilita la autoaprobación de sus
    nuevas solicitudes estándar y restringe el acceso a cuentas Jellyfin.
    Sincroniza y habilita Películas y Series y configura Moonbase.
    Reutiliza el vínculo, las cuentas y los ajustes que ya coincidan.
    Lanza RuntimeError si las identidades difieren o faltan las bibliotecas
    esperadas. Imprime las URL locales de Moonfin y Seerr.
    """
    with session("admin", creds["admin"], "solicitudes-admin") as admin:
        seerr, public = admin_seerr(admin, creds["admin"], setup=True)
        policy = {"defaultPermissions": GUEST_PERMISSIONS, "newPlexLogin": False,
                  "localLogin": False, "mediaServerLogin": True}
        main = seerr.json("/settings/main")
        if any(main.get(key) != value for key, value in policy.items()):
            seerr.json("/settings/main", "POST", policy)
        users = {user["Name"]: user for user in admin.json("/Users")}
        for name in GUESTS:
            user = users.get(name)
            check(user and user["Policy"]["IsHidden"] and not user["Policy"]["IsAdministrator"],
                  f"Falta la cuenta privada y sin elevación de {name} en Jellyfin.")
            guest = imported_guest(seerr, user)
            check(same_identity(guest, user) and guest["id"] != 1,
                  f"La cuenta de Seerr de {name} no coincide con Jellyfin.")
            if guest["permissions"] != GUEST_PERMISSIONS:
                seerr.json(f"/user/{guest['id']}", "PUT", {
                    "permissions": GUEST_PERMISSIONS, "username": guest.get("username") or "",
                })

        libraries = seerr.json("/settings/jellyfin/library/sync", "POST")
        expected = {"Películas", "Series"}
        check(expected.issubset({library["name"] for library in libraries}),
              "Seerr no pudo encontrar Películas y Series en el Jellyfin del laboratorio.")
        for library in libraries:
            if library["name"] in expected and not library["enabled"]:
                seerr.json(f"/settings/jellyfin/library/{library['id']}", "PUT", {"enabled": True})
        if not public["initialized"]:
            seerr.json("/settings/initialize", "POST")

        config = admin.json(PLUGIN_CONFIGURATION)
        integration = {"EnableSettingsSync": True, "SeerrEnabled": True, "SeerrUrl": MOONBASE_URL}
        if any(config.get(key) != value for key, value in integration.items()):
            config.update(integration)
            admin.json(PLUGIN_CONFIGURATION, "POST", config)
    print(f"Moonfin: {URL}/Moonfin/Web/\nSeerr: {SEERR}/ (administración local).")


def connect_guest(client, name, password):
    """Vincula al invitado `name` a Seerr y devuelve su ID de usuario allí.

    Usa la sesión de Jellyfin de `client` y la clave `password` del
    invitado para iniciar sesión a través de Moonbase. Comprueba que el
    proxy autentica la misma identidad con permisos de solicitud estándar
    y autoaprobación.
    Lanza RuntimeError si la política, el enlace o la identidad difieren.
    """
    jellyfin_user = client.json("/Users/Me")
    check(jellyfin_user["Policy"]["IsHidden"] and not jellyfin_user["Policy"]["IsAdministrator"],
          f"La cuenta de {name} debe seguir siendo privada y sin elevación en Jellyfin.")
    config = client.json(MOONBASE + "/Config")
    check(config["Enabled"] and config["UserEnabled"] and config["Url"] == MOONBASE_URL,
          f"La integración de Moonbase no está habilitada para {name}.")
    login = client.json(MOONBASE + "/Login", "POST", {
        "Username": name, "Password": password, "AuthType": "jellyfin",
    })
    user = client.json(PROXY + "/auth/me")
    check(login["success"] and login["seerrUserId"] == user["id"] and same_identity(user, jellyfin_user)
          and user["id"] != 1 and user["permissions"] == GUEST_PERMISSIONS,
          f"Moonbase no vinculó a {name} con los permisos de invitado previstos en Seerr.")
    return user["id"]


def test_request(guest, guest_id):
    """Devuelve la solicitud de ensayo y si fue creada o reutilizada.

    Busca el título fijado mediante la sesión Moonbase de `guest`. Acepta
    una solicitud estándar ya existente de `guest_id` si está pendiente
    o aprobada. Si falta, exige que el POST devuelva la autoaprobación.
    Una ficha, solicitud o identidad distinta de la esperada causa
    RuntimeError.
    """
    search = guest.json(f"{PROXY}/search?query={quote(TEST_TITLE)}")
    check(any(item["id"] == TEST_MOVIE and item["mediaType"] == "movie" for item in search["results"]),
          "La búsqueda de Seerr no devolvió la película de ensayo.")
    movie = guest.json(f"{PROXY}/movie/{TEST_MOVIE}")
    check(movie["id"] == TEST_MOVIE and movie["title"] == TEST_TITLE,
          "La ficha de Seerr no coincide con la película de ensayo.")
    requests = (movie.get("mediaInfo") or {}).get("requests", [])
    if requests:
        check(len(requests) == 1, "Hay varias solicitudes existentes para la película de ensayo.")
        request = requests[0]
        check(request["status"] in (PENDING, APPROVED),
              "La petición histórica de ensayo tiene un estado inesperado.")
        action = "reutilizada"
    else:
        request = guest.json(PROXY + "/request", "POST", {
            "mediaType": "movie", "mediaId": TEST_MOVIE, "is4k": False,
        })
        action = "creada"
    check(request["type"] == "movie" and not request["is4k"] and request["requestedBy"]["id"] == guest_id,
          "La solicitud de ensayo debe ser una petición estándar de la invitada.")
    if action == "creada":
        check(auto_approved(request, guest_id), "Seerr no devolvió la solicitud autoaprobada por Ana.")
    return request, action


def smoke(creds):
    """Ensaya por API las solicitudes a través del proxy de Moonbase.

    Usa `creds` para verificar el vínculo administrativo y las sesiones
    separadas de Ana y Luis. Comprueba que Radarr y Sonarr estén ausentes,
    que Seerr conserve la solicitud de Ana y que el listado y
    la consulta directa respeten los permisos de ambos invitados. La
    solicitud queda guardada para repetir el ensayo. Imprime el resultado
    o lanza RuntimeError si falla una comprobación. El recorrido en
    Firefox se ejecuta con `make peticion-web`.
    """
    with session("admin", creds["admin"], "solicitudes-admin") as admin:
        seerr, public = admin_seerr(admin, creds["admin"])
        check(public["initialized"] and public["mediaServerLogin"]
              and not public["newPlexLogin"] and not public["localLogin"],
              "Seerr debe estar inicializado con acceso limitado a cuentas Jellyfin importadas.")
        check(seerr.json("/settings/main")["defaultPermissions"] == GUEST_PERMISSIONS,
              "Seerr no tiene los permisos de invitado previstos como valor predeterminado.")
        no_download_services(seerr)
    with session("ana", creds["ana"], "solicitudes-ana") as ana, \
         session("luis", creds["luis"], "solicitudes-luis") as luis:
        ana_id = connect_guest(ana, "ana", creds["ana"])
        luis_id = connect_guest(luis, "luis", creds["luis"])
        check(ana_id != luis_id, "Ana y Luis comparten la misma cuenta de Seerr.")
        print("OK: Ana y Luis usan sus identidades privadas de Jellyfin mediante el proxy de Moonbase.", flush=True)
        request, action = test_request(ana, ana_id)
        request_id = request["id"]
        path = f"/request/{request_id}"
        persisted = seerr.json(path)
        check(persisted["id"] == request_id and persisted["type"] == "movie"
              and persisted["media"]["tmdbId"] == TEST_MOVIE and not persisted["is4k"]
              and persisted["status"] == request["status"] and persisted["requestedBy"]["id"] == ana_id
              and (action == "reutilizada" or auto_approved(persisted, ana_id)),
              "Seerr no conservó la solicitud de Ana con su estado y autoría.")
        check(ana.json(PROXY + path)["id"] == request_id, "Ana no puede consultar su solicitud.")
        for request_filter, status in (("pending", PENDING), ("approved", APPROVED)):
            visible = luis.json(PROXY + "/request", filter=request_filter)
            check(all(item["requestedBy"]["id"] == luis_id and item["status"] == status
                      for item in visible["results"]),
                  f"El listado de Luis con filtro {request_filter} contiene solicitudes ajenas o en otro estado.")
        try:
            luis.json(PROXY + path)
        except HTTPError as error:
            check(error.code == 403, "Seerr no devolvió 403 al consultar la solicitud de otra persona.")
        else:
            raise RuntimeError("Luis pudo consultar la solicitud de Ana.")
        no_download_services(seerr)
    if auto_approved(persisted, ana_id):
        state = "aprobada automáticamente"
    else:
        state = "pendiente histórica" if persisted["status"] == PENDING else "aprobada anteriormente"
    print(f"OK: '{TEST_TITLE}' {action} como solicitud {state} de Ana (#{request_id}).")


def main():
    """Ejecuta la acción indicada por la CLI bajo un bloqueo local."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("iniciar", "probar"))
    args = parser.parse_args()
    creds = accounts()
    # Serializa los ensayos de este script para evitar peticiones duplicadas.
    with (LOCAL / "solicitudes.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        (start if args.action == "iniciar" else smoke)(creds)


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        sys.exit(f"Error en solicitudes: HTTP {error.code} en {urlsplit(error.url).path}.")
    except (OSError, RuntimeError) as error:
        sys.exit(f"Error en solicitudes: {error}")
