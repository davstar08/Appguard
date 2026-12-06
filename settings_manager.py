"""User settings (settings.json). Currently just the colour theme."""

import storage


SETTINGS_FILE = storage.DATA_DIR / "settings.json"

VALID_THEMES = ("dark", "light")
DEFAULT_THEME = "dark"


def load_settings():

    settings = storage.load_json(SETTINGS_FILE, {})

    if settings.get("theme") not in VALID_THEMES:
        settings["theme"] = DEFAULT_THEME

    return settings


def save_settings(settings):
    storage.save_json(SETTINGS_FILE, settings)


def get_theme():
    return load_settings()["theme"]


def save_theme(theme):

    if theme not in VALID_THEMES:
        return

    settings = load_settings()
    settings["theme"] = theme

    save_settings(settings)
