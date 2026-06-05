import logging
from typing import Optional

from monitor.core.database import get_session
from monitor.database.models import Account

logger = logging.getLogger(__name__)


def get_all() -> list[dict]:
    session = get_session()
    try:
        accounts = session.query(Account).order_by(Account.created_at.desc()).all()
        return [a.to_dict() for a in accounts]
    except Exception as e:
        logger.error("Error fetching accounts: %s", e)
        return []
    finally:
        session.close()


def get_active() -> list[dict]:
    session = get_session()
    try:
        accounts = session.query(Account).filter(Account.active == True).order_by(Account.created_at.desc()).all()
        return [a.to_dict() for a in accounts]
    except Exception as e:
        logger.error("Error fetching active accounts: %s", e)
        return []
    finally:
        session.close()


def get_by_id(aid: int) -> Optional[dict]:
    session = get_session()
    try:
        account = session.query(Account).filter(Account.id == aid).first()
        return account.to_dict() if account else None
    except Exception as e:
        logger.error("Error fetching account %s: %s", aid, e)
        return None
    finally:
        session.close()


def create(user: str, password: str, server: str = "imap.gmail.com", port: int = 993,
           ssl: bool = True, name: str = "", active: bool = True) -> dict:
    session = get_session()
    try:
        account = Account(
            user=user, password=password, server=server,
            port=port, ssl=ssl, name=name, active=active,
        )
        session.add(account)
        session.commit()
        session.refresh(account)
        logger.info("Created account %s (%s)", account.id, user)
        return account.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error creating account: %s", e)
        raise
    finally:
        session.close()


def update(aid: int, **kwargs) -> Optional[dict]:
    session = get_session()
    try:
        account = session.query(Account).filter(Account.id == aid).first()
        if not account:
            return None
        for key, value in kwargs.items():
            if hasattr(account, key):
                setattr(account, key, value)
        session.commit()
        session.refresh(account)
        logger.info("Updated account %s", aid)
        return account.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error updating account %s: %s", aid, e)
        raise
    finally:
        session.close()


def delete(aid: int) -> bool:
    session = get_session()
    try:
        account = session.query(Account).filter(Account.id == aid).first()
        if not account:
            return False
        session.delete(account)
        session.commit()
        logger.info("Deleted account %s", aid)
        return True
    except Exception as e:
        session.rollback()
        logger.error("Error deleting account %s: %s", aid, e)
        return False
    finally:
        session.close()


def count() -> int:
    session = get_session()
    try:
        return session.query(Account).count()
    except Exception as e:
        logger.error("Error counting accounts: %s", e)
        return 0
    finally:
        session.close()
