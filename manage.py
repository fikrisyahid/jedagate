from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC_DIR = ROOT / "src"
MAIN_PY = SRC_DIR / "main.py"
ASSETS_DIR = ROOT / "assets"
ICON_ICO = ASSETS_DIR / "icon.ico"
ISS_SCRIPT = ROOT / "installer" / "jedagate.iss"


def run_dev() -> int:
    cmd = [sys.executable, str(MAIN_PY)]
    return subprocess.call(cmd, cwd=ROOT)


def find_iscc() -> str | None:
    found = shutil.which("ISCC") or shutil.which("iscc")
    if found:
        return found
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        Path(local_app_data) / "Programs" / "Inno Setup 6" / "ISCC.exe" if local_app_data else None,
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
    ]
    for candidate in candidates:
        if candidate and candidate.exists():
            return str(candidate)
    return None


def try_install_inno_setup() -> bool:
    winget = shutil.which("winget")
    if not winget:
        print("[build] winget not found; skipping automatic Inno Setup installation.")
        return False

    print("[build] Inno Setup not found. Attempting automatic installation via winget...")
    cmd = [
        winget,
        "install",
        "--id",
        "JRSoftware.InnoSetup",
        "-e",
        "--accept-package-agreements",
        "--accept-source-agreements",
    ]
    code = subprocess.call(cmd, cwd=ROOT)
    return code == 0


def cleanup_build_artifacts() -> None:
    build_dir = ROOT / "build"
    spec_file = ROOT / "JedaGate.spec"
    if build_dir.exists():
        shutil.rmtree(build_dir, ignore_errors=True)
    if spec_file.exists():
        spec_file.unlink(missing_ok=True)


def run_build() -> int:
    pyinstaller_cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        "JedaGate",
        "--icon",
        str(ICON_ICO),
        "--add-data",
        f"{ASSETS_DIR};assets",
        "--paths",
        str(SRC_DIR),
        str(MAIN_PY),
    ]
    print("[build] Running PyInstaller...")
    try:
        code = subprocess.call(pyinstaller_cmd, cwd=ROOT)
    finally:
        cleanup_build_artifacts()

    if code != 0:
        return code

    iscc = find_iscc()
    if not iscc:
        if try_install_inno_setup():
            iscc = find_iscc()

    if not iscc:
        print(
            "\n[build] Failed to install or locate Inno Setup (offline or terminal restart required)."
        )
        print("[build] Falling back to PyInstaller output only: dist/JedaGate/JedaGate.exe")
        return 0

    print(f"[build] Running Inno Setup ({iscc})...")
    code = subprocess.call([iscc, str(ISS_SCRIPT)], cwd=ROOT)
    if code == 0:
        print("\n[build] Done! Installer created at: dist/JedaGate-Setup.exe")
    else:
        print("\n[build] Inno Setup failed. PyInstaller output is still available at: dist/JedaGate/JedaGate.exe")
    return code


def main() -> int:
    parser = argparse.ArgumentParser(description="JedaGate project wrapper")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dev", action="store_true", help="Run the application in development mode")
    group.add_argument("--build", action="store_true", help="Build .exe and Windows installer into dist/")
    args = parser.parse_args()

    if args.dev:
        return run_dev()
    if args.build:
        return run_build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
