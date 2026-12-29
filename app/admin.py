from datetime import datetime, timedelta, timezone

from flask import Blueprint, current_app, jsonify

from .access import active_grants
from .db import get_db
from .mpesa import EAT
from .routes import admin_only

admin = Blueprint("admin", __name__)


@admin.get("/admin/summary")
@admin_only
def summary():
    db = get_db()
    midnight = datetime.now(EAT).replace(hour=0, minute=0, second=0, microsecond=0)
    revenue = ("SELECT COALESCE(SUM(amount_kes), 0) FROM orders "
               "WHERE status = 'paid' AND created_at >= ?")
    recent = db.execute(
        "SELECT phone, amount_kes, status, created_at FROM orders "
        "ORDER BY created_at DESC LIMIT 20").fetchall()
    return jsonify(
        revenue_today=db.execute(revenue, (midnight.timestamp(),)).fetchone()[0],
        revenue_total=db.execute(revenue, (0,)).fetchone()[0],
        active_devices=len(active_grants()),
        router_configured="router" in current_app.extensions,
        recent_payments=[dict(row) for row in recent],
    )
