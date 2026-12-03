from __future__ import annotations

from datetime import time as dt_time
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = str(ROOT / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

import config as config_mod  # noqa: E402
from config import ConfigManager, get_default_checklist, is_within_active_hours  # noqa: E402
from monitor import ProcessMonitor  # noqa: E402
import startup as startup_mod  # noqa: E402
import theme as theme_mod  # noqa: E402


class TestConfigAndSchedule(unittest.TestCase):
    def test_default_checklist_by_language(self) -> None:
        self.assertIn("No urgent work or tasks piling up", get_default_checklist("en"))
        self.assertIn("Sudah tidak ada kerjaan mendesak yang numpuk", get_default_checklist("id"))
        self.assertEqual(get_default_checklist("unknown"), get_default_checklist("id"))

    def test_config_save_load_and_corrupted_recovery(self) -> None:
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

                reloaded = ConfigManager()
                self.assertEqual(reloaded.language, "en")
                self.assertEqual(reloaded.get_checklist_for_app(app_global), ["Wash dishes", "Finish work"])
                self.assertEqual(reloaded.get_checklist_for_app(app_custom), ["Backup saves"])
                self.assertFalse((Path(tmp) / "config.json.tmp").exists())

                # Corrupted JSON should fall back to defaults without crashing
                cfg_path.write_text("{broken json", encoding="utf-8")
                recovered = ConfigManager()
                self.assertIsNone(recovered.language)
                self.assertEqual(recovered.apps, [])

    def test_active_hours_schedule_edge_cases(self) -> None:
        # Disabled schedule is always active
        self.assertTrue(is_within_active_hours({"enabled": False, "start": "08:00", "end": "21:00"}, dt_time(23, 0)))

        # Equal start and end means always active
        self.assertTrue(is_within_active_hours({"enabled": True, "start": "09:00", "end": "09:00"}, dt_time(12, 0)))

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

    def test_cross_platform_base_dir_when_frozen(self) -> None:
        with patch.object(sys, "frozen", True, create=True):
            with patch.object(sys, "platform", "darwin"):
                self.assertTrue(str(config_mod.get_base_dir()).endswith(str(Path("Application Support") / "JedaGate")))

            with patch.object(sys, "platform", "linux"), patch.dict(os.environ, {"XDG_CONFIG_HOME": "/tmp/xdg"}):
                self.assertEqual(config_mod.get_base_dir(), Path("/tmp/xdg/JedaGate"))


class TestCrossPlatformMonitor(unittest.TestCase):
    def test_match_target_windows_linux_macos(self) -> None:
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
                    {"name": "steam", "path": "", "enabled": True, "mode": "global", "checklist": []},
                    {
                        "name": "Steam.app",
                        "path": "/Applications/Steam.app",
                        "enabled": True,
                        "mode": "global",
                        "checklist": [],
                    },
                    {"name": "disabled.exe", "path": "", "enabled": False, "mode": "global", "checklist": []},
                ]
                monitor = ProcessMonitor(cfg)

                # Windows case-insensitive name & full path
                self.assertIsNotNone(monitor._match_target("skyrimse.exe", r"C:\any\SkyrimSE.exe"))
                self.assertIsNotNone(
                    monitor._match_target("helldivers2.exe", r"d:\games\helldivers2\helldivers2.exe")
                )
                # Linux binary without extension
                self.assertIsNotNone(monitor._match_target("steam", "/usr/bin/steam"))
                # macOS .app bundle matching binary inside Contents/MacOS/
                self.assertIsNotNone(
                    monitor._match_target("steam_osx", "/Applications/Steam.app/Contents/MacOS/steam_osx")
                )
                # Disabled and unlisted apps must not match
                self.assertIsNone(monitor._match_target("disabled.exe", r"C:\disabled.exe"))
                self.assertIsNone(monitor._match_target("notepad.exe", r"C:\Windows\notepad.exe"))

    def test_relaunch_per_platform(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            with patch("config.get_config_path", return_value=cfg_path):
                monitor = ProcessMonitor(ConfigManager())
                fake_proc = MagicMock(pid=9999)

                with patch("monitor.subprocess.Popen", return_value=fake_proc) as mock_popen:
                    with patch.object(sys, "platform", "darwin"):
                        monitor.relaunch(
                            "/Applications/Steam.app/Contents/MacOS/steam_osx",
                            ["/Applications/Steam.app/Contents/MacOS/steam_osx"],
                            tmp,
                        )
                        mock_popen.assert_called_with(["open", "-a", "/Applications/Steam.app"], start_new_session=True)

                with patch("monitor.subprocess.Popen", return_value=fake_proc) as mock_popen:
                    with patch.object(sys, "platform", "linux"):
                        monitor.relaunch("/usr/bin/steam", ["/usr/bin/steam"], tmp)
                        mock_popen.assert_called_with(["/usr/bin/steam"], cwd=tmp, start_new_session=True)


class TestCrossPlatformStartupAndTheme(unittest.TestCase):
    def test_linux_startup_desktop_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(sys, "platform", "linux"), patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp}):
                startup_mod.set_run_on_startup(True)
                desktop = Path(tmp) / "autostart" / "jedagate.desktop"
                self.assertTrue(desktop.exists())
                self.assertIn("--minimized", desktop.read_text(encoding="utf-8"))

                startup_mod.set_run_on_startup(False)
                self.assertFalse(desktop.exists())

    def test_macos_startup_plist_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plist_path = Path(tmp) / "com.jedagate.app.plist"
            with patch.object(sys, "platform", "darwin"), patch(
                "startup._get_macos_plist_path", return_value=plist_path
            ):
                startup_mod.set_run_on_startup(True)
                self.assertTrue(plist_path.exists())
                self.assertIn("--minimized", plist_path.read_text(encoding="utf-8"))

                startup_mod.set_run_on_startup(False)
                self.assertFalse(plist_path.exists())

    def test_theme_resolution(self) -> None:
        self.assertEqual(theme_mod.resolve_theme("dark"), "dark")
        self.assertEqual(theme_mod.resolve_theme("light"), "light")
        with patch("theme._is_system_dark_mode", return_value=True):
            self.assertEqual(theme_mod.resolve_theme("system"), "dark")
        with patch("theme._is_system_dark_mode", return_value=False):
            self.assertEqual(theme_mod.resolve_theme("system"), "light")


if __name__ == "__main__":
    unittest.main()
