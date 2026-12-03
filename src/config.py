from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

DEFAULT_CHECKLISTS: dict[str, list[str]] = {
    "id": [
        "Sudah tidak ada kerjaan mendesak yang numpuk",
        "Sudah mandi / beres-beres",
    ],
    "en": [
        "No urgent work or tasks piling up",
        "Already showered / tidied up",
    ],
}

DEFAULT_CONFIG: dict[str, Any] = {
    "language": None,  # "id" or "en"; None triggers first-run prompt
    "theme": "system",  # "light", "dark", "system"
    "run_on_startup": False,
    "global_checklist": [],
    "apps": [],
    # Each app entry:
    # {
    #   "name": "game.exe",
    #   "path": "C:/path/to/game.exe",  # optional, empty means match by exe name
    #   "enabled": True,
    #   "mode": "global",  # "global" or "custom"
    #   "checklist": []    # used when mode == "custom"
    # }
}


def get_default_checklist(lang: str) -> list[str]:
    return list(DEFAULT_CHECKLISTS.get(lang, DEFAULT_CHECKLISTS["id"]))


def get_base_dir() -> Path:
    """Return the directory where config.json lives (next to .exe when frozen, else project root)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_config_path() -> Path:
    return get_base_dir() / "config.json"


class ConfigManager:
    def __init__(self) -> None:
        self.path = get_config_path()
        self.data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return json.loads(json.dumps(DEFAULT_CONFIG))
        try:
            with self.path.open("r", encoding="utf-8") as f:
                loaded = json.load(f)
        except (OSError, json.JSONDecodeError):
            return json.loads(json.dumps(DEFAULT_CONFIG))

        merged = json.loads(json.dumps(DEFAULT_CONFIG))
        merged.update(loaded)
        return merged

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(".json.tmp")
        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, self.path)

    @property
    def language(self) -> str | None:
        return self.data.get("language")

    @language.setter
    def language(self, value: str) -> None:
        self.data["language"] = value
        self.save()

    @property
    def theme(self) -> str:
        return self.data.get("theme", "system")

    @theme.setter
    def theme(self, value: str) -> None:
        self.data["theme"] = value
        self.save()

    @property
    def run_on_startup(self) -> bool:
        return bool(self.data.get("run_on_startup", False))

    @run_on_startup.setter
    def run_on_startup(self, value: bool) -> None:
        self.data["run_on_startup"] = bool(value)
        self.save()

    @property
    def global_checklist(self) -> list[str]:
        return list(self.data.get("global_checklist", []))

    @global_checklist.setter
    def global_checklist(self, items: list[str]) -> None:
        self.data["global_checklist"] = [item.strip() for item in items if item.strip()]
        self.save()

    @property
    def apps(self) -> list[dict[str, Any]]:
        return list(self.data.get("apps", []))

    @apps.setter
    def apps(self, apps: list[dict[str, Any]]) -> None:
        self.data["apps"] = apps
        self.save()

    def get_checklist_for_app(self, app_entry: dict[str, Any]) -> list[str]:
        if app_entry.get("mode") == "custom":
            return list(app_entry.get("checklist", []))
        return self.global_checklist
