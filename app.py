from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate

from config import Config
from database import db
from models import User
from notifier import notifier


login_manager = LoginManager()
login_manager.login_view = "auth.login"


@login_manager.user_loader
def load_user(user_id: str):
    return User.query.get(int(user_id))


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    Migrate(app, db)

    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.admin import admin_bp
    from routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    @app.context_processor
    def inject_settings():
        from services.settings_service import get_cached_settings

        return {"app_settings": get_cached_settings()}

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("Content-Security-Policy", "default-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net data:")
        return response

    @app.shell_context_processor
    def make_shell_context():  # pragma: no cover - helper
        return {"db": db, "User": User}

    return app


if __name__ == "__main__":
    notifier.initialize()
    application = create_app()
    application.run(host="0.0.0.0", port=5000, debug=True)
