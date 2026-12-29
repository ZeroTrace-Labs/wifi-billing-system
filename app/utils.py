import re
import time
from functools import wraps

from flask import abort, current_app, request

MAC_PATTERN = re.compile(r"([0-9A-F]{2}:){5}[0-9A-F]{2}")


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


def clean_mac(value):
    mac = str(value).strip().upper().replace("-", ":")
    if not MAC_PATTERN.fullmatch(mac):
        abort(400, "A valid mac_address is required")
    return mac


def rate_limit(limit, seconds):
    """Per-address limit, kept in memory (single server process only)."""
    def decorate(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            hits = current_app.extensions.setdefault("hits", {})
            key = (view.__name__, request.remote_addr)
            now = time.monotonic()
            recent = [t for t in hits.get(key, []) if now - t < seconds]
            if len(recent) >= limit:
                abort(429, "Too many attempts. Try again shortly")
            hits[key] = recent + [now]
            return view(*args, **kwargs)
        return wrapper
    return decorate
