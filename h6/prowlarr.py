"""Evalúa Prowlarr con el índice privado de H6, sin sincronizar los gestores.

Configura únicamente un perfil interactivo y realiza una búsqueda por
TVDB en el puente Torznab. Guarda categorías e infohash sin las claves.
"""

import json
import os
import secrets
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from h3.fuente import ACTUAL, ORIGEN
from h4.descargas import _ajustar, _esperar, _exec, _proveedor
from .servicio import LOCAL, servicios


COMPOSE = ("docker", "compose")
HOST = f"http://127.0.0.1:{int(os.getenv('H6_PROWLARR_PORT', '19697'))}"


def evaluar():
    """Comprueba si el puente conserva la categoría TV y el infohash de una edición."""
    def leer_clave():
        """Recupera la clave de Prowlarr una vez creado su archivo de configuración."""
        return ET.fromstring(_exec(COMPOSE, "prowlarr-h6", "cat", "/config/config.xml")).findtext("ApiKey")

    clave = _esperar(leer_clave, "el inicio de Prowlarr", 45, (RuntimeError, ET.ParseError))

    def get(ruta, metodo="GET", cuerpo=None):
        """Llama a la API autenticada del contenedor Prowlarr de ensayo."""
        data = json.dumps(cuerpo).encode() if cuerpo is not None else None
        headers = {"X-Api-Key": clave, "Content-Type": "application/json"}
        with urlopen(Request(f"{HOST}/api/v1/{ruta}", headers=headers, data=data, method=metodo), timeout=30) as r:
            resultado = r.read()
        return json.loads(resultado) if resultado else None

    version = get("system/status")["version"]
    if get("config/host")["authenticationMethod"] == "none":
        password = secrets.token_urlsafe(27)
        _ajustar(get, "config/host", {
            "authenticationMethod": "forms", "authenticationRequired": "enabled",
            "username": "admin", "password": password, "passwordConfirmation": password,
        })
    perfiles = get("appprofile")
    perfil = next((p for p in perfiles if p["name"] == "H6 interactivo"), None)
    if perfil is None:
        perfil = get("appprofile", "POST", {"name": "H6 interactivo", "enableRss": False,
                                           "enableAutomaticSearch": False, "enableInteractiveSearch": True,
                                           "minimumSeeders": 1})
    indexador = _proveedor(get, "indexer", get("indexer"), "Torznab", {
        "name": "Fuente Torznab H6", "enable": True, "appProfileId": perfil["id"],
    }, {"baseUrl": ORIGEN, "apiPath": "/api"})
    query = urlencode({"t": "tvsearch", "tvdbid": ACTUAL.tvdb, "season": 1, "ep": 1, "apikey": clave})
    with urlopen(f"{HOST}/{indexador['id']}/api?{query}", timeout=30) as response:
        items = ET.fromstring(response.read()).findall("./channel/item")
    ediciones = []
    for item in items:
        atributos = {attr.attrib["name"]: attr.attrib["value"] for attr in item.findall("{*}attr")}
        ediciones.append({"titulo": item.findtext("title"), "infohash": atributos.get("infohash"),
                          "categorias": [attr.attrib["value"] for attr in item.findall("{*}attr")
                                         if attr.attrib["name"] == "category"]})
    if not ediciones or not all(fila["infohash"] for fila in ediciones):
        raise RuntimeError("Prowlarr no devolvió ediciones con infohash para el episodio.")
    informe = {"version": version, "perfil": perfil["name"], "ediciones": ediciones,
               "apps_sincronizadas": len(get("applications"))}
    salida = LOCAL / "prowlarr.json"
    salida.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n")
    salida.chmod(0o600)
    return informe


def main():
    """Ejecuta la evaluación solo con credenciales y servicios de H6."""
    with servicios():
        informe = _esperar(evaluar, "la prueba Prowlarr", 45, (OSError,))
    print(json.dumps(informe, ensure_ascii=False))


if __name__ == "__main__":
    main()
