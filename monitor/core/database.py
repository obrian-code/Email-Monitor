import logging
import threading

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session

from monitor.core.config import Config

logger = logging.getLogger(__name__)

_engine_lock = threading.Lock()
_engine = None
_Session = None
Base = declarative_base()


def get_engine():
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = create_engine(Config.DATABASE_URL, echo=False, pool_pre_ping=True)
    return _engine


def get_session():
    global _Session
    if _Session is None:
        with _engine_lock:
            if _Session is None:
                _Session = scoped_session(sessionmaker(bind=get_engine()))
    return _Session


def _migrate_schema():
    engine = get_engine()
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table_name, table in Base.metadata.tables.items():
            if not inspector.has_table(table_name):
                continue
            existing = {c["name"] for c in inspector.get_columns(table_name)}
            for column in table.columns:
                if column.name not in existing:
                    col_type = column.type.compile(engine.dialect)
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column.name} {col_type}"))
                    logger.info("Added missing column %s.%s", table_name, column.name)


def init_db():
    Base.metadata.create_all(get_engine())
    _migrate_schema()


def close_db():
    global _engine, _Session
    if _Session is not None:
        _Session.remove()
        _Session = None
    if _engine is not None:
        _engine.dispose()
        _engine = None


def reset_db(url=None):
    close_db()
    if url:
        import os as _os
        _os.environ["DATABASE_URL"] = url
        from monitor.core.config import Config
        Config.DATABASE_URL = url
