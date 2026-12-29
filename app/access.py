"""Who should currently have internet access."""
from datetime import datetime, timedelta, timezone

from flask import current_app

from .db import get_db
from .router import RouterError

GRANTS = ("SELECT mac_address, expires_at FROM vouchers WHERE expires_at IS NOT NULL "
          "UNION ALL "
          "SELECT mac_address, expires_at FROM orders WHERE status = 'paid'")


def active_grants():
    """Return {mac: latest expiry} for every device with unexpired access."""
    now = datetime.now(timezone.utc)
    active = {}
    for row in get_db().execute(GRANTS):
        expires = datetime.fromisoformat(row["expires_at"])
        if expires > now:
            mac = row["mac_address"]
            active[mac] = max(expires, active.get(mac, expires))
    return active


def next_expiry(mac, minutes):
    """Buying again adds time on top of what the device already has."""
    start = active_grants().get(mac, datetime.now(timezone.utc))
    return (start + timedelta(minutes=minutes)).isoformat()


def sync_router():
    router = current_app.extensions.get("router")
    if router is None:
        return
    try:
        router.sync(set(active_grants()))
    except RouterError:
        current_app.logger.warning("Router sync failed; it will be retried")
