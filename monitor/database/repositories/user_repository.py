import logging
from datetime import datetime
from typing import Optional

from werkzeug.security import check_password_hash

from monitor.core.database import get_session
from monitor.database.models import User

logger = logging.getLogger(__name__)


def get_by_username(username: str) -> Optional[dict]:
    session = get_session()
    try:
        user = session.query(User).filter(User.username == username).first()
        return user.to_dict() if user else None
    except Exception as e:
        logger.error("Error fetching user by username %s: %s", username, e)
        return None
    finally:
        session.close()


def get_by_id(uid: int) -> Optional[dict]:
    session = get_session()
    try:
        user = session.query(User).filter(User.id == uid).first()
        return user.to_dict() if user else None
    except Exception as e:
        logger.error("Error fetching user by id %s: %s", uid, e)
        return None
    finally:
        session.close()


def authenticate(username: str, password: str) -> Optional[dict]:
    session = get_session()
    try:
        user = session.query(User).filter(User.username == username).first()
        if not user:
            return None
        if not user.is_active:
            logger.warning("Login attempt for deactivated user %s", username)
            return None
        if not check_password_hash(user.password_hash, password):
            return None
        return user.to_dict()
    except Exception as e:
        logger.error("Error authenticating user %s: %s", username, e)
        return None
    finally:
        session.close()


def create(username: str, password_hash: str, role: str = "readonly") -> dict:
    session = get_session()
    try:
        user = User(username=username, password_hash=password_hash, role=role)
        session.add(user)
        session.commit()
        session.refresh(user)
        logger.info("Created user %s (role=%s)", username, role)
        return user.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error creating user: %s", e)
        raise
    finally:
        session.close()


def get_all() -> list[dict]:
    session = get_session()
    try:
        users = session.query(User).order_by(User.created_at.desc()).all()
        return [u.to_dict() for u in users]
    except Exception as e:
        logger.error("Error fetching users: %s", e)
        return []
    finally:
        session.close()


def update(uid: int, **kwargs) -> Optional[dict]:
    session = get_session()
    try:
        user = session.query(User).filter(User.id == uid).first()
        if not user:
            return None
        for key, value in kwargs.items():
            if hasattr(user, key):
                setattr(user, key, value)
        session.commit()
        session.refresh(user)
        logger.info("Updated user %s", uid)
        return user.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error updating user %s: %s", uid, e)
        raise
    finally:
        session.close()


def delete(uid: int) -> bool:
    session = get_session()
    try:
        user = session.query(User).filter(User.id == uid).first()
        if not user:
            return False
        session.delete(user)
        session.commit()
        logger.info("Deleted user %s", uid)
        return True
    except Exception as e:
        session.rollback()
        logger.error("Error deleting user %s: %s", uid, e)
        return False
    finally:
        session.close()


def update_last_login(uid: int) -> None:
    session = get_session()
    try:
        user = session.query(User).filter(User.id == uid).first()
        if user:
            user.last_login = datetime.utcnow()
            session.commit()
    except Exception as e:
        session.rollback()
        logger.error("Error updating last login for user %s: %s", uid, e)
    finally:
        session.close()


def count() -> int:
    session = get_session()
    try:
        return session.query(User).count()
    except Exception as e:
        logger.error("Error counting users: %s", e)
        return 0
    finally:
        session.close()
