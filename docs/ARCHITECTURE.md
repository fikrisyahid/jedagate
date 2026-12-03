# Architecture

## Overview
**JedaGate** is a lightweight Windows desktop application built with Python and PySide6. It monitors user-configured `.exe` files in the background and pauses their launch with a mandatory checklist dialog.

## Directory Structure
- `src/main.py`: Entry point, single-instance guard (`QLocalServer`), first-run language prompt, and wiring between `ProcessMonitor`, `MainWindow`, and `TrayManager`.
- `src/config.py`: Manages `config.json`. When running as a frozen `.exe`, `config.json` is stored in the same directory as `JedaGate.exe`. During development, it is stored in the project root.
- `src/monitor.py`: Background `QThread` powered by `psutil` that watches for newly spawned processes.
- `src/i18n.py`: Translation dictionary for Indonesian (`id`) and English (`en`).
- `src/theme.py`: Theme switcher supporting `light`, `dark`, and `system` (reads Windows `AppsUseLightTheme` registry key).
- `src/startup.py`: Manages Windows autostart via `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
- `src/ui/`: PySide6 UI components (`main_window.py`, `checklist_dialog.py`, `language_dialog.py`, `tray.py`).

## Process Intercept Flow
1. On startup, `ProcessMonitor` snapshots all currently running PIDs so already-open applications are not interrupted.
2. Every ~400ms, the monitor checks for newly spawned PIDs.
3. If a new process matches an enabled target `.exe` (by filename or full path) and is not in `_allowed_pids`:
   - The monitor records its `exe_path`, `cmdline`, and `cwd`.
   - The process is terminated (`terminate` / `kill`) before it finishes loading.
   - An `intercepted` signal is emitted to the UI thread to show `ChecklistDialog` (*Always on Top*).
4. In `ChecklistDialog`, the **Continue** button remains disabled until every checklist item is checked.
5. When the user clicks **Continue**:
   - `monitor.relaunch()` restarts the `.exe` with its original arguments and adds its PID to `_allowed_pids` (along with a short grace window for child processes).
   - While running, the application is no longer gatekept.
   - Once closed, launching it again will trigger the checklist dialog.

## Installer & Storage Design
The Inno Setup script (`installer/jedagate.iss`) uses `PrivilegesRequired=lowest` and installs to `%LOCALAPPDATA%\Programs\JedaGate`. This guarantees `JedaGate.exe` can read and write `config.json` in its own directory without requiring Administrator privileges.
