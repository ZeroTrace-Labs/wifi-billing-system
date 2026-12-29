import os

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from . import db
from .routes import api


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE=os.environ.get("DATABASE", "wifi.db"),
        ADMIN_TOKEN=os.environ.get("ADMIN_TOKEN", ""),
    )
    app.config.update(config or {})

    db.init_app(app)
    app.register_blueprint(api, url_prefix="/api")

    @app.errorhandler(HTTPException)
    def json_error(error):
        return jsonify(error=error.description), error.code

    return app
