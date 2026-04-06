"""
Settings — persistent configuration including dark/light theme.

Settings are stored as a JSON file in the town directory at settings.json.
"""

import json
from pathlib import Path
from enum import Enum

SETTINGS_FILE = "settings.json"


class Theme(str, Enum):
    LIGHT = "light"
    DARK = "dark"


# ANSI color schemes per theme
THEMES = {
    Theme.LIGHT: {
        "header": "\033[34m",      # blue
        "success": "\033[32m",     # green
        "warning": "\033[33m",     # yellow
        "error": "\033[31m",       # red
        "muted": "\033[90m",       # gray
        "reset": "\033[0m",
    },
    Theme.DARK: {
        "header": "\033[96m",      # bright cyan
        "success": "\033[92m",     # bright green
        "warning": "\033[93m",     # bright yellow
        "error": "\033[91m",       # bright red
        "muted": "\033[37m",       # white
        "reset": "\033[0m",
    },
}

DEFAULT_SETTINGS = {"theme": Theme.LIGHT.value}


def _settings_path(town_dir: str) -> Path:
    return Path(town_dir) / SETTINGS_FILE


def load(town_dir: str) -> dict:
    p = _settings_path(town_dir)
    if p.exists():
        data = json.loads(p.read_text())
        return {**DEFAULT_SETTINGS, **data}
    return dict(DEFAULT_SETTINGS)


def save(town_dir: str, settings: dict):
    p = _settings_path(town_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(settings, indent=2) + "\n")


def get_theme(town_dir: str) -> Theme:
    return Theme(load(town_dir).get("theme", Theme.LIGHT.value))


def set_theme(town_dir: str, theme: Theme):
    s = load(town_dir)
    s["theme"] = theme.value
    save(town_dir, s)


def toggle_theme(town_dir: str) -> Theme:
    current = get_theme(town_dir)
    new = Theme.DARK if current == Theme.LIGHT else Theme.LIGHT
    set_theme(town_dir, new)
    return new


def colors(town_dir: str) -> dict:
    return THEMES[get_theme(town_dir)]
