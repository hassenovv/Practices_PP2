"""Saving and loading of settings.json and leaderboard.json (TSIS3)."""
import json
import os
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
LEADERBOARD_FILE = os.path.join(BASE_DIR, "leaderboard.json")

DEFAULT_SETTINGS = {
    "sound": True,
    "car_color": "blue",        # one of racer.CAR_COLORS
    "difficulty": "normal",     # easy / normal / hard
    "username": "",
}
CAR_COLOR_NAMES = ["blue", "red", "green", "yellow", "purple"]
DIFFICULTIES = ["easy", "normal", "hard"]


def _read_json(path, default):
    """Read a JSON file; return `default` if it is missing or broken."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_settings():
    """Load settings, filling in defaults for missing/invalid values."""
    data = _read_json(SETTINGS_FILE, {})
    settings = dict(DEFAULT_SETTINGS)
    if isinstance(data, dict):
        settings.update({k: v for k, v in data.items() if k in DEFAULT_SETTINGS})
    if settings["car_color"] not in CAR_COLOR_NAMES:
        settings["car_color"] = DEFAULT_SETTINGS["car_color"]
    if settings["difficulty"] not in DIFFICULTIES:
        settings["difficulty"] = DEFAULT_SETTINGS["difficulty"]
    settings["sound"] = bool(settings["sound"])
    return settings


def save_settings(settings):
    _write_json(SETTINGS_FILE, settings)


def load_leaderboard():
    """Return the saved scores (list of dicts), best first."""
    data = _read_json(LEADERBOARD_FILE, [])
    if not isinstance(data, list):
        return []
    return sorted(data, key=lambda e: e.get("score", 0), reverse=True)[:10]


def add_score(name, score, distance, coins):
    """Add one result and keep only the top 10. Returns the new list."""
    board = load_leaderboard()
    board.append({
        "name": name or "Player",
        "score": int(score),
        "distance": int(distance),
        "coins": int(coins),
        "date": time.strftime("%Y-%m-%d"),
    })
    board.sort(key=lambda e: e["score"], reverse=True)
    board = board[:10]
    _write_json(LEADERBOARD_FILE, board)
    return board
