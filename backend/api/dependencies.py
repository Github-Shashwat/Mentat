from collections.abc import Generator

from sqlalchemy.orm import Session

from backend.config import Settings, get_settings
from backend.database.session import SessionLocal


def settings_dependency() -> Settings:
    return get_settings()


def database_session_dependency() -> Generator[Session, None, None]:
    from backend.database.session import get_engine

    get_engine()
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
