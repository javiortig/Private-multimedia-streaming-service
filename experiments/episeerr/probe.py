# /// script
# requires-python = ">=3.9"
# dependencies = ["Flask==3.1.2"]
# ///
"""Exercise Episeerr v4.1.2's Jellyfin webhook and Sonarr command selection."""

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
    """Compile the original function bodies without starting Episeerr's background services."""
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
    def __init__(self):
        self.episodes = [
            {"id": 100 * season + number, "episodeNumber": number, "seasonNumber": season,
             "hasFile": season == 1 and number in (1, 2, 4, 8), "monitored": season == 1}
            for season in (1, 2) for number in range(1, 9)
        ]
        self.queue = {105}
        self.queue_reads = 0
        self.commands = []

    def get(self, url, *, headers, params=None, timeout=None):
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
        assert urlsplit(url).path == "/api/v3/episode/monitor", url
        for episode in self.episodes:
            if episode["id"] in json["episodeIds"]:
                episode["monitored"] = json["monitored"]
        return Mock(ok=True)

    def post(self, url, *, headers, json):
        assert urlsplit(url).path == "/api/v3/command", url
        self.commands.append(json)
        return Mock(ok=True)


def main():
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

    # Bridge the subprocess boundary with a known series id and rule. Supplying
    # no title disables activity/notification outputs after a successful search.
    def process_episode(info):
        assert info["series_name"] == "Serie de prueba"
        media["process_episodes_for_webhook"](1, info["season_number"], info["episode_number"], RULE)
        return True

    integration = SimpleNamespace(get_config=lambda: config, process_episode=process_episode)
    integration.check_user = lambda user: jellyfin["check_user"](integration, user)
    app = Flask(__name__)
    app.register_blueprint(jellyfin["create_blueprint"](integration))
    client = app.test_client()

    def playback(user, episode, ticks=52):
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
