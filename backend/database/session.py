from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.config import Settings, get_settings
from backend.database.models import Base


def _sqlite_path(database_url: str) -> Path | None:
    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        return None
    path = database_url.removeprefix(prefix)
    if path == ":memory:":
        return None
    return Path(path)


def create_database_engine(settings: Settings) -> Engine:
    sqlite_path = _sqlite_path(settings.database_url)
    if sqlite_path is not None:
        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False}
        if settings.database_url.startswith("sqlite")
        else {},
        pool_pre_ping=True,
    )


engine: Engine | None = None
SessionLocal = sessionmaker(autocommit=False, autoflush=False, class_=Session)


def get_engine(settings: Settings | None = None) -> Engine:
    global engine
    if engine is None:
        engine = create_database_engine(settings or get_settings())
        SessionLocal.configure(bind=engine)
    return engine


def initialize_database(settings: Settings | None = None) -> None:
    active_engine = get_engine(settings)
    Base.metadata.create_all(bind=active_engine)
