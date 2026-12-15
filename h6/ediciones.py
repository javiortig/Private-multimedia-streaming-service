"""Lee un inventario de películas revisado por Javier y prepara su importación.

Cada edición HTTPS exige identidad TMDB, archivo, bytes, SHA-256, procedencia,
permiso, crédito y pistas. El catálogo local se vuelve a leer en cada paso.
Los archivos se verifican antes de publicarse en la entrada de Radarr.
"""

from contextlib import suppress
from hashlib import file_digest
import json
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import urlsplit


def cargar(ruta):
    """Devuelve las ediciones habilitadas por TMDB; rechaza un inventario incoherente."""
    if not ruta.is_file():
        return {}
    ediciones = {}
    ids = set()
    inventario = json.loads(ruta.read_text())
    if not isinstance(inventario, list) or not all(isinstance(fila, dict) for fila in inventario):
        raise ValueError("El inventario HTTPS debe contener una lista de ediciones.")
    for fila in inventario:
        if not fila.get("habilitada"):
            continue
        required = ("id", "titulo", "procedencia", "permiso", "atribucion", "archivo", "url", "sha256")
        if not all(isinstance(fila.get(campo), str) and fila[campo].strip() for campo in required):
            raise ValueError("La edición habilitada debe identificar el archivo, la procedencia y el permiso.")
        nombre = fila["archivo"]
        url = urlsplit(fila["url"])
        if (not fila.get("pistas")
                or type(fila.get("tmdb")) is not int or fila["tmdb"] <= 0
                or type(fila.get("bytes")) is not int or fila["bytes"] <= 0
                or not re.fullmatch(r"[0-9a-f]{64}", fila["sha256"])
                or url.scheme != "https" or not url.hostname or url.username or url.password
                or Path(nombre).name != nombre or Path(nombre).suffix.lower() not in (".mkv", ".mp4")
                or fila["id"] in ids):
            raise ValueError("El inventario HTTPS contiene una edición habilitada incompleta o duplicada.")
        ids.add(fila["id"])
        ediciones.setdefault(fila["tmdb"], []).append(fila)
    return ediciones


def verificado(ruta, edicion):
    """Comprueba tamaño e identidad binaria con un manifiesto de edición."""
    if not ruta.is_file() or ruta.stat().st_size != edicion["bytes"]:
        return False
    with ruta.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest() == edicion["sha256"]


def preparar(local, edicion, reserva):
    """Devuelve la ruta Radarr de una descarga íntegra y conserva los archivos válidos."""
    ruta = local / "entrada" / str(edicion["tmdb"]) / edicion["sha256"] / edicion["archivo"]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if not verificado(ruta, edicion):
        if shutil.disk_usage(ruta.parent).free < reserva + 2 * edicion["bytes"]:
            raise OSError("No queda espacio para descargar e importar con la reserva de H6.")
        parcial = ruta.with_suffix(".parcial")
        try:
            subprocess.run([
                "curl", "--fail", "--silent", "--show-error", "--location", "--proto", "=https",
                "--proto-redir", "=https", "--connect-timeout", "15", "--max-time", "1800",
                "--max-filesize", str(edicion["bytes"]), "--output", str(parcial), "--", edicion["url"],
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if not verificado(parcial, edicion):
                raise OSError("La descarga HTTPS difiere en tamaño o SHA-256.")
            parcial.chmod(0o644)
            parcial.replace(ruta)
        except subprocess.CalledProcessError as error:
            raise OSError(f"Falló la descarga HTTPS de la edición (código {error.returncode}).") from None
        finally:
            with suppress(FileNotFoundError):
                parcial.unlink()
    return "/entrada/" + ruta.relative_to(local / "entrada").as_posix()
