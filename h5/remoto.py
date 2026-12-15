"""Gestiona la entrada privada de H5 mediante Tailscale y Caddy.

El nodo se autoriza en la cuenta de Javier. Caddy escucha en su IP
Tailscale, sólo permite los dispositivos indicados y apunta al proyecto
H5 que reúne películas y series. La CLI no publica puertos en el host.
"""

import argparse
from ipaddress import ip_address
import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ("docker", "compose", "-p", "multimedia-h5-remoto", "-f", "compose.h5.remoto.yaml")
NODO = "multimedia-h5-remoto-tailscale-1"
RED = "multimedia-h3-h5-pioneer_default"


def ejecutar(*comando, env=None, capturar=False):
    """Ejecuta Docker en el repositorio y devuelve stdout si se solicita."""
    return subprocess.run(comando, cwd=ROOT, env=env, check=True, text=True,
                          capture_output=capturar).stdout


def estado():
    """Devuelve el estado que comunica el daemon local de Tailscale."""
    return json.loads(ejecutar("docker", "exec", NODO, "tailscale", "status", "--json", capturar=True))


def habilitar(clientes, *, autoprueba=False):
    """Abre únicamente HTTPS en la IP Tailscale para los clientes seleccionados."""
    info = estado()
    if info["BackendState"] != "Running":
        raise RuntimeError("Javier debe asociar el nodo de ensayo a su red de Tailscale.")
    nodo = info["Self"]
    pares = {ip for peer in (info.get("Peer") or {}).values() for ip in (peer.get("TailscaleIPs") or [])}
    elegidos = {str(ip_address(ip)) for ip in clientes}
    if not 1 <= len(elegidos) <= 4 or not elegidos <= pares:
        raise RuntimeError("Indica sólo las IP de Tailscale de los dispositivos autorizados para el ensayo.")
    nombre = nodo["DNSName"].rstrip(".")
    if nombre not in (info.get("CertDomains") or []):
        raise RuntimeError("La red de Javier debe tener habilitados los certificados HTTPS de Tailscale.")
    direcciones = [ip_address(ip) for ip in nodo.get("TailscaleIPs", [])]
    if not direcciones:
        raise RuntimeError("El nodo no tiene direcciones de Tailscale asignadas.")
    if autoprueba:
        elegidos.update(map(str, direcciones))

    inspeccion = json.loads(ejecutar("docker", "inspect", NODO, capturar=True))[0]
    if RED not in inspeccion["NetworkSettings"]["Networks"]:
        ejecutar("docker", "network", "connect", RED, NODO)
    enlaces = " ".join(str(ip) if ip.version == 4 else f"[{ip}]" for ip in direcciones)
    env = {**os.environ, "H5_SITIO": nombre, "H5_IP": enlaces, "H5_CLIENTES": " ".join(sorted(elegidos))}
    ejecutar(*COMPOSE, "--profile", "https", "up", "-d", "--no-deps", "caddy", env=env)
    print(f"Moonfin de ensayo: https://{nombre}/Moonfin/Web/")


def main():
    """Arranca la autorización, consulta el nodo o activa la entrada restringida."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=("autorizar", "estado", "iniciar", "parar"))
    parser.add_argument("clientes", nargs="*")
    parser.add_argument("--autoprueba", action="store_true", help="permite comprobar HTTPS desde el propio nodo")
    args = parser.parse_args()
    if args.accion == "autorizar":
        ejecutar(*COMPOSE, "up", "-d", "tailscale")
        ejecutar("docker", "exec", NODO, "tailscale", "up", "--hostname=media-ensayo",
                 "--accept-dns=false", "--accept-routes=false", "--timeout=0s")
    elif args.accion == "estado":
        info = estado()
        print(info["BackendState"])
    elif args.accion == "iniciar":
        habilitar(args.clientes, autoprueba=args.autoprueba)
    else:
        ejecutar(*COMPOSE, "--profile", "https", "stop")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"H5 remoto: {error}")
