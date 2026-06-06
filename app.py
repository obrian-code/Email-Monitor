import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template

from monitor.core.config import Config
from monitor.core.database import init_db
from monitor.core.logging import setup_logger
from monitor.services.auth_service import AuthService
from monitor.services.monitor_service import EmailMonitorService
from monitor.auth.csrf import generate_csrf_token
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
from monitor.web.audit import audit_bp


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
    app.register_blueprint(audit_bp)

    @app.context_processor
    def inject_globals():
        return dict(
            csrf_token=generate_csrf_token(),
            current_user=AuthService.get_current_user()
        )

    @app.route("/health")
    def health_check():
        return {"status": "ok"}, 200

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, title="Página no encontrada",
                               message="La página que buscas no existe o fue movida."), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", code=403, title="Acceso denegado",
                               message="No tienes permisos para acceder a esta página."), 403

    @app.errorhandler(500)
    def server_error(e):
        return render_template("error.html", code=500, title="Error interno",
                               message="Ocurrió un error inesperado. Revisa los logs para más detalles."), 500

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
