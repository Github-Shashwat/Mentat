# Scripts

## Responsibility

Scripts automate local setup for contributors.

## Important Files

- `setup_windows.ps1`: Windows virtual environment and frontend dependency setup
- `setup_linux.sh`: Linux/macOS virtual environment and frontend dependency setup

## Request Flow

Setup scripts create `.venv`, install Python dependencies from `requirements.txt`, install frontend packages, and leave runtime commands to the developer.

## Extension Points

Add scripts for repeatable development tasks only when they wrap documented commands and do not hide important environment assumptions.
