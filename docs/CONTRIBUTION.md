# Contribution Guide

Thank you for your interest in contributing to **JedaGate**!

## Prerequisites
- Windows 10 / 11
- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- (Optional, for building the installer) Inno Setup 6

## Setup & Commands
For all setup, development, and build commands, please refer to [COMMANDS.md](COMMANDS.md).

## Development Guidelines
1. **Simple & On-Point:** Keep the UI clean and functional; avoid unnecessary animations or heavy dependencies.
2. **Flat `src/` Layout:** Place core modules directly in `src/` and UI components in `src/ui/`.
3. **Bilingual Support (ID & EN):** Any new user-facing string must be added to both languages in `src/i18n.py`.
4. **Portable Config:** All user settings must be stored in `config.json` via `ConfigManager` (`src/config.py`).

## Pull Request Process
1. Create a new branch from `main`.
2. Keep changes focused on a single feature or bug fix.
3. Verify the application runs cleanly in development mode and builds without errors.
4. Open a Pull Request with a concise description of your changes.
