import sqlite3

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS packages (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    price_kes INTEGER NOT NULL CHECK (price_kes > 0),
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0)
);
CREATE TABLE IF NOT EXISTS vouchers (
    code TEXT PRIMARY KEY,
    package_id INTEGER NOT NULL REFERENCES packages(id),
    mac_address TEXT,
    redeemed_at TEXT,
    expires_at TEXT
);
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    package_id INTEGER NOT NULL REFERENCES packages(id),
    phone TEXT NOT NULL,
    mac_address TEXT NOT NULL,
    amount_kes INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    checkout_id TEXT UNIQUE,
    created_at REAL NOT NULL,
    checked_at REAL NOT NULL DEFAULT 0,
    expires_at TEXT
);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        get_db().executescript(SCHEMA)
