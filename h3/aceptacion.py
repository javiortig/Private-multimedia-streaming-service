"""Reproduce con servicios reales el recorrido local de precarga H3.

Prepara el laboratorio H3, comprueba la petición en Firefox y alimenta a
Jellyfin con eventos de dos invitados. Confronta las decisiones con Sonarr
y qBittorrent. Guarda la evidencia de aceptación en el estado privado.
"""

import fcntl
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import quote
from xml.etree import ElementTree as ET

from h4.descargas import _configurar_qb, _http_interno, _qb
from . import sonarr
from .fuente import ORIGEN, TVDB_ID
from .puente import (
    LOCAL, ROOT, admin_seerr, accounts, check, episodios_de_jellyfin,
    exigir_laboratorio, paso, progreso_activo, session, temporadas_aprobadas,
)
from reproductor import wait_for


COMPOSE = ("docker", "compose")
SEMILLA = "semilla-h3"
DESCARGA = "descarga-h3"
SEMBRADAS = ("S01E01", "S01E03", "S01E03E04", "S01E06", "S02E01")
ESPERADAS = {"S01E01", "S01E03", "S01E05", "S01E06"}


class RespuestaPerdida:
    """Interrumpe la confirmación de un envío real al Sonarr de ensayo."""

    def __init__(self, gestor, episodio):
        """Asocia un gestor y el ID cuya primera respuesta se va a perder."""
        self.gestor = gestor
        self.episodio = episodio
        self.enviada = False

    def ediciones(self, episodio):
        """Lee del gestor las ediciones candidatas para la posición indicada."""
        return self.gestor.ediciones(episodio)

    def observados(self, edicion):
        """Devuelve las confirmaciones reales de la edición en Sonarr."""
        return self.gestor.observados(edicion)

    def solicitar(self, edicion):
        """Envía la edición y simula que se perdió la primera respuesta de E3."""
        self.gestor.solicitar(edicion)
        if self.episodio in edicion["episode_ids"] and not self.enviada:
            self.enviada = True
            raise TimeoutError("Respuesta omitida en el ensayo después de la orden real")


def preparar():
    """Inicia Compose y ejecuta el recorrido de petición de temporada por Firefox."""
    subprocess.run([sys.executable, "scripts/reproductor.py", "iniciar"], cwd=ROOT, check=True)
    subprocess.run([*COMPOSE, "up", "-d", "seerr", "sonarr-h3", DESCARGA, SEMILLA], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "scripts/solicitudes.py", "iniciar"], cwd=ROOT, check=True)
    subprocess.run(["uv", "run", "tests/peticion_h3_moonfin.py"], cwd=ROOT, check=True)


def sembrar(esperadas=SEMBRADAS):
    """Verifica el tracker y añade solo las ediciones destinadas a servir piezas."""
    clave = _configurar_qb(COMPOSE, SEMILLA, "/fixture")

    def ofertas():
        """Lee del índice privado los hashes y el número de semillas por nombre."""
        data = _http_interno(COMPOSE, SEMILLA, ORIGEN, f"api?t=tvsearch&tvdbid={TVDB_ID}")
        items = ET.fromstring(data).findall("./channel/item")
        resultado = {}
        for item in items:
            enlace = item.findtext("link")
            atributos = {attr.attrib["name"]: attr.attrib["value"] for attr in item.findall("{*}attr")}
            for key in esperadas:
                if enlace == f"{ORIGEN}/release/{key}.torrent":
                    resultado[key] = atributos
        return resultado

    publicadas = ofertas()
    check(set(publicadas) == set(esperadas), "El índice no contiene las ediciones previstas.")
    actuales = _qb(COMPOSE, SEMILLA, clave, "torrents/info")
    hashes = {item["hash"] for item in actuales}
    check(hashes <= {item["infohash"] for item in publicadas.values()}, "La semilla H3 tiene torrents ajenos.")
    for key, atributos in publicadas.items():
        if atributos["infohash"] not in hashes:
            _qb(COMPOSE, SEMILLA, clave, "torrents/add", {
                "urls": f"{ORIGEN}/release/{key}.torrent", "savepath": "/fixture",
                "autoTMM": "false", "contentLayout": "Original", "stopped": "false",
            })
    _qb(COMPOSE, SEMILLA, clave, "torrents/reannounce", {"hashes": "all"})
    wait_for("los anuncios de las semillas H3",
             lambda: all(int(oferta["seeders"]) > 0 for oferta in ofertas().values()), 80)


def posiciones_t1(gestor):
    """Devuelve el mapa de número a ID de episodio de la serie en Sonarr."""
    return {row["number"]: row["id"] for row in gestor.catalogo() if row["season"] == 1}


def encolar_e5(gestor, episodio):
    """Prepara y acredita E5 como descarga previa de la temporada aprobada."""
    # Tras arrancar, Sonarr puede recuperar el historial antes de refrescar
    # la cola desde qBittorrent. Una captura registrada impide repetir el POST.
    ya_capturado = any(row["episodio"] == episodio for row in gestor.capturas())
    if not ya_capturado and episodio not in gestor.cola():
        candidatos = [item for item in gestor.ediciones(episodio)
                      if item["episode_ids"] == [episodio]]
        check(len(candidatos) == 1, "No se encontró la edición exacta de E5 para preparar la cola.")
        gestor.solicitar(candidatos[0])
    wait_for("E5 en la cola real de Sonarr", lambda: episodio in gestor.cola(), 75)


def progreso(jellyfin, invitado, indices, episodio, porcentaje, play_session, *, contenedor="mkv"):
    """Envía el progreso de un episodio disponible y espera que Jellyfin lo publique."""
    item, ticks = next((item, ticks) for item, (local, ticks) in indices.items() if local == episodio)
    check(ticks > 0, "Falta la duración del episodio sintético en Jellyfin.")
    posicion = (ticks * porcentaje + 99) // 100
    with invitado.request(f"/Videos/{item}/stream", query={"Static": "true"},
                          headers={"Range": "bytes=0-63"}) as video:
        cabecera = video.read(64)
        formato = cabecera.startswith(b"\x1a\x45\xdf\xa3") if contenedor == "mkv" else b"ftyp" in cabecera
        check(video.status == 206 and formato, "El invitado no recibe el archivo de ensayo esperado.")
    # Una sesión pausada conserva el tick exacto entre la escritura y la lectura.
    body = {"ItemId": item, "PositionTicks": posicion, "PlaySessionId": play_session,
            "CanSeek": True, "IsPaused": True, "PlayMethod": "DirectPlay"}
    invitado.json("/Sessions/Playing", "POST", body)
    invitado.json("/Sessions/Playing/Progress", "POST", body)
    user = invitado.json("/Users/Me")["Id"]
    wait_for("el progreso registrado por Jellyfin", lambda: any(
        event["user"] == user and event["episode_id"] == episodio and event["progress"] == porcentaje
        for event in progreso_activo(jellyfin, indices)
    ), 20)


def subprocess_puente():
    """Arranca un proceso de coordinación nuevo sobre la SQLite de la instancia."""
    comando = [sys.executable, "-m", "h3.puente"]
    return json.loads(subprocess.check_output(comando, cwd=ROOT, text=True))


def comprobar_episodios(resultado, episodios, *, exigir_todos=False):
    """Comprueba el alcance de las órdenes y su conjunto exacto en la primera ejecución."""
    pedidos = {episode for orden in resultado["orders"] for episode in orden["episode_ids"]}
    check(pedidos <= episodios, f"La fase emitió episodios fuera de su objetivo: {pedidos - episodios}.")
    if exigir_todos:
        check(pedidos == episodios, f"La fase inicial no emitió todos los episodios previstos: {episodios - pedidos}.")


def ensayar(jellyfin, seerr, ana, ana_otro, luis, gestor, *, primera):
    """Valida las ventanas y la reconciliación con progreso y órdenes reales."""
    e = posiciones_t1(gestor)
    check(set(e) == set(range(1, 7)), "Falta el catálogo completo de la primera temporada.")
    check(temporadas_aprobadas(seerr, {int(TVDB_ID)}) == [{"series": int(TVDB_ID), "season": 1}],
          "Solo debe estar autorizada la primera temporada antes de adquirir.")
    encolar_e5(gestor, e[5])
    # En una instalación nueva los episodios se generan después del arranque
    # de Jellyfin. Esperamos a su siguiente escaneo antes de enviar progreso.
    jellyfin.json("/Library/Refresh", "POST")

    def localizados():
        """Devuelve el índice de Jellyfin cuando ambos episodios de prueba existen."""
        mapping = episodios_de_jellyfin(jellyfin, gestor.catalogo())
        return mapping if {e[2], e[4]} <= {row[0] for row in mapping.values()} else None

    indices = wait_for("E2 y E4 reproducibles en Jellyfin", localizados, 90)

    inicial = paso(jellyfin, seerr, gestor)
    comprobar_episodios(inicial, {e[1]}, exigir_todos=primera)
    progreso(jellyfin, ana, indices, e[2], 9, "h3-ana")
    debajo = paso(jellyfin, seerr, gestor)
    comprobar_episodios(debajo, set())
    progreso(jellyfin, ana, indices, e[2], 10, "h3-ana")
    corte = RespuestaPerdida(gestor, e[3])
    ana_resultado = paso(jellyfin, seerr, gestor, emisor=corte)
    comprobar_episodios(ana_resultado, {e[3]}, exigir_todos=primera)

    def confirmar_reinicio():
        """Espera confirmación de E3 usando un proceso nuevo en cada intento."""
        salida = subprocess_puente()
        comprobar_episodios(salida, set())
        return salida if e[3] not in salida["uncertain"] else None

    if primera:
        check(corte.enviada, "El primer ensayo debe omitir la respuesta después del POST real de E3.")
    if corte.enviada:
        check(ana_resultado["uncertain"] == [e[3]], "H3 no retuvo E3 tras la respuesta perdida.")
    reinicio = wait_for("la reconciliación de E3 sin duplicar la orden", confirmar_reinicio, 90)
    if corte.enviada:
        check(e[3] in reinicio["reconciled"], "El reinicio debe acreditar la reconciliación de E3.")
    progreso(jellyfin, luis, indices, e[4], 10, "h3-luis")
    # La segunda sesión de Ana comparte su ventana aunque cambie el dispositivo.
    progreso(jellyfin, ana_otro, indices, e[2], 10, "h3-ana-segundo")
    luis_resultado = paso(jellyfin, seerr, gestor)
    comprobar_episodios(luis_resultado, {e[6]}, exigir_todos=primera)
    check({(e[2], 10), (e[4], 10)} <= {(p["episodio"], p["porcentaje"]) for p in luis_resultado["progreso"]},
          "Jellyfin debe informar de ambos invitados al 10 %.")
    repeticion = subprocess_puente()
    comprobar_episodios(repeticion, set())
    return {"inicio": inicial, "ana_9": debajo, "ana_10": ana_resultado,
            "reinicio": reinicio, "luis_10": luis_resultado, "repeticion": repeticion, "ids_t1": e}


def comprobar_cliente():
    """Verifica en qBittorrent las cuatro ediciones esperadas y el tracker de cada una."""
    clave = _configurar_qb(COMPOSE, DESCARGA, "/data/torrents")

    def capturas():
        """Devuelve las fichas del cliente cuando ha recibido todas las órdenes."""
        items = _qb(COMPOSE, DESCARGA, clave, "torrents/info")
        names = {item["name"].split(".")[3] for item in items}
        check(names <= ESPERADAS, f"El cliente recibió ediciones ajenas a la ventana: {names - ESPERADAS}")
        return items if names == ESPERADAS else None

    items = wait_for("E1, E3, E5 y E6 en qBittorrent", capturas, 120)
    for item in items:
        key = item["name"].split(".")[3]
        info_hash = quote(item["hash"])
        tracks = _qb(COMPOSE, DESCARGA, clave, f"torrents/trackers?hash={info_hash}")
        properties = _qb(COMPOSE, DESCARGA, clave, f"torrents/properties?hash={info_hash}")
        check(properties["private"] and [t["url"] for t in tracks if t["tier"] >= 0] ==
              [f"{ORIGEN}/announce/{key}"], "Se recibió un torrent ajeno al tracker H3.")
    return sorted(item["name"] for item in items)


def guardar(resultado):
    """Publica de forma atómica el informe verificable sin credenciales."""
    destino = LOCAL / "evidencia.json"
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    cambios_locales = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT))
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=LOCAL, delete=False) as report:
        json.dump(
            {"verificado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "instancia": LOCAL.name, "revision_git": revision, "cambios_locales": cambios_locales, **resultado},
            report, ensure_ascii=False, indent=2,
        )
        report.write("\n")
    os.replace(report.name, destino)
    print(f"OK: precarga H3. Evidencia: {destino}")


def main():
    """Ejecuta la aceptación en la instancia aislada y serializa sus repeticiones."""
    exigir_laboratorio()
    LOCAL.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (LOCAL / "aceptacion.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        primera = not (LOCAL / "coordinador.sqlite").exists()
        preparar()
        sembrar()
        gestor = sonarr.configurar()
        creds = accounts()
        with session("admin", creds["admin"], "h3-aceptacion") as jellyfin, \
             session("ana", creds["ana"], "h3-prueba-ana") as ana, \
             session("ana", creds["ana"], "h3-prueba-ana-segundo") as ana_otro, \
             session("luis", creds["luis"], "h3-prueba-luis") as luis:
            seerr, _ = admin_seerr(jellyfin, creds["admin"])
            resultado = ensayar(jellyfin, seerr, ana, ana_otro, luis, gestor, primera=primera)
        resultado["ejecucion_inicial"] = primera
        resultado["ediciones_en_qbittorrent"] = comprobar_cliente()
        esperamos = {resultado["ids_t1"][number] for number in (1, 3, 6)}
        resultado["episodios_importados"] = wait_for(
            "la importación de E1, E3 y E6 en Sonarr",
            lambda: sorted(esperamos) if esperamos <= {
                row["id"] for row in gestor.catalogo() if row["has_file"]
            } else None,
            150,
        )
        capturas = gestor.capturas()
        esperado = sorted(esperamos | {resultado["ids_t1"][5]})
        check(sorted(row["episodio"] for row in capturas) == esperado,
              "Sonarr debe tener exactamente una captura de E1, E3, E5 y E6.")
        resultado["capturas_sonarr"] = capturas
        guardar(resultado)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"H3: {error}")
