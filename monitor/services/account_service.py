import logging
import time
from typing import Optional

from monitor.core.config import Config
from monitor.database.repositories import account_repository
from monitor.database.repositories import health_repository
from monitor.email.client import EmailClient

logger = logging.getLogger(__name__)


class AccountService:

    @staticmethod
    def test_connection(
        server: str,
        port: int,
        user: str,
        password: str,
        ssl: bool = True,
        timeout: Optional[int] = None,
    ) -> dict:
        t = timeout or Config.IMAP_TIMEOUT
        start = time.time()
        try:
            client = EmailClient(
                server=server,
                port=port,
                user=user,
                password=password,
                timeout=t,
            )
            client.connect()
            latency = int((time.time() - start) * 1000)
            client.disconnect()
            return {"success": True, "latency_ms": latency, "error": None}
        except Exception as e:
            latency = int((time.time() - start) * 1000)
            return {"success": False, "latency_ms": latency, "error": str(e)}

    @staticmethod
    def get_all() -> list[dict]:
        return account_repository.get_all()

    @staticmethod
    def get_active() -> list[dict]:
        return account_repository.get_active()

    @staticmethod
    def create(**data) -> dict:
        return account_repository.create(**data)

    @staticmethod
    def update(aid: int, **data) -> Optional[dict]:
        return account_repository.update(aid, **data)

    @staticmethod
    def delete(aid: int) -> bool:
        return account_repository.delete(aid)

    @staticmethod
    def get_health_summary() -> list[dict]:
        return health_repository.get_summary()
