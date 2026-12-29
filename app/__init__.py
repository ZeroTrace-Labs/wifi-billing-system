import os

from flask import Flask, jsonify, render_template
from werkzeug.exceptions import HTTPException

from . import db
from .admin import admin
from .mpesa import Daraja
from .payments import payments
from .router import MikroTik
from .routes import api


MPESA_SETTINGS = ("MPESA_CONSUMER_KEY", "MPESA_CONSUMER_SECRET", "MPESA_SHORTCODE",
                  "MPESA_PASSKEY", "PUBLIC_URL", "CALLBACK_SECRET")


ROUTER_SETTINGS = ("ROUTER_URL", "ROUTER_USER", "ROUTER_PASSWORD", "ROUTER_CA_FILE")


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE=os.environ.get("DATABASE", "wifi.db"),
        ADMIN_TOKEN=os.environ.get("ADMIN_TOKEN", ""),
        QUERY_INTERVAL=5,
        **{name: os.environ.get(name, "") for name in ROUTER_SETTINGS},
        MPESA_ENV=os.environ.get("MPESA_ENV", "sandbox"),
        **{name: os.environ.get(name, "") for name in MPESA_SETTINGS},
    )
    app.config.update(config or {})

    db.init_app(app)
    app.register_blueprint(api, url_prefix="/api")
    app.register_blueprint(payments, url_prefix="/api")
    app.register_blueprint(admin, url_prefix="/api")
    if app.config["ROUTER_URL"]:
        app.extensions["router"] = MikroTik(*(app.config[name] for name in ROUTER_SETTINGS))
    if all(app.config[name] for name in MPESA_SETTINGS):
        app.extensions["mpesa"] = Daraja(app.config)

    @app.get("/")
    def portal():
        return render_template("portal.html")

    @app.get("/admin")
    def admin_page():
        return render_template("admin.html")

    @app.errorhandler(HTTPException)
    def json_error(error):
        return jsonify(error=error.description), error.code

    return app
