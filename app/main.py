from flask import Flask
from .routes.api import api_bp
from .services.db import init_databases, get_db_session
from .models.models import Base
from .utils.config import load_config


def create_app():
    app = Flask(__name__)

    config = load_config()
    app.config.update(config)

    init_databases(app)

    # Create tables at startup
    session = get_db_session()
    try:
        Base.metadata.create_all(bind=session.get_bind())
    finally:
        session.close()

    app.register_blueprint(api_bp)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=8000)
