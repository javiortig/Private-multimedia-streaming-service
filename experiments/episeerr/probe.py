# /// script
# requires-python = ">=3.9"
# dependencies = ["Flask==3.1.2"]
# ///
"""Ensaya el webhook de Jellyfin y la selección de comandos de Episeerr v4.1.2.

Recibe la ruta de un clon local de Episeerr con la revisión de ensayo.
Ejecuta sus funciones con un cliente Flask de prueba y un doble de Sonarr
en memoria. Muestra los comandos de búsqueda, las lecturas de cola y las
discrepancias con la política de precarga.
"""

import argparse
import ast
import logging
import subprocess
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit

from flask import Blueprint, Flask, jsonify, request

REVISION = "c3dee3ad985331adbf4ef559591d753a24b722ee"
RULE = {"get_type": "episodes", "get_count": 3, "action_option": "search", "keep_type": "all"}
WEBHOOK = "/api/integration/jellyfin/webhook"


def load_functions(checkout, path, names, dependencies, class_name=None):
    """Carga funciones de Episeerr sin inicializar sus servicios.

    Lee ``path`` en la revisión fijada del clon Git ``checkout``. Extrae
    con el AST las funciones de ``names`` del módulo o de ``class_name`` y
    devuelve el espacio de nombres donde las define con ``dependencies``
    como globales. Lanza ``ValueError`` si falta alguna función pedida.
    """
    source = subprocess.check_output(["git", "-C", checkout, "show", f"{REVISION}:{path}"], text=True)
    tree = ast.parse(source, filename=path)
    if class_name:
        tree = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name)
    selected = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    if {node.name for node in selected} != set(names):
        raise ValueError(f"Funciones ausentes en {path}")
    namespace = {"__name__": __name__, "logger": logging.getLogger("probe"), **dependencies}
    exec(compile(ast.Module(body=selected, type_ignores=[]), path, "exec"), namespace)
    return namespace


class SonarrFixture:
    """Simula el catálogo, la cola y la recepción de comandos de Sonarr en memoria."""

    def __init__(self):
        """Prepara dos temporadas, el 105 en cola y el registro de comandos."""
        self.episodes = [
            {"id": 100 * season + number, "episodeNumber": number, "seasonNumber": season,
             "hasFile": season == 1 and number in (1, 2, 4, 8), "monitored": season == 1}
            for season in (1, 2) for number in range(1, 9)
        ]
        self.queue = {105}
        self.queue_reads = 0
        self.commands = []

    def get(self, url, *, headers, params=None, timeout=None):
        """Devuelve una respuesta simulada con la cola o los episodios solicitados.

        Interpreta ``url`` y filtra episodios por los IDs de ``params`` o por
        la temporada de la consulta. Contabiliza cada lectura de la cola.
        Acepta ``headers`` y ``timeout`` para mantener la interfaz HTTP y
        falla si la ruta solicitada es ajena a estos dos recursos.
        """
        target = urlsplit(url)
        if target.path == "/api/v3/queue":
            self.queue_reads += 1
            rows = [{"episodeId": episode_id} for episode_id in sorted(self.queue)]
            return Mock(ok=True, **{"json.return_value": {"records": rows, "totalRecords": len(rows)}})
        assert target.path == "/api/v3/episode", url
        query = parse_qs(target.query)
        rows = self.episodes
        if params:
            rows = [ep for ep in rows if ep["id"] in params["episodeIds"]]
        elif "seasonNumber" in query:
            season = int(query["seasonNumber"][0])
            rows = [ep for ep in rows if ep["seasonNumber"] == season]
        return Mock(ok=True, **{"json.return_value": rows})

    def put(self, url, *, headers, json):
        """Aplica el seguimiento de episodios y devuelve una respuesta exitosa simulada.

        Comprueba en ``url`` la ruta de seguimiento y aplica a los IDs de
        ``json`` el valor de ``monitored``. Acepta ``headers`` para mantener
        la interfaz HTTP.
        """
        assert urlsplit(url).path == "/api/v3/episode/monitor", url
        for episode in self.episodes:
            if episode["id"] in json["episodeIds"]:
                episode["monitored"] = json["monitored"]
        return Mock(ok=True)

    def post(self, url, *, headers, json):
        """Registra el comando y devuelve una respuesta exitosa simulada.

        Comprueba en ``url`` la ruta de comandos y guarda ``json`` para
        que el ensayo pueda inspeccionarlo. Acepta ``headers`` para mantener
        la interfaz HTTP.
        """
        assert urlsplit(url).path == "/api/v3/command", url
        self.commands.append(json)
        return Mock(ok=True)


def main():
    """Reproduce los casos de Jellyfin con las funciones de la revisión fijada.

    Lee la ruta del clon de Episeerr de la línea de comandos. Inyecta el
    catálogo en memoria y usa el cliente de prueba de Flask para comparar
    las búsquedas de dos espectadores, el filtro de usuario y el salto de
    temporada. Imprime los resultados y falla si cambia la conducta ensayada.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", help="clon de Vansmak/episeerr que contiene v4.1.2")
    checkout = parser.parse_args().checkout
    sonarr = SonarrFixture()
    media = load_functions(checkout, "media_processor.py", [
        "get_episode_tracking_key", "process_episodes_for_webhook", "fetch_all_episodes",
        "fetch_next_episodes_dropdown", "get_episode_details", "monitor_or_search_episodes",
        "monitor_episodes", "trigger_episode_search_in_sonarr", "fetch_episodes_by_ids",
        "episodes_needing_search", "find_episodes_leaving_keep_block",
    ], {"http": sonarr, "SONARR_URL": "http://sonarr.invalid", "SONARR_API_KEY": "fixture",
        "update_activity_date": Mock()})
    config = {"method": "progress", "user_id": "", "trigger_min": 50, "trigger_max": 55}
    jellyfin = load_functions(checkout, "integrations/jellyfin.py", ["create_blueprint", "check_user"], {
        "Blueprint": Blueprint, "request": request, "jsonify": jsonify, "processed_jellyfin_episodes": set(),
        "get_episode_tracking_key": media["get_episode_tracking_key"],
    }, class_name="JellyfinIntegration")

    # La sonda sustituye el subproceso por una llamada con serie y regla fijas.
    # Se omite el título para desactivar las salidas de actividad y notificaciones.
    def process_episode(info):
        """Procesa la temporada y el episodio de ``info`` con la regla de ensayo.

        Exige que el nombre de la serie en ``info`` coincida con el caso y
        devuelve ``True`` tras llamar a la función original dentro del proceso.
        """
        assert info["series_name"] == "Serie de prueba"
        media["process_episodes_for_webhook"](1, info["season_number"], info["episode_number"], RULE)
        return True

    integration = SimpleNamespace(get_config=lambda: config, process_episode=process_episode)
    integration.check_user = lambda user: jellyfin["check_user"](integration, user)
    app = Flask(__name__)
    app.register_blueprint(jellyfin["create_blueprint"](integration))
    client = app.test_client()

    def playback(user, episode, ticks=52):
        """Inyecta un evento de progreso por el webhook de prueba.

        Usa ``user`` para identificar la sesión y ``episode`` para el
        capítulo de la primera temporada. Con duración fija de 100 ticks,
        ``ticks`` equivale al porcentaje de progreso. Exige una respuesta
        exitosa y devuelve su mensaje si está presente.
        """
        response = client.post(WEBHOOK, json={
            "NotificationType": "PlaybackProgress", "ItemType": "Episode", "SeriesName": "Serie de prueba",
            "SeasonNumber": 1, "EpisodeNumber": episode, "SessionId": f"sesion-{user}",
            "NotificationUsername": user, "PlaybackPositionTicks": ticks, "RunTimeTicks": 100,
        })
        assert response.status_code == 200 and response.json["status"] == "success", response.data
        return response.json.get("message")

    playback("Ana", 2, ticks=12)
    assert not sonarr.commands
    playback("Ana", 2)
    assert playback("Ana", 2) == "Already processed"
    playback("Luis", 4)
    assert [cmd["name"] for cmd in sonarr.commands] == ["EpisodeSearch", "EpisodeSearch"]
    captured = [cmd["episodeIds"] for cmd in sonarr.commands]
    assert captured == [[103, 105], [105, 106, 107]]
    expected = {103, 106, 107}
    observed = set().union(*captured)
    assert observed - expected == sonarr.queue and not expected - observed
    assert sonarr.queue_reads == 0
    print("Ana E2 y Luis E4 al 52%: dos EpisodeSearch", captured)
    print("Ana al 12% y repetición al 52%: cero comandos adicionales")
    print("Pedidos nuevos esperados:", sorted(expected), "| búsquedas que sobran: E5 dos veces (ya en cola)")
    print("Lecturas de la cola:", sonarr.queue_reads)

    config["user_id"] = "Ana"
    assert playback("Luis", 8) == "User not configured" and len(sonarr.commands) == 2
    playback("Ana", 8)
    assert sonarr.commands[2:] == [{"name": "EpisodeSearch", "episodeIds": [201, 202, 203]}]
    print("Filtro Ana: Luis excluido. Ana en el final de T1: búsqueda de T2E1–E3")
    print("Caracterización verificada. La configuración ensayada incumple el criterio de precarga.")


if __name__ == "__main__":
    main()
