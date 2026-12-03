# Commands

This project uses `uv` for Python environment and dependency management.

## Using the Wrapper (`manage.py`)

### Run in Development Mode
```powershell
uv run manage.py --dev
```

### Build `.exe` & Windows Installer to `dist/`
```powershell
uv run manage.py --build
```
> **Note:** To generate `dist/JedaGate-Setup.exe`, install **Inno Setup 6** (`winget install JRSoftware.InnoSetup`). Without Inno Setup, the build still produces the standalone application in `dist/JedaGate/JedaGate.exe`.

---

## Raw Commands (Without Wrapper)

### Sync Dependencies
```powershell
uv sync
```

### Run Application Directly
```powershell
uv run python src/main.py
```

### Run Minimized to System Tray (Windows Startup Mode)
```powershell
uv run python src/main.py --minimized
```

### Build `.exe` with PyInstaller
```powershell
uv run pyinstaller --noconfirm --clean --windowed --name JedaGate --icon assets/icon.ico --add-data "assets;assets" --paths src src/main.py
```

### Build Windows Installer with Inno Setup
```powershell
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\jedagate.iss
```
