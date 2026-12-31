"""Cross-platform configuration loader/saver (Linux XDG & Windows APPDATA)."""

import json
import os
from pathlib import Path


def get_config_path(app_name):
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / app_name / "config.json"


def load_config(app_name, defaults):
    cfg = dict(defaults)
    path = get_config_path(app_name)
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            cfg.update(data)
    return cfg, path


def save_config(path, cfg):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
