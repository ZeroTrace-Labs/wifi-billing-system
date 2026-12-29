import re
import secrets
import time

from flask import Blueprint, abort, current_app, jsonify

from .access import next_expiry, sync_router
from .db import get_db
from .mpesa import MpesaError
from .utils import body, clean_mac, positive_int, rate_limit

payments = Blueprint("payments", __name__)


def clean_phone(value):
    phone = re.sub(r"[\s+-]", "", str(value))
    if phone.startswith("0"):
        phone = "254" + phone[1:]
    if not re.fullmatch(r"254[17][0-9]{8}", phone):
        abort(400, "Enter a Safaricom number like 0712345678")
    return phone


def gateway():
    client = current_app.extensions.get("mpesa")
    if client is None:
        abort(503, "M-Pesa is not configured")
    return client


def refresh(order_id):
    """Ask Safaricom about an unpaid order and grant access at most once."""
    db = get_db()
    now = time.time()
    with db:
        # Claim the check so that polling cannot flood Safaricom.
        claimed = db.execute(
            "UPDATE orders SET checked_at = ? WHERE id = ? AND status = 'pending' "
            "AND checkout_id IS NOT NULL AND checked_at <= ?",
            (now, order_id, now - current_app.config["QUERY_INTERVAL"]))
    if claimed.rowcount != 1:
        return
    order = db.execute(
        "SELECT o.checkout_id, o.mac_address, p.duration_minutes FROM orders o "
        "JOIN packages p ON p.id = o.package_id WHERE o.id = ?", (order_id,)).fetchone()
    try:
        status = gateway().query(order["checkout_id"])
    except MpesaError:
        return
    expires = None
    if status == "paid":
        expires = next_expiry(order["mac_address"], order["duration_minutes"])
    with db:
        db.execute("UPDATE orders SET status = ?, expires_at = ? "
                   "WHERE id = ? AND status = 'pending'", (status, expires, order_id))
    if status == "paid":
        sync_router()


def refresh_recent():
    """Settle payments whose customer closed the page before confirmation."""
    if "mpesa" not in current_app.extensions:
        return
    rows = get_db().execute(
        "SELECT id FROM orders WHERE status = 'pending' AND created_at > ? "
        "ORDER BY checked_at LIMIT 10", (time.time() - 3600,)).fetchall()
    for row in rows:
        refresh(row["id"])


@payments.post("/orders")
@rate_limit(5, 60)
def create_order():
    data = body()
    package_id = positive_int(data, "package_id", 2**31)
    phone = clean_phone(data.get("phone", ""))
    mac = clean_mac(data.get("mac_address", ""))
    client = gateway()

    db = get_db()
    # The price always comes from the database, never from the customer.
    package = db.execute("SELECT price_kes FROM packages WHERE id = ?",
                         (package_id,)).fetchone()
    if package is None:
        abort(404, "Package not found")

    now = time.time()
    order_id = secrets.token_urlsafe(24)
    with db:
        inserted = db.execute(
            "INSERT INTO orders (id, package_id, phone, mac_address, amount_kes, created_at) "
            "SELECT ?, ?, ?, ?, ?, ? WHERE NOT EXISTS (SELECT 1 FROM orders "
            "WHERE phone = ? AND status = 'pending' AND created_at > ?)",
            (order_id, package_id, phone, mac, package["price_kes"], now, phone, now - 60))
    if inserted.rowcount != 1:
        abort(429, "A payment request was just sent. Wait a minute and try again")

    try:
        checkout_id = client.stk_push(phone, package["price_kes"], "WIFI")
    except MpesaError:
        with db:
            db.execute("UPDATE orders SET status = 'failed' WHERE id = ?", (order_id,))
        abort(502, "M-Pesa could not start the payment. Try again")
    with db:
        db.execute("UPDATE orders SET checkout_id = ? WHERE id = ?",
                   (checkout_id, order_id))
    return jsonify(order_id=order_id, status="pending"), 201


@payments.get("/orders/<order_id>")
def order_status(order_id):
    refresh(order_id)
    order = get_db().execute("SELECT status, expires_at FROM orders WHERE id = ?",
                             (order_id,)).fetchone()
    if order is None:
        abort(404, "Order not found")
    return jsonify(dict(order))


@payments.post("/mpesa/callback/<secret>")
def mpesa_callback(secret):
    expected = current_app.config["CALLBACK_SECRET"]
    if not expected or not secrets.compare_digest(secret.encode(), expected.encode()):
        abort(404)
    # The callback body is only a hint: payment is confirmed with Safaricom.
    try:
        checkout_id = body()["Body"]["stkCallback"]["CheckoutRequestID"]
    except (KeyError, TypeError):
        abort(400, "Unexpected callback")
    order = get_db().execute("SELECT id FROM orders WHERE checkout_id = ?",
                             (str(checkout_id),)).fetchone()
    if order:
        refresh(order["id"])
    return jsonify(ResultCode=0, ResultDesc="Accepted")
