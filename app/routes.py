import hmac
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import Blueprint, abort, current_app, jsonify, request

from .db import get_db

api = Blueprint("api", __name__)

MAC_PATTERN = re.compile(r"^([0-9A-F]{2}:){5}[0-9A-F]{2}$")
# No 0/O or 1/I, so printed codes are easy to type.
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def admin_only(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = current_app.config["ADMIN_TOKEN"]
        given = request.headers.get("X-Admin-Token", "")
        if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
            abort(401, "Admin token required")
        return view(*args, **kwargs)

    return wrapper


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Send a JSON object")
    return data


def positive_int(data, field, maximum):
    value = data.get(field)
    if type(value) is not int or not 0 < value <= maximum:
        abort(400, f"{field} must be a whole number from 1 to {maximum}")
    return value


@api.get("/health")
def health():
    return jsonify(status="ok")


@api.get("/packages")
def list_packages():
    rows = get_db().execute("SELECT * FROM packages ORDER BY price_kes").fetchall()
    return jsonify([dict(row) for row in rows])


@api.post("/packages")
@admin_only
def create_package():
    data = body()
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        abort(400, "name is required")
    name = name.strip()
    price = positive_int(data, "price_kes", 1_000_000)
    minutes = positive_int(data, "duration_minutes", 525_600)

    db = get_db()
    try:
        with db:
            cursor = db.execute(
                "INSERT INTO packages (name, price_kes, duration_minutes) VALUES (?, ?, ?)",
                (name, price, minutes),
            )
    except sqlite3.IntegrityError:
        abort(409, "A package with that name already exists")
    return jsonify(id=cursor.lastrowid, name=name, price_kes=price,
                   duration_minutes=minutes), 201


@api.post("/vouchers")
@admin_only
def create_vouchers():
    data = body()
    package_id = positive_int(data, "package_id", 2**31)
    count = positive_int(data, "count", 500)

    db = get_db()
    if not db.execute("SELECT 1 FROM packages WHERE id = ?", (package_id,)).fetchone():
        abort(404, "Package not found")

    codes = ["".join(secrets.choice(CODE_ALPHABET) for _ in range(10))
             for _ in range(count)]
    with db:
        db.executemany("INSERT INTO vouchers (code, package_id) VALUES (?, ?)",
                       [(code, package_id) for code in codes])
    return jsonify(codes=codes), 201


@api.post("/vouchers/redeem")
def redeem_voucher():
    data = body()
    code = str(data.get("code", "")).strip().upper()
    mac = str(data.get("mac_address", "")).strip().upper().replace("-", ":")
    if not MAC_PATTERN.match(mac):
        abort(400, "A valid mac_address is required")

    db = get_db()
    voucher = db.execute(
        "SELECT p.duration_minutes FROM vouchers v "
        "JOIN packages p ON p.id = v.package_id WHERE v.code = ?",
        (code,),
    ).fetchone()
    if voucher is None:
        abort(404, "Voucher not found")

    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=voucher["duration_minutes"])
    with db:
        # The IS NULL condition stops one voucher being used twice.
        updated = db.execute(
            "UPDATE vouchers SET mac_address = ?, redeemed_at = ?, expires_at = ? "
            "WHERE code = ? AND redeemed_at IS NULL",
            (mac, now.isoformat(), expires.isoformat(), code),
        )
    if updated.rowcount != 1:
        abort(409, "Voucher already used")
    return jsonify(mac_address=mac, expires_at=expires.isoformat())
