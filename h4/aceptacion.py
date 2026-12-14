"""Reproduce el flujo de adquisición autorizado dentro del laboratorio H4.

El lanzador fija los puertos, Compose y el estado privado. La prueba levanta
los servicios, vincula una petición aprobada de Ana con Radarr, espera la
descarga por BitTorrent y verifica el archivo importado en Jellyfin. El
informe JSON guarda el ID de Seerr y el resultado de la autoaprobación en
el directorio del laboratorio.
"""

import fcntl
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ("docker", "compose")
sys.path.insert(0, str(ROOT / "scripts"))

from reproductor import LOCAL, accounts
from . import descargas, solicitud
from .fuente import ACTUAL


def preparar_laboratorio():
    """Inicializa el proyecto Compose aislado y sus cuentas de Jellyfin y Seerr."""
    subprocess.run([sys.executable, "scripts/reproductor.py", "iniciar"], cwd=ROOT, check=True)
    subprocess.run(
        [*COMPOSE, "up", "-d", "seerr", "radarr-h4", "descarga-h4", "semilla-h4"],
        cwd=ROOT, check=True,
    )
    subprocess.run([sys.executable, "scripts/solicitudes.py", "iniciar"], cwd=ROOT, check=True)


def publicar_metadatos(video):
    """Añade el arte de ensayo a la ruta importada en el volumen compartido."""
    subprocess.run(
        [*COMPOSE, "run", "--rm", "--no-deps", "--entrypoint", "/bin/sh",
         "preparar-fuente-h4", "/lab/metadatos.sh", video, ACTUAL.clave],
        cwd=ROOT, check=True,
    )


def guardar_evidencia(resultado):
    """Publica el informe JSON cuando todas las comprobaciones han terminado."""
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=LOCAL, delete=False) as report:
        json.dump(
            {"verificado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), **resultado},
            report, ensure_ascii=False, indent=2,
        )
        report.write("\n")
    destination = LOCAL / "evidencia.json"
    os.replace(report.name, destination)
    print(f"Evidencia H4: {destination}")


def main():
    """Ejecuta una aceptación serializada en el estado aislado y registra el resultado."""
    proyecto = os.getenv("COMPOSE_PROJECT_NAME")
    h4 = LOCAL.parent == ROOT / ".local/h4" and proyecto == f"multimedia-h4-{LOCAL.name}"
    h5 = (ACTUAL.clave == "sintel" and LOCAL == ROOT / ".local/h3/h5-pioneer"
          and proyecto == "multimedia-h3-h5-pioneer")
    if not (h4 or h5):
        raise RuntimeError("Ejecuta H4 con make probar-h4 para usar la instancia aislada.")
    LOCAL.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (LOCAL / "aceptacion.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        preparar_laboratorio()
        creds = accounts()
        configuracion = descargas.configurar(COMPOSE)
        request_id, autoapproved = solicitud.solicitar_y_verificar_entrega(creds, configuracion)
        imported = descargas.verificar(configuracion)
        publicar_metadatos(imported["ruta_biblioteca"])
        available = solicitud.verificar_biblioteca(creds)
        available_in_seerr = solicitud.comprobar_disponibilidad(creds, request_id, available["jellyfin_id"])
        if not available_in_seerr:
            raise RuntimeError("Seerr todavía no marca como disponible el mismo vídeo que sirve Jellyfin.")
        guardar_evidencia({
            "solicitud_seerr": request_id,
            "aprobacion_automatica": autoapproved,
            "disponible_en_seerr": available_in_seerr,
            "adquisicion": imported,
            "jellyfin": available,
        })
        approval = "autoaprobada" if autoapproved else "con aprobación histórica del administrador"
        print(f"OK: solicitud {request_id} {approval} y disponible en Seerr y Jellyfin, "
              f"{imported['bytes_archivo']} bytes transferidos e importados.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"H4: {error}")
