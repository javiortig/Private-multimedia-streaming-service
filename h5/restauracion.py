"""Copia y restaura un ensayo sintético H5 en proyectos Compose separados.

La CLI solo usa instancias H3 con prefijo h5, guarda copias privadas en
.local/h5 y restaura sobre un destino vacío. Requiere Docker y Compose.
"""

import argparse
from contextlib import closing, contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
IMAGEN = "python:3.13-alpine@sha256:b47659d21a60135f52f162f9a9234784dcef99bdbaf6cd57c8486bfd0eddb29d"
CADDY = "caddy:2-alpine@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0"
SERVICIOS = ("jellyfin", "seerr", "fuente-h3", "sonarr-h3", "descarga-h3", "semilla-h3")
VOLUMENES = ("media", "seerr-config", "fixture-h3", "sonarr-h3", "descarga-h3", "semilla-h3")
ESTADO = (*VOLUMENES, "jellyfin")
ARCHIVOS = ("cuentas.json", "coordinador.sqlite", "evidencia-h3.json", "observacion.json")
EXTRAER = '''
import sys
import tarfile

def validado(member, path):
    """Rechaza rutas y enlaces externos y conserva los permisos de la copia."""
    usable = tarfile.tar_filter(member, path)
    tarfile.data_filter(usable, path)
    return usable

with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as archive:
    archive.extractall("/estado", numeric_owner=True, filter=validado)
'''


def ejecutar(*comando, env=None, check=True, **opciones):
    """Ejecuta un comando en el repositorio y propaga los fallos."""
    return subprocess.run(comando, cwd=ROOT, env=env, check=check, **opciones)


class Laboratorio:
    """Define el nombre, estado y puertos de una instancia H5 del laboratorio H3."""

    def __init__(self, instancia, puerto):
        """Asigna los puertos relativos a Jellyfin, su proyecto y carpeta privados."""
        self.instancia = instancia
        self.proyecto = f"multimedia-h3-{instancia}"
        self.local = ROOT / ".local/h3" / instancia
        if self.local != self.local.resolve():
            raise RuntimeError("La carpeta de ensayo no puede ser un enlace simbólico.")
        if not 1065 <= puerto <= 65534:
            raise RuntimeError("El puerto de Jellyfin debe estar entre 1065 y 65534.")
        jellyfin, seerr, sonarr = self.puertos = (puerto, puerto - 41, puerto - 7)
        self.puerto_proxy = puerto + 1
        self.env = {
            **os.environ,
            "COMPOSE_PROJECT_NAME": self.proyecto,
            "COMPOSE_FILE": f"{ROOT}/compose.yaml:{ROOT}/compose.h3.yaml",
            "MULTIMEDIA_LOCAL": str(self.local),
            "H3_INSTANCIA": instancia,
            "JELLYFIN_PORT": str(jellyfin),
            "SEERR_PORT": str(seerr),
            "H3_JELLYFIN_PORT": str(jellyfin),
            "H3_SEERR_PORT": str(seerr),
            "H3_SONARR_PORT": str(sonarr),
        }

    def compose(self, *argumentos, **opciones):
        """Ejecuta Compose dentro del proyecto y la configuración del ensayo."""
        return ejecutar("docker", "compose", *argumentos, env=self.env, **opciones)

    def inspeccionar(self):
        """Devuelve los contenedores y comprueba montajes y puertos publicados."""
        ids = self.compose("ps", "--all", "--quiet", capture_output=True, text=True).stdout.split()
        if not ids:
            return []
        datos = json.loads(ejecutar("docker", "inspect", *ids, capture_output=True).stdout)
        for item in datos:
            labels = item["Config"]["Labels"]
            if labels.get("com.docker.compose.project") != self.proyecto:
                raise RuntimeError("Compose devolvió un contenedor fuera del proyecto de ensayo.")
            generador = labels.get("com.docker.compose.service") in ("preparar-medios", "preparar-fuente-h3")
            for mount in item["Mounts"]:
                if mount["Type"] == "volume" and not mount["Name"].startswith(self.proyecto + "_"):
                    # Las imágenes de los generadores declaran volúmenes anónimos descartables.
                    if not generador or mount["Destination"] not in ("/config", "/cache"):
                        raise RuntimeError("Se encontró un volumen ajeno al ensayo.")
                if mount["Type"] == "bind" and mount["Destination"] == "/config":
                    if Path(mount["Source"]) != self.local / "jellyfin":
                        raise RuntimeError("Jellyfin tiene un montaje de configuración ajeno.")
            for enlaces in (item["HostConfig"]["PortBindings"] or {}).values():
                if any(e["HostIp"] != "127.0.0.1" or int(e["HostPort"]) not in self.puertos for e in enlaces):
                    raise RuntimeError("Se encontró un puerto fuera del loopback asignado al ensayo.")
        return datos

    def inspeccionar_vacio(self):
        """Evita restaurar encima de una carpeta, un servicio o un volumen previo."""
        lista = ejecutar("docker", "volume", "ls", "--format", "{{.Name}}", capture_output=True, text=True)
        if self.local.exists() or self.inspeccionar() or any(
            name.startswith(self.proyecto + "_") for name in lista.stdout.splitlines()
        ):
            raise RuntimeError("El destino debe estar vacío. Usa otro nombre de destino.")

    def verificar(self, fase, observacion, informe=None):
        """Ejecuta la comprobación funcional con los endpoints de la instancia."""
        comando = ["uv", "run", "h5/verificacion.py", fase, str(observacion)]
        if informe is None:
            ejecutar(*comando, env=self.env)
        else:
            with self.proxy_local():
                ejecutar(*comando, str(informe), env={
                    **self.env, "H5_URL_VERIFICACION": f"http://127.0.0.1:{self.puerto_proxy}",
                })

    @contextmanager
    def proxy_local(self):
        """Publica temporalmente la misma política de Caddy en loopback."""
        nombre = f"{self.proyecto}-proxy"
        ejecutar("docker", "run", "--detach", "--rm", "--name", nombre, "--network", f"{self.proyecto}_default",
                 "--publish", f"127.0.0.1:{self.puerto_proxy}:8080",
                 "--env", "H5_SITIO=:8080", "--env", "H5_IP=0.0.0.0", "--env", "H5_CLIENTES=private_ranges",
                 "--mount", f"type=bind,source={ROOT}/h5/Caddyfile,target=/etc/caddy/Caddyfile,readonly",
                 CADDY, capture_output=True)
        try:
            yield
        finally:
            ejecutar("docker", "stop", nombre, check=False, capture_output=True)

    def transferir(self, nombre, archivo, modo):
        """Lee o restaura un tar conservando permisos y enlaces duros del volumen."""
        if nombre == "jellyfin":
            origen = f"type=bind,source={self.local / 'jellyfin'},target=/estado"
        else:
            origen = f"type=volume,source={self.proyecto}_{nombre},target=/estado,volume-nocopy"
        base = ("docker", "run", "--rm", "-i", "--network", "none", "--read-only", "--mount")
        if modo == "copiar":
            with archivo.open("xb") as salida:
                ejecutar(*base, origen + ",readonly", IMAGEN, "tar", "-cpf", "-", "-C", "/estado", ".",
                         stdout=salida)
        else:
            with archivo.open("rb") as entrada:
                ejecutar(*base, origen, IMAGEN, "python3", "-c", EXTRAER, stdin=entrada)


def ficha(path):
    """Devuelve tamaño y SHA-256 sin cargar el contenido completo en memoria."""
    with path.open("rb") as stream:
        return {"bytes": path.stat().st_size, "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}


def copiar_sqlite(origen, destino):
    """Crea un archivo autónomo de SQLite con los datos confirmados del origen."""
    with closing(sqlite3.connect(origen.as_uri() + "?mode=ro", uri=True)) as src:
        with closing(sqlite3.connect(destino)) as dst:
            src.backup(dst)


def validar(copia):
    """Exige un inventario completo y archivos regulares con su tamaño y SHA-256."""
    esperado = {nombre + ".tar" for nombre in ESTADO} | set(ARCHIVOS)
    manifiesto = json.loads((copia / "inventario.json").read_text())
    if set(manifiesto) != esperado:
        raise RuntimeError("El inventario de la copia está incompleto.")
    for nombre in sorted(esperado):
        archivo = copia / nombre
        if archivo.is_symlink() or not archivo.is_file() or ficha(archivo) != manifiesto[nombre]:
            raise RuntimeError(f"No se pudo validar {nombre} en la copia.")


def copiar(origen, copia):
    """Mide el origen preparado, lo detiene y publica una copia verificable."""
    evidencia = origen.local / "evidencia.json"
    if copia.exists() or not evidencia.is_file() or not origen.inspeccionar():
        raise RuntimeError("Se requiere una aceptación H3 del origen y una copia todavía inexistente.")
    with TemporaryDirectory(prefix="copia-", dir=copia.parent) as temporal:
        directorio = Path(temporal) / "estado"
        directorio.mkdir(mode=0o700)
        origen.verificar("origen", directorio / "observacion.json")
        origen.compose("stop", "--timeout", "30")
        if any(item["State"]["Running"] for item in origen.inspeccionar()):
            raise RuntimeError("El origen sigue en ejecución. La copia necesita escritores detenidos.")
        for nombre in ESTADO:
            origen.transferir(nombre, directorio / f"{nombre}.tar", "copiar")
        shutil.copyfile(evidencia, directorio / "evidencia-h3.json")
        shutil.copyfile(origen.local / "cuentas.json", directorio / "cuentas.json")
        copiar_sqlite(origen.local / "coordinador.sqlite", directorio / "coordinador.sqlite")
        manifiesto = {path.name: ficha(path) for path in sorted(directorio.iterdir())}
        (directorio / "inventario.json").write_text(json.dumps(manifiesto, indent=2) + "\n")
        validar(directorio)
        directorio.rename(copia)


def restaurar(destino, copia):
    """Valida la copia completa antes de crear volúmenes o arrancar el destino."""
    validar(copia)
    destino.inspeccionar_vacio()
    (destino.local / "jellyfin").mkdir(mode=0o700, parents=True)
    destino.local.chmod(0o700)
    for nombre in ("cuentas.json", "coordinador.sqlite"):
        shutil.copyfile(copia / nombre, destino.local / nombre)
    destino.compose("create", *SERVICIOS)
    destino.inspeccionar()
    for nombre in ESTADO:
        destino.transferir(nombre, copia / f"{nombre}.tar", "restaurar")
    # Las tareas generadoras de H3 reescribirían el material restaurado.
    destino.compose("up", "--detach", "--no-deps", "--wait", "--wait-timeout", "150", *SERVICIOS)
    destino.inspeccionar()


def main():
    """Selecciona la etapa de aceptación y serializa los cambios del ensayo."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=("ensayar", "preparar", "copiar", "restaurar", "verificar", "validar"))
    parser.add_argument("ensayo")
    parser.add_argument("--destino", default="revision")
    parser.add_argument("--puerto-origen", type=int, default=18696)
    parser.add_argument("--puerto-destino", type=int, default=18796)
    args = parser.parse_args()
    if any(not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,20}", nombre) for nombre in (args.ensayo, args.destino)):
        parser.error("Usa nombres de 1–21 letras minúsculas, cifras o guiones.")

    os.umask(0o077)
    base = ROOT / ".local/h5" / args.ensayo
    if base != base.resolve():
        raise RuntimeError("El directorio de la copia no puede ser un enlace simbólico.")
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    origen = Laboratorio(f"h5-origen-{args.ensayo}", args.puerto_origen)
    destino = Laboratorio(f"h5-destino-{args.ensayo}-{args.destino}", args.puerto_destino)
    if set(origen.puertos) & {*destino.puertos, destino.puerto_proxy}:
        raise RuntimeError("Los puertos del origen y del destino deben ser distintos.")
    copia = base / "copia"
    with (base / "ensayo.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.accion in ("ensayar", "preparar"):
            origen.inspeccionar_vacio()
            ejecutar("./scripts/laboratorio-h3", "probar", env=origen.env)
        if args.accion in ("ensayar", "copiar"):
            copiar(origen, copia)
        if args.accion == "ensayar":
            origen.compose("down")
        if args.accion == "validar":
            validar(copia)
        if args.accion in ("ensayar", "restaurar"):
            restaurar(destino, copia)
        if args.accion in ("ensayar", "verificar"):
            activos = {item["Config"]["Labels"]["com.docker.compose.service"]
                       for item in destino.inspeccionar() if item["State"]["Running"]}
            if activos != set(SERVICIOS):
                raise RuntimeError("El destino de revisión todavía no está restaurado.")
            destino.verificar("destino", copia / "observacion.json", base / f"evidencia-{args.destino}.json")
    print(f"H5 {args.accion} completado en {base}.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"H5: {error}")
