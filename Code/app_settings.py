import json
from pathlib import Path

from Code.app_paths import APP_DIRECTORY


SETTINGS_PATH = APP_DIRECTORY / "settings.json"
SETTINGS_VERSION = 1
DEFAULT_SETTINGS = {
    "version": SETTINGS_VERSION,
    "dev_mode": False,
    "theme": "dark",
}
THEMES = ("dark", "steel")


def load_settings(path=SETTINGS_PATH):
    settings_path = Path(path)
    if not settings_path.exists():
        return DEFAULT_SETTINGS.copy()

    try:
        with settings_path.open("r", encoding="utf-8") as settings_file:
            data = json.load(settings_file)
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid settings file {settings_path}: {error}") from error

    if not isinstance(data, dict) or data.get("version") != SETTINGS_VERSION:
        raise ValueError(f"Unsupported settings format in {settings_path}.")
    if not isinstance(data.get("dev_mode"), bool):
        raise ValueError("The dev_mode setting must be true or false.")
    if data.get("theme") not in THEMES:
        raise ValueError(f"The theme must be one of: {', '.join(THEMES)}.")
    return {
        "version": SETTINGS_VERSION,
        "dev_mode": data["dev_mode"],
        "theme": data["theme"],
    }


def save_settings(settings, path=SETTINGS_PATH):
    if not isinstance(settings.get("dev_mode"), bool):
        raise ValueError("The dev_mode setting must be true or false.")
    theme = settings.get("theme")
    if theme not in THEMES:
        raise ValueError(f"The theme must be one of: {', '.join(THEMES)}.")

    settings_path = Path(path)
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = settings_path.with_suffix(settings_path.suffix + ".tmp")
    with temporary_path.open("w", encoding="utf-8") as settings_file:
        json.dump(
            {
                "version": SETTINGS_VERSION,
                "dev_mode": settings["dev_mode"],
                "theme": theme,
            },
            settings_file,
            ensure_ascii=False,
            indent=2,
        )
        settings_file.write("\n")
    temporary_path.replace(settings_path)
