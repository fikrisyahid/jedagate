from __future__ import annotations

from datetime import time as dt_time
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = str(ROOT / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from config import ConfigManager, get_default_checklist, is_within_active_hours  # noqa: E402
from monitor import ProcessMonitor  # noqa: E402


class TestCoreLogic(unittest.TestCase):
    def test_default_checklist_by_language(self) -> None:
        self.assertIn("No urgent work or tasks piling up", get_default_checklist("en"))
        self.assertIn("Sudah tidak ada kerjaan mendesak yang numpuk", get_default_checklist("id"))
        self.assertEqual(get_default_checklist("unknown"), get_default_checklist("id"))

    def test_config_save_load_and_checklist_modes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            with patch("config.get_config_path", return_value=cfg_path):
                cfg = ConfigManager()
                cfg.language = "en"
                cfg.global_checklist = ["Wash dishes", "Finish work"]

                app_global = {"name": "game.exe", "path": "", "enabled": True, "mode": "global", "checklist": []}
                app_custom = {
                    "name": "skyrim.exe",
                    "path": "",
                    "enabled": True,
                    "mode": "custom",
                    "checklist": ["Backup saves"],
                }
                cfg.apps = [app_global, app_custom]

                # Reload from disk to verify atomic persistence
                reloaded = ConfigManager()
                self.assertEqual(reloaded.language, "en")
                self.assertEqual(reloaded.get_checklist_for_app(app_global), ["Wash dishes", "Finish work"])
                self.assertEqual(reloaded.get_checklist_for_app(app_custom), ["Backup saves"])
                self.assertFalse((Path(tmp) / "config.json.tmp").exists())

    def test_monitor_match_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            with patch("config.get_config_path", return_value=cfg_path):
                cfg = ConfigManager()
                cfg.apps = [
                    {"name": "SkyrimSE.exe", "path": "", "enabled": True, "mode": "global", "checklist": []},
                    {
                        "name": "helldivers2.exe",
                        "path": r"D:\Games\Helldivers2\helldivers2.exe",
                        "enabled": True,
                        "mode": "global",
                        "checklist": [],
                    },
                    {"name": "disabled.exe", "path": "", "enabled": False, "mode": "global", "checklist": []},
                ]
                monitor = ProcessMonitor(cfg)

                # Case-insensitive match by name
                self.assertIsNotNone(monitor._match_target("skyrimse.exe", r"C:\any\SkyrimSE.exe"))
                # Match by full path
                self.assertIsNotNone(
                    monitor._match_target("helldivers2.exe", r"d:\games\helldivers2\helldivers2.exe")
                )
                # Disabled app must not match
                self.assertIsNone(monitor._match_target("disabled.exe", r"C:\disabled.exe"))
                # Unlisted app must not match
                self.assertIsNone(monitor._match_target("notepad.exe", r"C:\Windows\notepad.exe"))

    def test_active_hours_schedule(self) -> None:
        # Disabled schedule is always active
        self.assertTrue(is_within_active_hours({"enabled": False, "start": "08:00", "end": "21:00"}, dt_time(23, 0)))

        # Daytime window 08:00 - 21:00
        day = {"enabled": True, "start": "08:00", "end": "21:00"}
        self.assertTrue(is_within_active_hours(day, dt_time(8, 0)))
        self.assertTrue(is_within_active_hours(day, dt_time(15, 30)))
        self.assertFalse(is_within_active_hours(day, dt_time(21, 0)))
        self.assertFalse(is_within_active_hours(day, dt_time(22, 30)))

        # Overnight window 22:00 - 06:00
        night = {"enabled": True, "start": "22:00", "end": "06:00"}
        self.assertTrue(is_within_active_hours(night, dt_time(23, 0)))
        self.assertTrue(is_within_active_hours(night, dt_time(3, 0)))
        self.assertFalse(is_within_active_hours(night, dt_time(12, 0)))

        # Per-app override vs global
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            with patch("config.get_config_path", return_value=cfg_path):
                cfg = ConfigManager()
                cfg.active_hours = {"enabled": True, "start": "08:00", "end": "21:00"}
                app_global = {"name": "a.exe", "schedule_mode": "global"}
                app_custom = {
                    "name": "b.exe",
                    "schedule_mode": "custom",
                    "active_hours": {"enabled": True, "start": "08:00", "end": "18:00"},
                }
                self.assertTrue(cfg.is_app_monitored_now(app_global, dt_time(20, 0)))
                self.assertFalse(cfg.is_app_monitored_now(app_custom, dt_time(20, 0)))


if __name__ == "__main__":
    unittest.main()
