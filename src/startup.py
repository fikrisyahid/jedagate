from __future__ import annotations

import os
import shlex
import sys
from pathlib import Path

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "JedaGate"
MACOS_PLIST_LABEL = "com.jedagate.app"


def _get_startup_args() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--minimized"]
    main_py = str(Path(__file__).resolve().parent / "main.py")
    return [sys.executable, main_py, "--minimized"]


def _set_windows_startup(enabled: bool) -> None:
    import winreg

    cmd = " ".join(f'"{arg}"' if " " in arg else arg for arg in _get_startup_args())
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            RUN_KEY_PATH,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enabled:
                winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, APP_REG_NAME)
                except FileNotFoundError:
                    pass
    except OSError:
        pass


def _get_linux_desktop_path() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "autostart" / "jedagate.desktop"


def _set_linux_startup(enabled: bool) -> None:
    desktop_path = _get_linux_desktop_path()
    try:
        if enabled:
            desktop_path.parent.mkdir(parents=True, exist_ok=True)
            exec_cmd = " ".join(shlex.quote(arg) for arg in _get_startup_args())
            content = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=JedaGate\n"
                f"Exec={exec_cmd}\n"
                "X-GNOME-Autostart-enabled=true\n"
            )
            desktop_path.write_text(content, encoding="utf-8")
        else:
            desktop_path.unlink(missing_ok=True)
    except OSError:
        pass


def _get_macos_plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{MACOS_PLIST_LABEL}.plist"


def _set_macos_startup(enabled: bool) -> None:
    plist_path = _get_macos_plist_path()
    try:
        if enabled:
            plist_path.parent.mkdir(parents=True, exist_ok=True)
            args_xml = "\n".join(f"        <string>{arg}</string>" for arg in _get_startup_args())
            content = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                '<plist version="1.0">\n'
                "<dict>\n"
                "    <key>Label</key>\n"
                f"    <string>{MACOS_PLIST_LABEL}</string>\n"
                "    <key>ProgramArguments</key>\n"
                "    <array>\n"
                f"{args_xml}\n"
                "    </array>\n"
                "    <key>RunAtLoad</key>\n"
                "    <true/>\n"
                "</dict>\n"
                "</plist>\n"
            )
            plist_path.write_text(content, encoding="utf-8")
        else:
            plist_path.unlink(missing_ok=True)
    except OSError:
        pass


def set_run_on_startup(enabled: bool) -> None:
    if sys.platform == "win32":
        _set_windows_startup(enabled)
    elif sys.platform == "darwin":
        _set_macos_startup(enabled)
    else:
        _set_linux_startup(enabled)
