import json
import logging
import os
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
    import_from_json()


def _load_json(filepath: str) -> dict | None:
    if not os.path.exists(filepath):
        return None
    try:
        with open(filepath, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("Error loading %s: %s", filepath, e)
        return None


def _get_accounts(data) -> list:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        accts = data.get("accounts", [])
        return accts if accts else [data]
    return []

# git commit -m "feat(database): sincronizar cuentas con emails.json"
def import_from_json(json_path: str | None = None) -> bool:
    from monitor.database.models import Account, Filter

    session = get_session()
    base_dir = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )

    if json_path:
        data = _load_json(json_path)
    else:
        data = _load_json(os.path.join(base_dir, "data", "emails.json"))

    if not data:
        return False

    imported = False

    # ------------------------------------------------------------------
    # CUENTAS: inserta nuevas y actualiza las existentes
    # ------------------------------------------------------------------
    accounts_data = _get_accounts(data)

    if accounts_data:
        inserted = 0
        updated = 0

        for acc in accounts_data:
            user = acc.get("user")

            if not user:
                continue

            account = session.query(Account).filter_by(user=user).first()

            password = acc.get("password") or acc.get("pass", "")

            if account:
                changed = False

                fields = {
                    "name": acc.get("name", ""),
                    "password": password,
                    "server": acc.get("server", "imap.gmail.com"),
                    "port": acc.get("port", 993),
                    "ssl": acc.get("ssl", True),
                    "active": acc.get("active", True),
                }

                for field, value in fields.items():
                    if getattr(account, field) != value:
                        setattr(account, field, value)
                        changed = True

                if changed:
                    updated += 1

            else:
                account = Account(
                    name=acc.get("name", ""),
                    user=user,
                    password=password,
                    server=acc.get("server", "imap.gmail.com"),
                    port=acc.get("port", 993),
                    ssl=acc.get("ssl", True),
                    active=acc.get("active", True),
                )

                session.add(account)
                inserted += 1

        if inserted or updated:
            session.commit()

            logger.info(
                "Accounts synchronized: %d inserted, %d updated",
                inserted,
                updated,
            )

            imported = True
        else:
            logger.info("No account changes detected")

    # ------------------------------------------------------------------
    # FILTROS
    # ------------------------------------------------------------------
    filters_path = os.path.join(base_dir, "data", "filters.json")
    filters_data = _load_json(filters_path)

    if filters_data:
        existing_count = session.query(Filter).count()

        if existing_count == 0:
            count = 0

            for category, rules in filters_data.items():
                for rule in rules:
                    f = Filter(
                        category=category,
                        field=rule["field"],
                        value=rule["value"],
                        enabled=True,
                    )
                    session.add(f)
                    count += 1

            session.commit()

            logger.info(
                "Imported %d filter rules from JSON",
                count,
            )

            imported = True
        else:
            logger.info(
                "Filters already exist (%d), skipping import",
                existing_count,
            )

    return imported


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
