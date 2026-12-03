# Architecture

## Overview
**JedaGate** is a lightweight cross-platform desktop application (Windows, macOS, Linux) built with Python and PySide6-Essentials. It monitors user-configured applications in the background and pauses their launch with a mandatory checklist dialog during configured active hours.

## Directory Structure
- `src/main.py`: Entry point, single-instance guard (`QLocalServer`), first-run language prompt, and wiring between `ProcessMonitor`, `MainWindow`, and `TrayManager`.
- `src/config.py`: Manages `config.json` with atomic writes, language-based default checklists, and 24-hour active hours scheduling.
  - Windows (frozen): stored next to `JedaGate.exe` (portable / per-user install).
  - macOS (frozen): `~/Library/Application Support/JedaGate/config.json`.
  - Linux (frozen): `$XDG_CONFIG_HOME/JedaGate/config.json` or `~/.config/JedaGate/config.json`.
  - Development: project root.
- `src/monitor.py`: Background `QThread` powered by `psutil` that detects newly spawned processes, matches `.exe` / binaries / macOS `.app` bundles, and relaunches them cleanly per OS.
- `src/i18n.py`: Translation dictionary for Indonesian (`id`) and English (`en`).
- `src/theme.py`: Theme switcher supporting `light`, `dark`, and `system` via Qt's cross-platform `styleHints().colorScheme()`.
- `src/startup.py`: Cross-platform autostart manager:
  - Windows: `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`
  - macOS: `~/Library/LaunchAgents/com.jedagate.app.plist`
  - Linux: `~/.config/autostart/jedagate.desktop`
- `src/ui/`: PySide6 UI components (`main_window.py`, `checklist_dialog.py`, `language_dialog.py`, `tray.py`).

## Process Intercept Flow
1. On startup, `ProcessMonitor` snapshots all currently running PIDs so already-open applications are not interrupted.
2. Every ~400ms, the monitor checks for newly spawned PIDs.
3. If a new process matches an enabled target application, is within its configured active hours, and is not in `_allowed_pids`:
   - The monitor records its `exe_path`, `cmdline`, and `cwd`.
   - The process is terminated (`terminate` / `kill`) before it finishes loading.
   - An `intercepted` signal is emitted to the UI thread to show `ChecklistDialog` (*Always on Top*).
4. In `ChecklistDialog`, the **Continue** button remains disabled until every checklist item is checked.
5. When the user clicks **Continue**:
   - `monitor.relaunch()` restarts the application (using `DETACHED_PROCESS` on Windows, `open -a` for `.app` bundles on macOS, or `start_new_session=True` on Linux) and adds its PID to `_allowed_pids`.
   - While running, the application is no longer gatekept.
   - Once closed, launching it again will trigger the checklist dialog.

## Installer & Release Packaging
- **Windows:** Inno Setup (`installer/jedagate.iss`) installs per-user into `%LOCALAPPDATA%\Programs\JedaGate` (`PrivilegesRequired=lowest`) so `config.json` can be written next to `JedaGate.exe` without Administrator privileges.
- **macOS & Linux:** Packaged via PyInstaller in GitHub Actions (`.github/workflows/release.yml`) on every release to `main`.
