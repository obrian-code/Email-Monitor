import time
import logging
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from monitor.core.database import init_db
from monitor.core.logging import setup_logger
from monitor.services.monitor_service import EmailMonitorService
from monitor.services.auth_service import AuthService

logger = logging.getLogger(__name__)


def main() -> None:
    setup_logger()
    init_db()
    AuthService.create_default_admin()
    monitor_svc = EmailMonitorService()
    monitor_svc.start()

    logger.info("Worker iniciado. Presiona Ctrl+C para detener.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Deteniendo worker...")
        monitor_svc.stop()


if __name__ == "__main__":
    main()
