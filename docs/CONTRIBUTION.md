# Contribution Guide

Thank you for your interest in contributing to **JedaGate**!

## Prerequisites
- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- (Optional, for building the Windows installer) Inno Setup 6

## Setup & Commands
For all setup, development, and build commands, please refer to [COMMANDS.md](COMMANDS.md).

## Development Guidelines
1. **Simple & On-Point:** Keep the UI clean and functional; avoid unnecessary animations or heavy dependencies.
2. **Flat `src/` Layout:** Place core modules directly in `src/` and UI components in `src/ui/`.
3. **Bilingual Support (ID & EN):** Any new user-facing string must be added to both languages in `src/i18n.py`.
4. **Portable Config:** All user settings must be stored in `config.json` via `ConfigManager` (`src/config.py`).

## Branching & Pull Request Process
Direct pushes to `main` and `staging` are restricted. All changes must go through a Pull Request targeting **`staging`**:

1. Create a new branch from `staging` (e.g., `feat/my-feature` or `fix/my-bug`).
2. Follow [Conventional Commits](https://www.conventionalcommits.org/) for commit messages (`feat:`, `fix:`, `docs:`, `chore:`, etc.).
3. Open a Pull Request targeting **`staging`** and fulfill all 3 automated checks:
   - **Exactly 1 valid label:** Apply **one** label from `breaking`, `feature`, `fix`, `chore`, or `docs`.
   - **PR Description Template:** Fill out `## Summary`, `## Changelog`, and `## Testing`.
     > **Important:** Write the `## Changelog` section from the **user's perspective** (1–2 clear sentences). It is automatically extracted into `CHANGELOG.md` and GitHub Releases.
   - **Unit Tests:** All automated unit tests must pass.

## Release Flow (Maintainers)
1. Run the **Prepare Release** GitHub Action on `staging`. It computes the next SemVer version from merged PR labels, updates `CHANGELOG.md` and version files, creates `release/vX.Y.Z`, and opens a PR to `main`.
2. Review and merge the release PR into `main`.
3. The **Release & Sync Staging** Action automatically tags `vX.Y.Z`, builds Windows/macOS/Linux packages, publishes the GitHub Release, and syncs `main` back into `staging`.
