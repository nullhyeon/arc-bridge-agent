from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session, sessionmaker

from arc_bridge_agent.persistence.models import Base


DEFAULT_DATABASE_URL = "sqlite:///data/arc_bridge_agent.sqlite3"
SQLITE_BUSY_TIMEOUT_MS = 5_000


def create_database_engine(database_url: str = DEFAULT_DATABASE_URL) -> Engine:
    _ensure_sqlite_parent(database_url)
    if not database_url.startswith("sqlite"):
        return create_engine(database_url)

    engine = create_engine(
        database_url,
        connect_args={
            "check_same_thread": False,
            "timeout": SQLITE_BUSY_TIMEOUT_MS / 1000,
        },
    )
    event.listen(engine, "connect", _configure_sqlite_connection)
    return engine


def _configure_sqlite_connection(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute(f"PRAGMA busy_timeout={SQLITE_BUSY_TIMEOUT_MS}")
    finally:
        cursor.close()


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    # expire_on_commit=False keeps loaded attributes readable after the
    # repository's session closes; repositories return ORM objects whose
    # already-loaded columns outlive the session (no lazy loads after it).
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def initialize_database(engine: Engine) -> None:
    Base.metadata.create_all(engine)
    _ensure_document_original_filename_column(engine)
    _ensure_banking_transaction_gate_packet_column(engine)
    _ensure_unique_pending_gate_index(engine)


def _ensure_unique_pending_gate_index(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS uq_human_gate_tasks_pending_case "
                    "ON human_gate_tasks (case_id) WHERE status = 'pending'"
                )
            )
    except (IntegrityError, OperationalError):
        # A legacy database may already hold duplicate pending gates
        # (SQLite reports the duplicate rows as IntegrityError); skip
        # the index there instead of refusing to start.
        pass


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


def _ensure_banking_transaction_gate_packet_column(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return
    columns = {column["name"] for column in inspect(engine).get_columns("banking_transactions")}
    if "gate_packet_id" in columns:
        return
    try:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE banking_transactions ADD COLUMN gate_packet_id VARCHAR")
            )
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
