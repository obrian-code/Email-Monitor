import logging

from monitor.core.database import get_session
from monitor.database.models import Setting

logger = logging.getLogger(__name__)


def get(key: str, default: str = "") -> str:
    session = get_session()
    try:
        setting = session.query(Setting).filter(Setting.key == key).first()
        return setting.value if setting else default
    except Exception as e:
        logger.error("Error getting setting %s: %s", key, e)
        return default
    finally:
        session.close()


def set(key: str, value: str) -> None:
    session = get_session()
    try:
        setting = session.query(Setting).filter(Setting.key == key).first()
        if setting:
            setting.value = value
        else:
            setting = Setting(key=key, value=value)
            session.add(setting)
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error("Error setting %s: %s", key, e)
    finally:
        session.close()


def get_all() -> dict[str, str]:
    session = get_session()
    try:
        settings = session.query(Setting).all()
        return {s.key: s.value for s in settings}
    except Exception as e:
        logger.error("Error fetching all settings: %s", e)
        return {}
    finally:
        session.close()
