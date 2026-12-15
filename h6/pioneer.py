"""Verifica las seis ediciones de Pioneer One para sembrarlas en H6.

H6 usa su propio caché de originales. Reutiliza copias de H5 que coinciden
con el SHA-256 esperado y descarga por HTTPS cualquier edición que falte.
"""

from pathlib import Path
import shutil

from h5.serie import EDICIONES, ORIGEN
from .ediciones import verificado
from urllib.parse import quote
import subprocess


ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".local/h6/catalogo"
BASE = "https://archive.org/download"
TEMPORADA = (*EDICIONES,
    (BASE + "/pioneer-one-ep.-5-sea-change", "PIONEER ONE Ep.5 Sea Change.mp4", 581477532,
     "a93dae88a1d0fc886282dae5d394e48498fa5c566d15347dfa4d82530a102d10"),
    ("https://ia801006.us.archive.org/10/items/pioneer-one-ep.-6-war-of-the-world-3mp-4_202608",
     "PIONEER ONE Ep.6 War of the World3mp4.mp4", 682324078,
     "0f4271b22c454c2900d9e620e85b6af4fa0c62ce77c04f52cdfd2b06ed889049"),
)


def obtener():
    """Deja los seis originales verificados en el caché H6 con reserva de espacio."""
    CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)
    total = sum(size for _, _, size, _ in TEMPORADA)
    if shutil.disk_usage(CACHE).free < total * 3 + 1024 ** 3:
        raise OSError("No queda espacio para conservar originales, semillas, descargas y reserva.")
    for ep, (base, nombre, size, sha) in enumerate(TEMPORADA, 1):
        edicion = {"bytes": size, "sha256": sha}
        ruta = CACHE / f"E{ep}.mp4"
        if verificado(ruta, edicion):
            continue
        anterior = ORIGEN / ruta.name
        parcial = ruta.with_suffix(".descarga")
        if verificado(anterior, edicion):
            shutil.copyfile(anterior, parcial)
        else:
            subprocess.run([
                "curl", "--fail", "--location", "--proto", "=https", "--proto-redir", "=https",
                "--retry", "2", "--max-time", "1800", "--max-filesize", str(size), "--silent", "--show-error",
                f"{base}/{quote(nombre)}", "--output", str(parcial),
            ], check=True)
        if not verificado(parcial, edicion):
            raise OSError(f"El archivo del episodio {ep} difiere de la edición comprobada.")
        parcial.chmod(0o644)
        parcial.replace(ruta)


if __name__ == "__main__":
    obtener()
