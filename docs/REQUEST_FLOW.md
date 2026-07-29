# Mentat Architecture

## Entry Point

backend/main.py

Creates the FastAPI application.

Calls:

backend/api/app.py:create_app()

---

## Application Factory

backend/api/app.py

Responsibilities

- Creates FastAPI instance
- Configures middleware
- Registers routers
- Initializes logging
- Initializes database
- Starts application lifecycle

Routers

- Health
- AI
- Tools
- Tasks
- Memory