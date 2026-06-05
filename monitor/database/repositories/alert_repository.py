import logging

from monitor.core.database import get_session
from monitor.database.models import Alert

logger = logging.getLogger(__name__)


def get_all(limit: int = 100, offset: int = 0, unresolved_only: bool = False) -> list[dict]:
    session = get_session()
    try:
        q = session.query(Alert)
        if unresolved_only:
            q = q.filter(Alert.resolved.is_(False))
        alerts = q.order_by(Alert.created_at.desc()).offset(offset).limit(limit).all()
        return [a.to_dict() for a in alerts]
    except Exception as e:
        logger.error("Error fetching alerts: %s", e)
        return []
    finally:
        session.close()


def count(unresolved_only: bool = False) -> int:
    session = get_session()
    try:
        q = session.query(Alert)
        if unresolved_only:
            q = q.filter(Alert.resolved.is_(False))
        return q.count()
    except Exception as e:
        logger.error("Error counting alerts: %s", e)
        return 0
    finally:
        session.close()


def create(level: str, message: str, account: str = "") -> dict:
    session = get_session()
    try:
        alert = Alert(level=level, message=message, account=account)
        session.add(alert)
        session.commit()
        session.refresh(alert)
        logger.info("Created alert [%s] %s", level, message[:60])
        return alert.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error creating alert: %s", e)
        raise
    finally:
        session.close()


def resolve(aid: int, resolved_by: str = "") -> bool:
    session = get_session()
    try:
        alert = session.query(Alert).filter(Alert.id == aid).first()
        if not alert:
            return False
        alert.resolved = True
        alert.resolved_by = resolved_by
        session.commit()
        logger.info("Resolved alert %s by %s", aid, resolved_by)
        return True
    except Exception as e:
        session.rollback()
        logger.error("Error resolving alert %s: %s", aid, e)
        return False
    finally:
        session.close()


def count_unresolved() -> int:
    session = get_session()
    try:
        return session.query(Alert).filter(Alert.resolved.is_(False)).count()
    except Exception as e:
        logger.error("Error counting unresolved alerts: %s", e)
        return 0
    finally:
        session.close()
