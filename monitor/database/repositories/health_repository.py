import logging
from datetime import datetime, timedelta

from sqlalchemy import func

from monitor.core.database import get_session
from monitor.database.models import HealthCheck

logger = logging.getLogger(__name__)


def log(account_id: int, status: str, latency_ms: int = 0,
        consecutive_errors: int = 0, error_message: str = "") -> dict:
    session = get_session()
    try:
        hc = HealthCheck(
            account_id=account_id, status=status, latency_ms=latency_ms,
            consecutive_errors=consecutive_errors, error_message=error_message,
        )
        session.add(hc)
        session.commit()
        session.refresh(hc)
        return hc.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error logging health check: %s", e)
        raise
    finally:
        session.close()


def get_summary() -> list[dict]:
    session = get_session()
    try:
        sub = (
            session.query(
                HealthCheck.account_id,
                func.max(HealthCheck.checked_at).label("max_checked"),
            )
            .group_by(HealthCheck.account_id)
            .subquery()
        )
        rows = (
            session.query(HealthCheck)
            .join(
                sub,
                (HealthCheck.account_id == sub.c.account_id)
                & (HealthCheck.checked_at == sub.c.max_checked),
            )
            .order_by(HealthCheck.account_id)
            .all()
        )
        return [r.to_dict() for r in rows]
    except Exception as e:
        logger.error("Error getting health summary: %s", e)
        return []
    finally:
        session.close()


def cleanup(days: int = 30) -> int:
    session = get_session()
    try:
        cutoff = datetime.utcnow() - timedelta(days=days)
        deleted = session.query(HealthCheck).filter(HealthCheck.checked_at < cutoff).delete()
        session.commit()
        if deleted:
            logger.info("Cleaned up %s health check records older than %s days", deleted, days)
        return deleted
    except Exception as e:
        session.rollback()
        logger.error("Error cleaning up health checks: %s", e)
        return 0
    finally:
        session.close()
