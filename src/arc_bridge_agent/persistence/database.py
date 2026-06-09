from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from arc_bridge_agent.persistence.models import Base


DEFAULT_DATABASE_URL = "sqlite:///data/arc_bridge_agent.sqlite3"


def create_database_engine(database_url: str = DEFAULT_DATABASE_URL) -> Engine:
    _ensure_sqlite_parent(database_url)
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def initialize_database(engine: Engine) -> None:
    Base.metadata.create_all(engine)
    _ensure_document_original_filename_column(engine)


def _ensure_document_original_filename_column(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return
    columns = {column["name"] for column in inspect(engine).get_columns("documents")}
    if "original_filename" in columns:
        return
    try:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE documents ADD COLUMN original_filename VARCHAR"))
    except OperationalError as exc:
        if "duplicate column name" not in str(exc).lower():
            raise


def _ensure_sqlite_parent(database_url: str) -> None:
    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        return
    path_text = database_url[len(prefix) :]
    if not path_text or path_text == ":memory:":
        return
    Path(path_text).parent.mkdir(parents=True, exist_ok=True)
