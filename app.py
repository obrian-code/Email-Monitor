import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask

from monitor.core.config import Config
from monitor.core.database import init_db
from monitor.core.logging import setup_logger
from monitor.services.auth_service import AuthService
from monitor.services.monitor_service import EmailMonitorService
from monitor.web.dashboard import dashboard as dashboard_bp
from monitor.web.accounts import accounts as accounts_bp
from monitor.web.emails import emails as emails_bp
from monitor.web.alerts import alerts as alerts_bp
from monitor.web.filters import filters_bp
from monitor.web.health import health as health_bp
from monitor.web.api import api as api_bp
from monitor.auth.routes import auth_bp
from monitor.web.users import users_bp
from monitor.web.settings import settings_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    app.secret_key = Config.SECRET_KEY

    setup_logger()
    init_db()
    AuthService.create_default_admin()

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(emails_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(filters_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(settings_bp)

    return app


def run_dashboard(host: str = "127.0.0.1", port: int = 3500, debug: bool = False) -> None:
    app = create_app()
    print(f"Email Monitor Manager - http://{host}:{port}")
    print("Presiona Ctrl+C para detener todo")
    monitor_svc = EmailMonitorService()
    monitor_svc.start()
    try:
        app.run(host=host, port=port, debug=debug)
    finally:
        monitor_svc.stop()
        print("Monitor service stopped.")


if __name__ == "__main__":
    run_dashboard()
