"""Acredita la adquisición local de Pioneer One en un proyecto H5 dedicado.

Descarga las ediciones autorizadas de Internet Archive en .local/h5, usa
el tracker privado de H3 y valida el recorrido de Seerr, Sonarr y Jellyfin.
"""

from datetime import datetime, timezone
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import quote


ROOT = Path(__file__).resolve().parents[1]
ORIGEN = ROOT / ".local/h5/catalogo/pioneer-one"
EDICIONES = (
    ("https://ia800100.us.archive.org/13/items/pioneer-one-ep.-1-earthfall-pilot",
     "PIONEER ONE Ep.1 Earthfall-Pilot.mp4", 506390582,
     "6d495d96a11b7d5169c76ea58d4fb895c04839a57fd5c7dc7ff7b3a1c06ac75d"),
    ("https://archive.org/download/pioneer-one-ep.-2-the-man-from-mars_202608",
     "PIONEER ONE Ep.2 The Man From Mars.mp4", 612235008,
     "da8e5b53c2b3c9167179ff7f9a390a013067c54308294c302dff3d598d3a8dfe"),
    ("https://archive.org/download/pioneer-one-ep.-3-alone-in-the-night",
     "PIONEER ONE Ep.3 Alone in the Night.mp4", 489702452,
     "14ee653da2276131dee913fd377d4d9415f392538512b85f786ca988c345b323"),
    ("https://archive.org/download/pioneer-one-ep.-4-triangular-diploma",
     "PIONEER ONE Ep.4 Triangular Diploma.mp4", 519616399,
     "2164351f6cfc2db19b0c301a341d304e4adc63f5e1ce7f086076693f4157e946"),
)


def obtener():
    """Completa las descargas HTTPS del catálogo acotado y verifica sus tamaños."""
    ORIGEN.mkdir(mode=0o700, parents=True, exist_ok=True)
    reserva = 1024 ** 3
    espacio = sum(tamano * 3 for _, _, tamano, _ in EDICIONES)
    if shutil.disk_usage(ORIGEN).free < espacio + reserva:
        raise RuntimeError("No hay espacio para los originales, la semilla, las descargas y la reserva.")
    verificados = {}
    for numero, (base, nombre, tamano, esperado) in enumerate(EDICIONES, 1):
        archivo = ORIGEN / f"E{numero}.mp4"
        origen = archivo
        if not archivo.exists():
            parcial = archivo.with_suffix(".mp4.incompleto")
            url = f"{base}/{quote(nombre)}"
            subprocess.run(["curl", "--fail", "--location", "--proto", "=https", "--proto-redir", "=https",
                            "--retry", "2", "--max-time", "1800", "--silent", "--show-error", url,
                            "--output", str(parcial)], check=True)
            origen = parcial
        if origen.stat().st_size != tamano:
            raise RuntimeError(f"El tamaño de E{numero} difiere de la edición prevista.")
        with origen.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != esperado:
            raise RuntimeError(f"El SHA-256 de E{numero} difiere de la edición prevista.")
        if origen != archivo:
            origen.chmod(0o644)
            origen.replace(archivo)
        verificados[numero] = digest
    return verificados


def solicitar(ana, seerr, ana_id, spec, proxy):
    """Aprueba una única solicitud de temporada con la identidad de la invitada."""
    from reproductor import check

    detalle = ana.json(f"{proxy}/tv/{spec.tmdb}")
    check(detalle["name"] == spec.titulo and detalle["externalIds"]["tvdbId"] == spec.tvdb,
          "El catálogo de Seerr no corresponde a Pioneer One.")
    previas = (detalle.get("mediaInfo") or {}).get("requests", [])
    check(len(previas) <= 1, "Hay varias solicitudes para la temporada de ensayo.")
    if previas:
        registro = seerr.json(f"/request/{previas[0]['id']}")
    else:
        registro = ana.json(proxy + "/request", "POST", {
            "mediaType": "tv", "mediaId": spec.tmdb, "seasons": [1], "is4k": False,
        })
    check(registro["status"] in (2, 5) and registro["requestedBy"]["id"] == ana_id
          and (registro.get("modifiedBy") or {}).get("id") == ana_id
          and [fila["seasonNumber"] for fila in registro["seasons"]] == [1],
          "La petición no conserva la T1 y la autoaprobación de la invitada.")
    return registro["id"]


def ordenes(resultado):
    """Devuelve los IDs de episodios seleccionados por un paso del coordinador."""
    return {episode for orden in resultado["orders"] for episode in orden["episode_ids"]}


def ensayar(gestor, hashes, spec, credenciales):
    """Comprueba que E1 y luego la ventana E2–E4 se importan una sola vez."""
    from h3.aceptacion import progreso, subprocess_puente
    from h3.puente import LOCAL, episodios_de_jellyfin, paso, session
    from h4.descargas import _fichero
    from reproductor import check, wait_for
    from solicitudes import PROXY, admin_seerr, connect_guest

    asignados = {r["number"]: r["id"] for r in gestor.catalogo() if r["season"] == 1}
    check(set(asignados) == set(range(1, 7)), "Falta el catálogo de seis episodios de T1.")
    historial = {fila["episodio"] for fila in gestor.capturas()}
    with session("admin", credenciales["admin"], "h5-serie-admin") as admin, \
         session("ana", credenciales["ana"], "h5-serie-ana") as ana:
        seerr, _ = admin_seerr(admin, credenciales["admin"])
        ana_id = connect_guest(ana, "ana", credenciales["ana"])
        peticion = solicitar(ana, seerr, ana_id, spec, PROXY)
        inicio = paso(admin, seerr, gestor)
        check(ordenes(inicio) == {asignados[1]} - historial, "La aprobación debe iniciar solo E1.")
        wait_for("la importación de E1", lambda: any(
            fila["id"] == asignados[1] and fila["has_file"] for fila in gestor.catalogo()
        ), 150)
        admin.json("/Library/Refresh", "POST")

        def primero():
            """Localiza E1 ya disponible e indexado por Jellyfin."""
            indices = episodios_de_jellyfin(admin, gestor.catalogo())
            return indices if any(local == asignados[1] for local, _ in indices.values()) else None

        indices = wait_for("E1 en Jellyfin", primero, 90)
        progreso(admin, ana, indices, asignados[1], 10, "h5-pioneer", contenedor="mp4")
        ventana = paso(admin, seerr, gestor)
        esperados = {asignados[n] for n in (2, 3, 4)}
        check(ordenes(ventana) == esperados - historial, "El 10 % debe activar la ventana exacta de E2–E4.")
        check(subprocess_puente()["orders"] == [], "Un proceso nuevo repitió órdenes.")

        def importados():
            """Devuelve el catálogo cuando Sonarr ha importado los cuatro episodios."""
            filas = {fila["id"] for fila in gestor.catalogo() if fila["has_file"]}
            return filas if esperados | {asignados[1]} <= filas else None

        importacion = wait_for("la importación de E2–E4", importados, 240)
        capturas = gestor.capturas()
        check(sorted(row["episodio"] for row in capturas) == sorted(asignados[n] for n in (1, 2, 3, 4)),
              "Se capturaron episodios ajenos a la ventana o duplicados.")
        firma = {}
        for archivo in gestor.api("episodefile", consulta={"seriesId": gestor.series_id}):
            nombre = Path(archivo["path"]).name
            match = re.search(r"S01E0([1-4])", nombre, re.I)
            check(match, "Se importó un archivo ajeno a la ventana.")
            n = int(match[1])
            _, _, enlaces, tamano, digest = _fichero(("docker", "compose"), "sonarr-h3", archivo["path"], "/data/biblioteca/series")
            check(digest == hashes[n] and enlaces >= 2, f"E{n} difiere del original o perdió el enlace duro.")
            firma[n] = {"bytes": tamano, "sha256": digest, "enlaces": enlaces}
        check(firma.keys() == hashes.keys(), "Faltan archivos importados en Sonarr.")
        salida = {"fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"), "peticion": peticion,
                  "inicial": sorted(ordenes(inicio)), "ventana": sorted(ordenes(ventana)),
                  "episodios_importados": sorted(importacion), "capturas": len(capturas), "archivos": firma}
        destino = LOCAL / "evidencia-h5-serie.json"
        destino.write_text(json.dumps(salida, indent=2) + "\n")
        print(f"Pioneer One: petición #{peticion}, E1 y ventana E2–E4 importados. Evidencia: {destino}.")


def integrar_pelicula():
    """Repite la adquisición de Sintel en la misma instancia que la serie."""
    pelicula = ORIGEN.parent / "Sintel.2010.1080p.mkv"
    if not pelicula.is_file():
        raise RuntimeError("Prepara el original de Blender con make probar-h5-pelicula.")
    with pelicula.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != (
            "fae11ed41b2c99dfbeabce7ea5458446e21e7b840a982f510f2341919c3d9920"
        ):
            raise RuntimeError("El original de Sintel no coincide con la edición verificada.")
    compose = f"{os.environ['COMPOSE_FILE']}:{ROOT}/compose.h4.yaml:{ROOT}/compose.h5.pelicula.yaml"
    env = {**os.environ, "COMPOSE_FILE": compose, "H4_PELICULA": "sintel",
           "H4_RADARR_PORT": "19178", "H5_SINTEL_ARCHIVO": str(pelicula)}
    subprocess.run([sys.executable, "-m", "h4.aceptacion"], env=env, check=True)


def main():
    """Prepara el proyecto de serie H5 y realiza el ensayo de extremo a extremo."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--con-pelicula", action="store_true", help="importa Sintel en la misma instancia")
    args = parser.parse_args()
    os.umask(0o077)
    os.chdir(ROOT)
    local = ROOT / ".local/h3/h5-pioneer"
    if local != local.resolve() or ORIGEN != ORIGEN.resolve():
        raise RuntimeError("Usa carpetas reales de ensayo.")
    os.environ.update({
        "COMPOSE_PROJECT_NAME": "multimedia-h3-h5-pioneer", "H3_SERIE": "pioneer-one",
        "COMPOSE_FILE": f"{ROOT}/compose.yaml:{ROOT}/compose.h3.yaml:{ROOT}/compose.h5.serie.yaml",
        "MULTIMEDIA_LOCAL": str(local), "H5_PIONEER_ORIGEN": str(ORIGEN),
        "JELLYFIN_PORT": "19196", "SEERR_PORT": "19155", "H3_SONARR_PORT": "19189",
    })
    from h3.aceptacion import sembrar
    from h3.fuente import ACTUAL
    from h3.puente import accounts, exigir_laboratorio, sonarr

    exigir_laboratorio()
    local.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (local / "aceptacion-h5.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        hashes = obtener()
        subprocess.run([sys.executable, "scripts/reproductor.py", "iniciar"], check=True)
        subprocess.run(["docker", "compose", "up", "-d", "seerr", "sonarr-h3", "descarga-h3", "semilla-h3"], check=True)
        subprocess.run([sys.executable, "scripts/solicitudes.py", "iniciar"], check=True)
        sembrar(tuple(ACTUAL.episodios))
        ensayar(sonarr.configurar(), hashes, ACTUAL, accounts())
        if args.con_pelicula:
            integrar_pelicula()


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"H5 serie: {error}")
