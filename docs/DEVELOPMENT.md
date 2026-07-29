# Development

## Purpose

This guide helps contributors run, test, and modify Mentat without changing behavior accidentally.

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd frontend
npm install
```

On Windows, use `.\scripts\setup_windows.ps1`.

## Running

```bash
uvicorn backend.main:app --reload
```

```bash
cd frontend
npm run dev
```

## Checks

```bash
pytest
ruff check .
mypy backend
```

```bash
cd frontend
npm run lint
npm run build
```

## Architecture Expectations

- Keep model provider logic behind `LLMProvider`.
- Keep operating system actions behind the tool runtime.
- Keep autonomous execution inside tasks, agents, and workflows.
- Keep durable context behind `MemoryManager`.
- Keep frontend API calls in `frontend/src/lib/api.ts`.

## Future Improvements

- Add frontend test coverage.
- Add API contract tests.
- Add release automation and changelog generation.
