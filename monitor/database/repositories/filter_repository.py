import logging
from typing import Optional

from monitor.core.database import get_session
from monitor.database.models import Filter

logger = logging.getLogger(__name__)


def get_all() -> list[dict]:
    session = get_session()
    try:
        filters = session.query(Filter).order_by(Filter.category, Filter.id).all()
        return [f.to_dict() for f in filters]
    except Exception as e:
        logger.error("Error fetching filters: %s", e)
        return []
    finally:
        session.close()


def get_by_category(category: str) -> list[dict]:
    session = get_session()
    try:
        filters = session.query(Filter).filter(Filter.category == category).order_by(Filter.id).all()
        return [f.to_dict() for f in filters]
    except Exception as e:
        logger.error("Error fetching filters by category %s: %s", category, e)
        return []
    finally:
        session.close()


def create(category: str, field: str, value: str) -> dict:
    session = get_session()
    try:
        f = Filter(category=category, field=field, value=value)
        session.add(f)
        session.commit()
        session.refresh(f)
        logger.info("Created filter %s: %s.%s = %s", f.id, category, field, value)
        return f.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error creating filter: %s", e)
        raise
    finally:
        session.close()


def update(fid: int, **kwargs) -> Optional[dict]:
    session = get_session()
    try:
        f = session.query(Filter).filter(Filter.id == fid).first()
        if not f:
            return None
        for key, value in kwargs.items():
            if hasattr(f, key):
                setattr(f, key, value)
        session.commit()
        session.refresh(f)
        logger.info("Updated filter %s", fid)
        return f.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error updating filter %s: %s", fid, e)
        raise
    finally:
        session.close()


def delete(fid: int) -> bool:
    session = get_session()
    try:
        f = session.query(Filter).filter(Filter.id == fid).first()
        if not f:
            return False
        session.delete(f)
        session.commit()
        logger.info("Deleted filter %s", fid)
        return True
    except Exception as e:
        session.rollback()
        logger.error("Error deleting filter %s: %s", fid, e)
        return False
    finally:
        session.close()


def delete_by_category(category: str) -> int:
    session = get_session()
    try:
        deleted = session.query(Filter).filter(Filter.category == category).delete()
        session.commit()
        if deleted:
            logger.info("Deleted %s filters in category %s", deleted, category)
        return deleted
    except Exception as e:
        session.rollback()
        logger.error("Error deleting filters by category %s: %s", category, e)
        return 0
    finally:
        session.close()


def replace_all(rules: list[dict]) -> int:
    session = get_session()
    try:
        session.query(Filter).delete()
        count = 0
        for rule in rules:
            f = Filter(
                category=rule["category"],
                field=rule["field"],
                value=rule["value"],
            )
            session.add(f)
            count += 1
        session.commit()
        logger.info("Replaced all filters with %s rules", count)
        return count
    except Exception as e:
        session.rollback()
        logger.error("Error replacing filters: %s", e)
        raise
    finally:
        session.close()


def get_as_rules() -> dict:
    session = get_session()
    try:
        filters = session.query(Filter).filter(Filter.enabled == True).all()
        rules: dict[str, list[dict]] = {}
        for f in filters:
            rule = f.as_rule()
            if rule is None:
                continue
            rules.setdefault(f.category, []).append(rule)
        return rules
    except Exception as e:
        logger.error("Error getting filters as rules: %s", e)
        return {}
    finally:
        session.close()
