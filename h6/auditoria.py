"""Mide la muestra H6 por obra única y conserva la evidencia de cada edición.

Lee h6/muestra.json y consulta Archive Metadata, los enlaces HTTPS y la
identidad TMDB en Radarr. Los fallos de acceso quedan explícitos. Las
ediciones con permiso pendiente se someten solo a lectura de cabeceras.
"""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]


def consultar(url, *, method="GET", headers=None, tope=None):
    """Devuelve estado, cabeceras y bytes limitados de una consulta HTTPS o su fallo."""
    try:
        pedido = Request(url, method=method, headers=headers or {})
        with urlopen(pedido, timeout=16) as respuesta:
            return respuesta.status, dict(respuesta.headers), respuesta.read(tope)
    except URLError as error:
        return getattr(error, "code", None), {}, b""


def examinar(fila):
    """Amplía una edición con metadatos del archivo e identidad de catálogo contrastada."""
    resultado = {**fila, "pistas": fila.get("pistas"), "archivo_verificado": False, "catalogo_verificado": False}
    tmdb = fila.get("tmdb")
    if tmdb:
        code, _, data = consultar(f"https://api.radarr.video/v1/movie/{tmdb}")
        if code == 200:
            metadatos = json.loads(data)
            publicado = metadatos.get("Title")
            anio = metadatos.get("Year")
            resultado["catalogo"] = {"titulo": publicado, "anio": anio,
                                      "tmdb": metadatos.get("TmdbId"), "imdb": metadatos.get("ImdbId")}
            resultado["catalogo_verificado"] = metadatos.get("TmdbId") == tmdb and (
                f"({anio})" in fila["obra"]
            )
    if fila["coleccion"] == "National Screening Room":
        url = f"https://www.loc.gov/item/{fila['id']}/?fo=json"
        resultado["estado_ficha"], _, _ = consultar(url, method="HEAD")
        return resultado
    identificador = fila["id"]
    resultado["procedencia"] = f"https://archive.org/details/{identificador}"
    code, _, data = consultar(f"https://archive.org/metadata/{identificador}")
    resultado["estado_ficha"] = code
    if code != 200:
        return resultado
    item = json.loads(data)
    metadata = item.get("metadata") or {}
    resultado["permiso_declarado_en_ficha"] = metadata.get("licenseurl")
    resultado["autor_declarado_en_ficha"] = metadata.get("creator")
    formatos = [f for f in item.get("files", []) if f["name"].lower().endswith((".mkv", ".mp4", ".avi", ".mov"))]
    originales = [f for f in formatos if f.get("source") == "original"] or formatos
    archivo = next((f for f in formatos if f["name"] == fila.get("archivo")), None)
    if archivo is None and not fila.get("archivo") and originales:
        archivo = max(originales, key=lambda f: int(f.get("size", 0)))
    if archivo is None:
        return resultado
    descarga = f"https://archive.org/download/{identificador}/{quote(archivo['name'])}"
    code, headers, _ = consultar(descarga, method="HEAD")
    resultado.update(archivo=archivo["name"], url=descarga, bytes=int(archivo["size"]), sha1=archivo.get("sha1"),
                     formato=archivo.get("format"), ancho=archivo.get("width"), alto=archivo.get("height"),
                     duracion=archivo.get("length"), estado_archivo=code)
    if fila.get("permiso") and code == 200:
        code, _, cabecera = consultar(descarga, headers={"Range": "bytes=0-63"}, tope=64)
        resultado["archivo_verificado"] = code == 206 and (b"ftyp" in cabecera or cabecera.startswith(b"\x1aE\xdf\xa3"))
    return resultado


def main():
    """Guarda el inventario completo y muestra medidas por título único de la muestra."""
    muestra = json.loads((ROOT / "h6/muestra.json").read_text())
    with ThreadPoolExecutor(max_workers=8) as pool:
        inventario = list(pool.map(examinar, muestra))
    colecciones = defaultdict(list)
    for fila in inventario:
        colecciones[fila["coleccion"]].append(fila)
    resumen = {}
    for nombre, filas in colecciones.items():
        obras = {fila["obra"] for fila in filas}
        utiles = {fila["obra"] for fila in filas if
                  fila.get("permiso") and fila["archivo_verificado"] and fila["catalogo_verificado"]}
        resumen[nombre] = {"registros": len(filas), "obras_unicas": len(obras), "obras_utiles": sorted(utiles)}
    local = ROOT / ".local/h6"
    local.mkdir(mode=0o700, parents=True, exist_ok=True)
    salida = local / "auditoria-fuentes.json"
    salida.write_text(json.dumps({"fecha": datetime.now(timezone.utc).isoformat(),
                                 "resumen": resumen, "inventario": inventario}, ensure_ascii=False, indent=2) + "\n")
    salida.chmod(0o600)
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
