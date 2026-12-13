"""Alimenta la precarga H3 con aprobaciones, reproducción y catálogo reales.

Consulta Seerr, Jellyfin y el Sonarr del laboratorio, conserva el estado en
SQLite e informa de las órdenes emitidas en JSON. La CLI ejecuta un paso o
consulta los servicios periódicamente con `--seguir`.
"""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys
import time

from coordinator.integracion import coordinar
from . import sonarr


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from reproductor import LOCAL, accounts, check, session
from solicitudes import APPROVED, admin_seerr


COMPLETED = 5


def exigir_laboratorio():
    """Rechaza operaciones fuera del proyecto Compose y el estado privado de H3."""
    check(LOCAL.parent == ROOT / ".local/h3" and
          os.getenv("COMPOSE_PROJECT_NAME") == f"multimedia-h3-{LOCAL.name}",
          "Ejecuta la precarga con scripts/laboratorio-h3 para usar su instancia aislada.")


def temporadas_aprobadas(seerr, series_tvdb):
    """Traduce las temporadas aprobadas por Seerr al identificador TVDB de Sonarr."""
    check(not seerr.json("/settings/sonarr"), "El coordinador requiere que Seerr no tenga un Sonarr conectado.")
    autorizadas = set()
    take = 50
    skip = 0
    tvdb_por_tmdb = {}
    while True:
        page = seerr.json(f"/request?take={take}&skip={skip}&filter=all")
        for request in page["results"]:
            if request["type"] != "tv" or request["is4k"] or request["status"] not in (APPROVED, COMPLETED):
                continue
            media = request["media"]
            tmdb = media["tmdbId"]
            if tmdb not in tvdb_por_tmdb:
                tvdb_por_tmdb[tmdb] = media.get("tvdbId") or (
                    seerr.json(f"/tv/{tmdb}").get("externalIds") or {}
                ).get("tvdbId")
            tvdb = tvdb_por_tmdb[tmdb]
            if tvdb is None or int(tvdb) not in series_tvdb:
                continue
            autorizadas.update((int(tvdb), season["seasonNumber"]) for season in request["seasons"]
                                if season["status"] in (APPROVED, COMPLETED))
        if skip + take >= page["pageInfo"]["results"]:
            break
        skip += take
    return [{"series": serie, "season": temporada} for serie, temporada in sorted(autorizadas)]


def episodios_de_jellyfin(jellyfin, episodes):
    """Indexa los episodios visibles de Jellyfin por ID local y marca los archivos."""
    por_posicion = {(row["series"], row["season"], row["number"]): row for row in episodes}
    series_gestionadas = {row["series"] for row in episodes}
    series = jellyfin.json("/Items", Recursive="true", IncludeItemTypes="Series", Fields="ProviderIds")["Items"]
    encontrados = {}
    for serie in series:
        tvdb = next((value for key, value in (serie.get("ProviderIds") or {}).items()
                     if key.casefold() == "tvdb"), "")
        if not str(tvdb).isdigit():
            continue
        if int(tvdb) not in series_gestionadas:
            continue
        biblioteca = jellyfin.json(f"/Shows/{serie['Id']}/Episodes", Fields="Path")["Items"]
        for item in biblioteca:
            fila = por_posicion.get((int(tvdb), item.get("ParentIndexNumber"), item.get("IndexNumber")))
            if fila and item.get("Path") and item.get("LocationType") != "Virtual":
                fila["has_file"] = True
                encontrados[item["Id"]] = (fila["id"], item.get("RunTimeTicks") or 0)
    return encontrados


def progreso_activo(jellyfin, indices):
    """Devuelve el progreso porcentual y la secuencia temporal de los invitados activos."""
    usuarios = {user["Id"] for user in jellyfin.json("/Users")
                if user["Policy"]["IsHidden"] and not user["Policy"]["IsAdministrator"]
                and not user["Policy"]["IsDisabled"]}
    events = []
    for activo in jellyfin.json("/Sessions"):
        user = activo.get("UserId")
        item = activo.get("NowPlayingItem") or {}
        entrada = indices.get(item.get("Id"))
        puesto = (activo.get("PlayState") or {}).get("PositionTicks")
        instante = activo.get("LastPlaybackCheckIn") or activo.get("LastActivityDate")
        if user not in usuarios or not entrada or puesto is None or not instante:
            continue
        episode_id, duracion = entrada
        duracion = item.get("RunTimeTicks") or duracion
        if duracion > 0:
            porcentaje = min(100, max(0, puesto * 100 // duracion))
            seq = int(datetime.fromisoformat(instante.replace("Z", "+00:00")).timestamp() * 1_000_000)
            events.append({"user": user, "episode_id": episode_id, "progress": porcentaje, "seq": seq})
    # Una sesión con el evento más reciente debe prevalecer si un invitado
    # tiene la misma serie abierta en varios dispositivos.
    return sorted(events, key=lambda event: event["seq"], reverse=True)


def paso(jellyfin, seerr, gestor, *, emisor=None):
    """Integra un corte de los tres servicios y devuelve la decisión persistida."""
    episodes = gestor.catalogo()
    approved = temporadas_aprobadas(seerr, {row["series"] for row in episodes})
    indices = episodios_de_jellyfin(jellyfin, episodes)
    events = progreso_activo(jellyfin, indices)
    result = coordinar(LOCAL / "coordinador.sqlite", episodes, approved, gestor.cola(), events, emisor or gestor)
    return {**result, "aprobaciones": approved,
            "progreso": [{"episodio": event["episode_id"], "porcentaje": event["progress"]} for event in events]}


def main():
    """Consulta servicios reales una vez o cada cuatro segundos hasta la parada."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seguir", action="store_true", help="consultar mientras se reproduce")
    args = parser.parse_args()
    exigir_laboratorio()
    creds = accounts()
    gestor = sonarr.conectar()
    with session("admin", creds["admin"], "h3-coordinador") as jellyfin:
        seerr, _ = admin_seerr(jellyfin, creds["admin"])
        anterior = None
        while True:
            resultado = paso(jellyfin, seerr, gestor)
            if resultado != anterior:
                print(json.dumps(resultado, ensure_ascii=False), flush=True)
            if not args.seguir:
                return
            anterior = resultado
            time.sleep(4)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
    except (OSError, RuntimeError) as error:
        sys.exit(f"H3: {error}")
