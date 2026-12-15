"""Ejecuta H6 desde gestores nuevos con Firefox y servicios reales.

Comprueba tres peticiones de catálogo, un título sin ficha, dos invitados,
adquisición compartida, reinicio de qBittorrent y la ventana H3. Escribe el
resultado en .local/h6/<instancia>/evidencia.json al completar las pruebas.
"""

import argparse
from datetime import datetime, timezone
import json
import os
import shutil
import subprocess
from threading import Thread
from urllib.error import HTTPError

from playwright.sync_api import sync_playwright

from .servicio import LOCAL, ROOT, paso, servicios
from . import ediciones, gestores, navegador
from .web import PORT, Portal, ThreadingHTTPServer

from h3 import sonarr
from h3.aceptacion import progreso
from h3.fuente import ACTUAL
from h3.puente import episodios_de_jellyfin
from h4.descargas import _espacio, _fichero, _qb
from reproductor import accounts, check, session, wait_for
from solicitudes import PROXY, auto_approved, connect_guest


SINTEL = 45745
SIN_EDICION = 775
TITULO_LIBRE = "La estación de ensayo de H6"
CINE = ("movie", SINTEL, 0)
SERIE = ("tv", ACTUAL.tmdb, 1)


def ordenes(resultado):
    """Devuelve los IDs de episodios reservados de un paso del coordinador."""
    return {episodio for fila in resultado["orders"] for episodio in fila["episode_ids"]}


def solicitar_api(guest, invitado, tipo, tmdb, *, temporadas=None):
    """Envía una petición desde Moonbase y exige el mismo invitado como aprobador."""
    body = {"mediaType": tipo, "mediaId": tmdb, "is4k": False}
    if temporadas is not None:
        body["seasons"] = temporadas
    fila = guest.json(PROXY + "/request", "POST", body)
    check(auto_approved(fila, invitado), "Moonbase no devolvió la autoaprobación del invitado.")
    return fila["id"]


def presembrar_pelicula():
    """Usa una copia cotejada de Sintel en la revisión de medios sintéticos."""
    if ACTUAL.extension != "mkv":
        return False
    anterior = ROOT / ".local/h5/catalogo/Sintel.2010.1080p.mkv"
    edicion = ediciones.cargar(ROOT / "h6/sintel.json")[SINTEL][0]
    if not ediciones.verificado(anterior, edicion):
        return False
    _espacio(gestores.COMPOSE, gestores.RESERVA_MIB, 2 * edicion["bytes"])
    destino = LOCAL / "entrada" / str(SINTEL) / edicion["sha256"] / edicion["archivo"]
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix(".copia")
    shutil.copyfile(anterior, temporal)
    if not ediciones.verificado(temporal, edicion):
        raise RuntimeError("La copia local de Sintel no coincide con la edición oficial.")
    temporal.replace(destino)
    return True


def ver_pelicula(api, jellyfin, seerr, page, titulo):
    """Espera la importación HTTPS y la indexación de Jellyfin, midiendo la edición preservada."""
    temporal = LOCAL / "ediciones.json.tmp"
    temporal.write_bytes((ROOT / "h6/sintel.json").read_bytes())
    temporal.replace(LOCAL / "ediciones.json")
    copia_local = presembrar_pelicula()
    origen = "copia local verificada" if copia_local else "descarga HTTPS"
    print(f"Añadida una edición compatible al inventario H6. Película por {origen}.", flush=True)
    paso(jellyfin, seerr)

    def importada():
        """Recupera el archivo administrado de Sintel en Radarr."""
        movie = next(r for r in api("movie") if r["tmdbId"] == SINTEL)
        return movie if movie["hasFile"] else None

    movie = wait_for("la importación HTTPS de Radarr", importada, 150)
    jellyfin.json("/Library/Refresh", "POST")

    def indexada():
        """Reconcilia hasta que Jellyfin dé disponibilidad a la petición original."""
        paso(jellyfin, seerr)
        from .servicio import pelicula_indexada
        return pelicula_indexada(jellyfin, SINTEL)

    item = wait_for("Sintel reproducible en Jellyfin", indexada, 120)
    navegador.estado(page, titulo, "Se puede reproducir")
    archivo = api(f"moviefile/{movie['movieFileId']}")
    return {"archivo": _fichero(gestores.COMPOSE, "radarr-h4", archivo["path"], gestores.descargas.BIBLIOTECA),
            "jellyfin": item, "entrada": origen}


def comprobar_serie(jellyfin, seerr, ana, luis_page):
    """Reinicia con E1 en curso y verifica el reparto de episodios y enlaces duros."""
    qbit, _ = gestores.descargas._clave_qb(gestores.COMPOSE, sonarr.DESCARGA)
    qb = lambda ruta, form=None: _qb(gestores.COMPOSE, sonarr.DESCARGA, qbit, ruta, form)
    ofertas = gestores.sembrar_fuente()
    libres = _espacio(gestores.COMPOSE, gestores.RESERVA_MIB, 1)
    try:
        _espacio(gestores.COMPOSE, gestores.RESERVA_MIB, libres)
    except RuntimeError as error:
        check("Espacio insuficiente" in str(error), "La reserva debe rechazar solo por falta de disco.")
    else:
        raise RuntimeError("La reserva admitió una edición que ocuparía todo el espacio libre.")
    qb("transfer/setDownloadLimit", {"limit": 100 * 1024})
    try:
        primero = paso(jellyfin, seerr)
        gestor = gestores.Series([{"series": ACTUAL.tvdb, "season": 1}]).gestores[ACTUAL.tvdb]
        episodios = {r["number"]: r["id"] for r in gestor.catalogo() if r["season"] == 1}
        check(ordenes(primero) == {episodios[1]}, f"Se esperaba solo el primer emitido: {primero}.")

        def en_curso():
            """Devuelve una transferencia única y realmente incompleta con piezas recibidas."""
            torrents = qb("torrents/info")
            check(len(torrents) <= 1, "qBittorrent registró adquisiciones duplicadas antes de reiniciar.")
            return next((r for r in torrents if 0 < r["progress"] < 1 and r["downloaded"] > 0), None)

        activo = wait_for("la transferencia de E1 en curso", en_curso, 100)
        navegador.estado(luis_page, ACTUAL.titulo, "En cola")
        navegador.registrar(luis_page, ACTUAL.titulo, "tv", ACTUAL.anio, 1)
        subprocess.run([*gestores.COMPOSE, "restart", sonarr.DESCARGA, sonarr.SONARR], check=True)

        def reiniciado():
            """Acredita que el torrent vuelve con la misma identidad tras reiniciar."""
            return next((r for r in qb("torrents/info") if r["hash"] == activo["hash"]), None)

        despues = gestores.descargas._esperar(
            reiniciado, "el torrent reconciliado tras reiniciar", 60, (gestores.descargas.ErrorAPI, RuntimeError),
        )
        resultado = json.loads(subprocess.check_output(
            ["python3", "-m", "h6.servicio", "paso"], cwd=ROOT, text=True))
        check(not ordenes(resultado) and len(gestor.capturas()) == 1 and len(qb("torrents/info")) == 1,
              "El segundo invitado o el proceso nuevo provocó otra captura para E1.")
    finally:
        qb("transfer/setDownloadLimit", {"limit": 0})

    print("qBittorrent y Sonarr recuperaron una sola adquisición después del reinicio.", flush=True)

    def reproducibles(numeros):
        """Refresca la biblioteca hasta que estén indexados los episodios previstos."""
        esperados = {episodios[n] for n in numeros}
        wait_for("los archivos de Sonarr", lambda: esperados <= {
            fila["id"] for fila in gestor.catalogo() if fila["has_file"]
        }, 240)
        jellyfin.json("/Library/Refresh", "POST")

        def indexados():
            """Devuelve el índice si contiene medios para cada episodio esperado."""
            indices = episodios_de_jellyfin(jellyfin, gestor.catalogo())
            return indices if esperados <= {r[0] for r in indices.values()} else None

        return wait_for("los episodios importados e indexados", indexados, 150)

    playback = "5324820640004ddc8d38caca4c6de26e"
    indices = reproducibles((1,))
    progreso(jellyfin, ana, indices, episodios[1], 9, playback, contenedor=ACTUAL.extension)
    check(not ordenes(paso(jellyfin, seerr)), "El progreso del 9 % abrió la ventana antes de tiempo.")
    progreso(jellyfin, ana, indices, episodios[1], 10, playback, contenedor=ACTUAL.extension)
    check(ordenes(paso(jellyfin, seerr)) == {episodios[n] for n in (2, 3, 4)},
          "La ventana del 10 % debe autorizar solo E2–E4.")
    print("E1 se reprodujo en Jellyfin. Al 9 % no había órdenes y al 10 % se añadieron E2–E4.", flush=True)
    numeros = (1, 2, 3, 4)
    indices = reproducibles(numeros)
    if {"S01E05", "S01E06"} <= set(ofertas):
        progreso(jellyfin, ana, indices, episodios[4], 10, playback, contenedor=ACTUAL.extension)
        check(ordenes(paso(jellyfin, seerr)) == {episodios[n] for n in (5, 6)},
              "La ventana en el final de T1 debe incluir E5 y E6 solamente.")
        numeros = (*numeros, 5, 6)
        reproducibles(numeros)

    paso(jellyfin, seerr)
    navegador.estado(luis_page, ACTUAL.titulo, "Se puede reproducir")
    capturas = gestor.capturas()
    check(sorted(r["episodio"] for r in capturas) == sorted(episodios[n] for n in numeros),
          "El historial final contiene episodios repetidos o fuera de la temporada.")
    torrents = {r["hash"]: r for r in qb("torrents/info")}
    files = gestor.api("episodefile", consulta={"seriesId": gestor.series_id})
    file_por_id = {r["id"]: r["path"] for r in files}
    hipervinculos = {}
    por_episodio = {r["id"]: r["episodeFileId"] for r in gestor.api("episode", consulta={"seriesId": gestor.series_id})}
    for fila in capturas:
        ep = fila["episodio"]
        torrent = torrents[fila["info_hash"].lower()]
        origen = _fichero(gestores.COMPOSE, sonarr.DESCARGA, torrent["content_path"], sonarr.TORRENTS)
        destino = _fichero(gestores.COMPOSE, sonarr.SONARR, file_por_id[por_episodio[ep]], sonarr.BIBLIOTECA)
        check(origen == destino and destino[2] >= 2 and torrent["downloaded"] > 0,
              "El episodio no comparte dispositivo, inodo y hash con la descarga BitTorrent.")
        hipervinculos[ep] = destino
    return {"episodios": numeros, "capturas": capturas, "enlaces": hipervinculos,
            "antes_reinicio": {"hash": activo["hash"], "bytes": activo["downloaded"], "progreso": activo["progress"]},
            "despues_reinicio": {"hash": despues["hash"], "bytes": despues["downloaded"]},
            "disco_libre": libres, "reserva_bytes": gestores.RESERVA, "ventana_al_10": [2, 3, 4]}


def ensayar(browser, jellyfin, seerr, *, todo_api=False, retomar=False):
    """Verifica el ciclo H6 y devuelve la evidencia sin credenciales."""
    cuentas = accounts()
    api, _ = gestores.radarr()
    existentes = api("movie")
    cine_pendiente = retomar and all(
        r["tmdbId"] in (SINTEL, SIN_EDICION) and not r["hasFile"] for r in existentes
    )
    check((not existentes or cine_pendiente) and not gestores.conectar_sonarr()[2]("series")
          and not (LOCAL / "ediciones.json").exists(),
          "La aceptación requiere una instancia H6 nueva con gestores vacíos y el inventario sin habilitar.")
    with session("ana", cuentas["ana"], "h6-ensayo-ana") as ana, session("luis", cuentas["luis"], "h6-ensayo-luis") as luis:
        ana_id = connect_guest(ana, "ana", cuentas["ana"])
        luis_id = connect_guest(luis, "luis", cuentas["luis"])
        if retomar:
            from .servicio import aprobaciones
            anteriores = {(r["type"], r["media"]["tmdbId"]): r for r in aprobaciones(seerr)}
            esperadas = {("movie", SINTEL): ana_id, ("tv", ACTUAL.tmdb): ana_id, ("movie", SIN_EDICION): luis_id}
            check(set(anteriores) == set(esperadas) and
                  all(auto_approved(anteriores[clave], invitado) for clave, invitado in esperadas.items()),
                  "El intento anterior no dejó las tres peticiones autoaprobadas.")
            pelicula_id, serie_id, inv_id = (anteriores[clave]["id"] for clave in esperadas)
        elif todo_api:
            pelicula_id = solicitar_api(ana, ana_id, "movie", SINTEL)
            serie_id = solicitar_api(ana, ana_id, "tv", ACTUAL.tmdb, temporadas=[1])
        else:
            pelicula_id = navegador.solicitar(browser, cuentas["ana"], ana_id, "Sintel", 2010, "movie", SINTEL)
            serie_id = (navegador.solicitar(browser, cuentas["ana"], ana_id, ACTUAL.titulo, ACTUAL.anio, "tv", ACTUAL.tmdb)
                        if ACTUAL.extension == "mp4" else solicitar_api(ana, ana_id, "tv", ACTUAL.tmdb, temporadas=[1]))
        if not retomar:
            inv_id = solicitar_api(luis, luis_id, "movie", SIN_EDICION)
        try:
            duplicada = luis.json(PROXY + "/request", "POST", {
                "mediaId": ACTUAL.tmdb, "mediaType": "tv", "is4k": False, "seasons": [1],
            })
            check((duplicada or {}).get("id", serie_id) == serie_id, "Seerr duplicó la petición de la misma temporada.")
            repeticion = 200
        except HTTPError as error:
            if error.code not in (400, 409):
                raise
            repeticion = error.code
        # Sin semillas se puede registrar y consultar la serie antes de transferir.
        from .servicio import aprobaciones, sincronizar
        check([r["id"] for r in aprobaciones(seerr) if (r["type"], r["media"]["tmdbId"]) == ("tv", ACTUAL.tmdb)]
              == [serie_id], "Seerr debe conservar una sola adquisición para la temporada.")
        sincronizar(seerr)
        ana_page = navegador.portal(browser, "ana", cuentas["ana"])
        luis_page = navegador.portal(browser, "luis", cuentas["luis"], estrecho=True)
        navegador.registrar(ana_page, TITULO_LIBRE, "tv", None, 2)
        navegador.estado(ana_page, TITULO_LIBRE, "Espera identificación")
        navegador.estado(ana_page, "Sintel", "Espera una edición")
        navegador.estado(luis_page, "A Trip to the Moon", "Espera una edición")
        check(not luis_page.get_by_text(TITULO_LIBRE).count(), "La petición libre de Ana aparece para Luis.")
        navegador.registrar(luis_page, ACTUAL.titulo, "tv", ACTUAL.anio, 1)
        print("Peticiones autoaprobadas y estados visibles para dos invitados.", flush=True)
        serie = comprobar_serie(jellyfin, seerr, ana, luis_page)
        cine = ver_pelicula(api, jellyfin, seerr, ana_page, "Sintel")
        check(seerr.json(f"/request/{pelicula_id}")["id"] == pelicula_id,
              "La transición de Sintel debe conservar la petición inicial.")
        fotogramas = {
            "Sintel": navegador.reproducir_en_firefox(browser, cuentas["ana"], "Sintel", "Películas"),
            ACTUAL.titulo: navegador.reproducir_en_firefox(browser, cuentas["ana"], ACTUAL.titulo, "Series"),
        }
        return {"fuente_serie": ACTUAL.nombre_fuente, "solicitudes_seerr": [pelicula_id, serie_id, inv_id],
                "creadas_por_api": todo_api, "repeticion_desde_moonbase": repeticion,
                "sin_ficha": True, "sin_edicion": True, "pelicula": cine, "serie": serie, "firefox": fotogramas}


def main():
    """Sirve el portal durante el ensayo, guarda el informe y cede el puerto."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", action="store_true", help="envía las peticiones de catálogo por Moonbase HTTP")
    parser.add_argument("--retomar-peticiones", action="store_true", help="reutiliza las tres solicitudes iniciales verificadas")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", PORT), Portal) as portal, servicios() as (jellyfin, seerr):
        Thread(target=portal.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw, pw.firefox.launch() as browser:
                evidencia = ensayar(browser, jellyfin, seerr, todo_api=args.api, retomar=args.retomar_peticiones)
        finally:
            portal.shutdown()
    evidencia["fecha"] = datetime.now(timezone.utc).isoformat()
    destino = LOCAL / "evidencia.json"
    temporal = LOCAL / "evidencia.json.tmp"
    temporal.write_text(json.dumps(evidencia, ensure_ascii=False, indent=2) + "\n")
    temporal.chmod(0o600)
    temporal.replace(destino)
    print(f"Evidencia H6: {destino}", flush=True)


if __name__ == "__main__":
    main()
