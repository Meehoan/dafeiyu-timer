"""Persist and defensively recover the small local settings payload."""

import json
import os
from datetime import date
from pathlib import Path

from pets import PET_ROOT


DEFAULT_SETTINGS = {
    "focus_minutes": 25,
    "break_minutes": 5,
    "muted": False,
    "walk_on_break": True,
    "pet": "dafeiyu",
    "x": None,
    "y": None,
    "stats_date": None,
    "today_sessions": 0,
    "today_focus_minutes": 0,
    "all_time_sessions": 0,
    "all_time_focus_minutes": 0,
}


def settings_path():
    """Return the per-user settings location, never a path beside the app."""
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DaFeiYuTimer" / "settings.json"


def _valid_minutes(value):
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 180


def _valid_pet(value):
    return (
        isinstance(value, str)
        and Path(value).name == value
        and (PET_ROOT / value).is_dir()
    )


def _valid_position(value):
    return value is None or (isinstance(value, int) and not isinstance(value, bool))


def _valid_date(value):
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _valid_stat(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _today(value=None):
    return date.today().isoformat() if value is None else value


def focus_stats(settings, today=None):
    """Return today and all-time focus totals without mutating settings."""
    all_time = settings["all_time_sessions"], settings["all_time_focus_minutes"]
    if settings["stats_date"] != _today(today):
        return 0, 0, *all_time
    return settings["today_sessions"], settings["today_focus_minutes"], *all_time


def record_focus_completion(settings, minutes, today=None):
    """Record one completed focus session in the supplied settings mapping."""
    today = _today(today)
    if settings["stats_date"] != today:
        settings["stats_date"] = today
        settings["today_sessions"] = 0
        settings["today_focus_minutes"] = 0
    settings["today_sessions"] += 1
    settings["today_focus_minutes"] += minutes
    settings["all_time_sessions"] += 1
    settings["all_time_focus_minutes"] += minutes


def load_settings(path=None):
    """Load validated settings; malformed or unsupported values use defaults."""
    path = Path(path or settings_path())
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError):
        return DEFAULT_SETTINGS.copy()
    if not isinstance(saved, dict):
        return DEFAULT_SETTINGS.copy()
    values = DEFAULT_SETTINGS.copy()
    if _valid_minutes(saved.get("focus_minutes")):
        values["focus_minutes"] = saved["focus_minutes"]
    if _valid_minutes(saved.get("break_minutes")):
        values["break_minutes"] = saved["break_minutes"]
    if isinstance(saved.get("muted"), bool):
        values["muted"] = saved["muted"]
    if isinstance(saved.get("walk_on_break"), bool):
        values["walk_on_break"] = saved["walk_on_break"]
    if _valid_pet(saved.get("pet")):
        values["pet"] = saved["pet"]
    for key in ("x", "y"):
        if _valid_position(saved.get(key)):
            values[key] = saved.get(key)
    if _valid_date(saved.get("stats_date")):
        values["stats_date"] = saved["stats_date"]
    for key in (
        "today_sessions",
        "today_focus_minutes",
        "all_time_sessions",
        "all_time_focus_minutes",
    ):
        if _valid_stat(saved.get(key)):
            values[key] = saved[key]
    return values


def save_settings(settings, path=None):
    """Write the supplied settings mapping to the user settings location."""
    path = Path(path or settings_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2), encoding="utf-8")
