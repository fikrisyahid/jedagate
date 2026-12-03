# Commands

This project uses `uv` for Python environment and dependency management.

## Using the Wrapper (`manage.py`)

### Run in Development Mode
```powershell
uv run manage.py --dev
```

### Build Application & Windows Installer into `dist/`
```powershell
uv run manage.py --build
```
> **Note:** On Windows, `manage.py --build` automatically checks for **Inno Setup 6** and installs it via `winget` if missing, then builds `dist/JedaGate-Setup.exe`. If offline, it falls back to `dist/JedaGate/JedaGate.exe`.

---

## Raw Commands (Without Wrapper)

### Sync Dependencies
```powershell
uv sync
```

### Run Unit Tests
```powershell
uv run python -m unittest discover -s tests -v
```

### Run Application Directly
```powershell
uv run python src/main.py
```

### Run Minimized to System Tray (Startup Mode)
```powershell
uv run python src/main.py --minimized
```

### Build with PyInstaller (Windows)
```powershell
uv run pyinstaller --noconfirm --clean --windowed --name JedaGate --icon assets/icon.ico --add-data "assets;assets" --paths src src/main.py
```

### Build Windows Installer with Inno Setup
```powershell
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" installer\jedagate.iss
```
