"""Simula la precarga de episodios y conserva el resultado en SQLite."""

import argparse
import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path


WINDOW_SIZE = 3
PROGRESS_THRESHOLD = 10


def validated_catalog(scenario):
    episodes = {}
    positions = set()
    for episode in scenario["episodes"]:
        episode_id = episode["id"]
        position = (episode["series"], episode["season"], episode["number"])
        if episode_id in episodes:
            raise ValueError(f"El ID de episodio {episode_id} aparece más de una vez")
        if position in positions:
            raise ValueError(f"La posición {position} aparece más de una vez en el catálogo")
        if type(episode["aired"]) is not bool or type(episode["has_file"]) is not bool:
            raise ValueError(f"El episodio {episode_id} debe usar booleanos en aired y has_file")
        episodes[episode_id] = episode
        positions.add(position)

    for event in scenario["events"]:
        if type(event["seq"]) is not int:
            raise ValueError("La secuencia del evento debe ser un entero")
        progress = event["progress"]
        if type(progress) is not int or not 0 <= progress <= 100:
            raise ValueError("El progreso debe ser un entero entre 0 y 100")
    return episodes


def create_tables(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS playback (
            viewer TEXT NOT NULL,
            series TEXT NOT NULL,
            last_seq INTEGER NOT NULL,
            anchor_episode_id INTEGER,
            PRIMARY KEY (viewer, series)
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            release_id TEXT NOT NULL PRIMARY KEY,
            status TEXT NOT NULL CHECK (status IN ('simulated', 'uncertain'))
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS ordered_episodes (
            episode_id INTEGER PRIMARY KEY,
            release_id TEXT NOT NULL REFERENCES orders (release_id),
            observed INTEGER NOT NULL DEFAULT 0
        )
    """)


def record_progress(db, events, episodes):
    for event in events:
        episode = episodes.get(event["episode_id"])
        if episode is None:
            continue

        anchor = episode["id"] if event["progress"] >= PROGRESS_THRESHOLD else None
        db.execute("""
            INSERT INTO playback (viewer, series, last_seq, anchor_episode_id)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (viewer, series) DO UPDATE SET
                last_seq = excluded.last_seq,
                anchor_episode_id = COALESCE(excluded.anchor_episode_id, playback.anchor_episode_id)
            WHERE excluded.last_seq > playback.last_seq
        """, (event["user"], episode["series"], event["seq"], anchor))


def next_episode_ids(db, episodes):
    by_series = defaultdict(list)
    positions = {}
    ordered_catalog = sorted(episodes.values(), key=lambda ep: (ep["season"], ep["number"]))
    for episode in ordered_catalog:
        episode_ids = by_series[episode["series"]]
        positions[episode["id"]] = len(episode_ids)
        episode_ids.append(episode["id"])

    wanted = set()
    for series, anchor in db.execute("SELECT series, anchor_episode_id FROM playback"):
        if anchor in positions and episodes[anchor]["series"] == series:
            first = positions[anchor] + 1
            wanted.update(by_series[series][first:first + WINDOW_SIZE])
    return wanted


def order_releases(db, releases, pending, simulated_uncertainties):
    existing_releases = {release_id for (release_id,) in db.execute("SELECT release_id FROM orders")}
    new_orders = []
    for release in releases:
        release_id = release["id"]
        coverage = set(release["episode_ids"] or [])
        if release_id in existing_releases or not coverage or not coverage.issubset(pending):
            continue

        status = "uncertain" if release_id in simulated_uncertainties else "simulated"
        episode_ids = sorted(coverage)
        db.execute("INSERT INTO orders (release_id, status) VALUES (?, ?)", (release_id, status))
        db.executemany(
            "INSERT INTO ordered_episodes (episode_id, release_id) VALUES (?, ?)",
            ((episode_id, release_id) for episode_id in episode_ids),
        )
        existing_releases.add(release_id)
        pending.difference_update(coverage)
        new_orders.append({"release": release_id, "episode_ids": episode_ids, "status": status})
    return new_orders


def simulate(db, scenario, episodes):
    """Combina las ventanas guardadas con el catálogo, las aprobaciones y la cola recibidos."""
    # Una transacción de escritura abarca el cálculo y el registro de las órdenes.
    db.execute("BEGIN IMMEDIATE")
    create_tables(db)
    record_progress(db, scenario["events"], episodes)

    approved = {(row["series"], row["season"]) for row in scenario["approved"]}
    available = set(scenario["queued"])
    available.update(episode_id for episode_id, episode in episodes.items() if episode["has_file"])
    db.executemany(
        "UPDATE ordered_episodes SET observed = 1 WHERE episode_id = ? AND observed = 0",
        ((episode_id,) for episode_id in available),
    )
    # Las órdenes emitidas conservan su reserva, aunque la siguiente instantánea
    # omita de la cola y la biblioteca episodios observados previamente.
    already_ordered = {
        episode_id for (episode_id,) in db.execute("SELECT episode_id FROM ordered_episodes")
    }
    pending = {
        episode_id for episode_id in next_episode_ids(db, episodes) - available - already_ordered
        if episodes[episode_id]["aired"]
        and (episodes[episode_id]["series"], episodes[episode_id]["season"]) in approved
    }
    orders = order_releases(db, scenario["releases"], pending, set(scenario.get("simulate_uncertain", [])))
    uncertain = [episode_id for (episode_id,) in db.execute("""
        SELECT e.episode_id FROM ordered_episodes AS e
        JOIN orders AS o ON e.release_id = o.release_id
        WHERE o.status = 'uncertain' AND e.observed = 0
        ORDER BY e.episode_id
    """)]
    return {"orders": orders, "pending": sorted(pending), "uncertain": uncertain}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path, help="Archivo JSON con el escenario de ensayo")
    parser.add_argument("--db", required=True, type=Path, help="Archivo SQLite del laboratorio")
    args = parser.parse_args()

    try:
        with args.scenario.open(encoding="utf-8") as source:
            scenario = json.load(source)
        episodes = validated_catalog(scenario)
        with closing(sqlite3.connect(args.db, timeout=30)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                result = simulate(db, scenario, episodes)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        parser.exit(1, f"No se pudo completar la simulación ({error}).\n")

    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
