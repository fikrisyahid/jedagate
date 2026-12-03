from __future__ import annotations

import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import psutil
from PySide6.QtCore import QThread, Signal

from config import ConfigManager


class ProcessMonitor(QThread):
    # Emits (app_entry, exe_path, cmdline, cwd)
    intercepted = Signal(dict, str, list, str)

    def __init__(self, config: ConfigManager, poll_interval: float = 0.4) -> None:
        super().__init__()
        self.config = config
        self.poll_interval = poll_interval
        self._running = True
        self._paused = False
        self._lock = threading.Lock()
        self._known_pids: set[int] = set()
        self._allowed_pids: set[int] = set()
        self._grace_exes: dict[str, float] = {}  # exe_name_lower -> expiry timestamp

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        self._snapshot_existing()
        self._paused = False

    @property
    def is_paused(self) -> bool:
        return self._paused

    def stop(self) -> None:
        self._running = False
        self.wait(2000)

    def _snapshot_existing(self) -> None:
        try:
            pids = set(psutil.pids())
        except Exception:
            pids = set()
        with self._lock:
            self._known_pids = pids

    def _match_target(self, proc_name: str, proc_exe: str) -> dict[str, Any] | None:
        name_lower = proc_name.lower()
        exe_lower = proc_exe.lower() if proc_exe else ""

        for app in self.config.apps:
            if not app.get("enabled", True):
                continue
            if not self.config.is_app_monitored_now(app):
                continue
            target_path = (app.get("path") or "").strip().lower()
            target_name = (app.get("name") or "").strip().lower()

            if target_path and exe_lower:
                if Path(target_path) == Path(exe_lower):
                    return app
                # macOS .app bundle: target is /Applications/Foo.app, proc_exe is inside .../Foo.app/Contents/MacOS/...
                if target_path.endswith(".app") and exe_lower.startswith(target_path.rstrip("/") + "/"):
                    return app
            if target_name and name_lower == target_name:
                return app
        return None

    def relaunch(self, exe_path: str, cmdline: list[str], cwd: str) -> None:
        exe_name = Path(exe_path).name.lower()
        # Brief grace window in case the app spawns a child process with the same exe name
        with self._lock:
            self._grace_exes[exe_name] = time.monotonic() + 3.0

        work_dir = cwd if cwd and Path(cwd).exists() else str(Path(exe_path).parent)
        try:
            if sys.platform == "win32":
                args = cmdline if cmdline else [exe_path]
                flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
                    subprocess, "CREATE_NEW_PROCESS_GROUP", 0
                )
                proc = subprocess.Popen(args, cwd=work_dir, creationflags=flags)
            elif sys.platform == "darwin" and ".app" in exe_path.lower():
                # Relaunch macOS .app bundle cleanly via `open -a`
                idx = exe_path.lower().find(".app")
                bundle_path = exe_path[: idx + 4]
                proc = subprocess.Popen(["open", "-a", bundle_path], start_new_session=True)
            else:
                args = cmdline if cmdline else [exe_path]
                proc = subprocess.Popen(args, cwd=work_dir, start_new_session=True)

            with self._lock:
                self._allowed_pids.add(proc.pid)
                self._known_pids.add(proc.pid)
        except OSError:
            pass

    def run(self) -> None:
        self._snapshot_existing()

        while self._running:
            time.sleep(self.poll_interval)
            if self._paused:
                continue

            try:
                current_pids = set(psutil.pids())
            except Exception:
                continue

            now = time.monotonic()
            with self._lock:
                expired = [k for k, v in self._grace_exes.items() if now > v]
                for k in expired:
                    del self._grace_exes[k]

                new_pids = current_pids - self._known_pids
                self._allowed_pids &= current_pids
                self._known_pids = current_pids
                allowed_snapshot = set(self._allowed_pids)
                grace_snapshot = set(self._grace_exes.keys())

            for pid in new_pids:
                if pid in allowed_snapshot:
                    continue
                try:
                    proc = psutil.Process(pid)
                    proc_name = proc.name()
                    if proc_name.lower() in grace_snapshot:
                        with self._lock:
                            self._allowed_pids.add(pid)
                        continue

                    try:
                        proc_exe = proc.exe()
                    except (psutil.AccessDenied, psutil.NoSuchProcess):
                        proc_exe = ""

                    matched = self._match_target(proc_name, proc_exe)
                    if not matched:
                        continue

                    try:
                        cmdline = proc.cmdline()
                    except (psutil.AccessDenied, psutil.NoSuchProcess):
                        cmdline = [proc_exe] if proc_exe else []

                    try:
                        cwd = proc.cwd()
                    except (psutil.AccessDenied, psutil.NoSuchProcess):
                        cwd = ""

                    # Terminate before it finishes loading
                    proc.terminate()
                    try:
                        proc.wait(timeout=1.5)
                    except psutil.TimeoutExpired:
                        proc.kill()

                    launch_target = proc_exe or matched.get("path") or proc_name
                    self.intercepted.emit(matched, launch_target, cmdline, cwd)
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
