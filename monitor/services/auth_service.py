import logging
from typing import Optional

from flask import session
from werkzeug.security import generate_password_hash

from monitor.database.repositories import user_repository

logger = logging.getLogger(__name__)


class AuthService:

    @staticmethod
    def authenticate(username: str, password: str) -> Optional[dict]:
        return user_repository.authenticate(username, password)

    @staticmethod
    def get_current_user() -> Optional[dict]:
        uid = session.get("user_id")
        if uid is None:
            return None
        return user_repository.get_by_id(uid)

    @staticmethod
    def create_default_admin() -> None:
        if user_repository.count() == 0:
            pw_hash = generate_password_hash("admin")
            user_repository.create(username="admin", password_hash=pw_hash, role="admin")
            logger.info("Created default admin user (admin/admin)")

    @staticmethod
    def get_user_by_id(uid: int) -> Optional[dict]:
        return user_repository.get_by_id(uid)

    @staticmethod
    def get_all_users() -> list[dict]:
        return user_repository.get_all()

    @staticmethod
    def create_user(username: str, password: str, role: str = "readonly") -> dict:
        pw_hash = generate_password_hash(password)
        return user_repository.create(username=username, password_hash=pw_hash, role=role)

    @staticmethod
    def update_user(uid: int, **data) -> Optional[dict]:
        return user_repository.update(uid, **data)

    @staticmethod
    def delete_user(uid: int) -> bool:
        return user_repository.delete(uid)
