"""MikroTik access control through the RouterOS v7 REST API.

Devices that have paid get a 'bypassed' hotspot IP binding tagged with TAG.
Only bindings carrying that tag are ever removed.
"""
import base64
import json
import ssl
import urllib.error
import urllib.request

TAG = "wifi-billing"
BINDINGS = "/ip/hotspot/ip-binding"
HOSTS = "/ip/hotspot/host"


class RouterError(Exception):
    pass


class MikroTik:
    def __init__(self, url, user, password, ca_file=None):
        if not url.startswith("https://"):
            raise ValueError("ROUTER_URL must start with https://")
        self.base = url.rstrip("/") + "/rest"
        token = base64.b64encode(f"{user}:{password}".encode()).decode()
        self.headers = {"Authorization": "Basic " + token,
                        "Content-Type": "application/json"}
        self.context = ssl.create_default_context(cafile=ca_file or None)

    def _call(self, method, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode()
        request = urllib.request.Request(self.base + path, data=data,
                                         headers=self.headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=10, context=self.context) as response:
                raw = response.read()
                return json.loads(raw) if raw else None
        except (urllib.error.URLError, OSError, ValueError) as error:
            raise RouterError("Router request failed") from error

    def sync(self, allowed):
        """Make the router's tagged bindings match the set of allowed MACs."""
        present = set()
        removed = set()
        for item in self._call("GET", BINDINGS):
            if item.get("comment") != TAG:
                continue
            mac = item.get("mac-address", "").upper()
            if mac in allowed:
                present.add(mac)
            else:
                self._call("DELETE", f"{BINDINGS}/{item['.id']}")
                removed.add(mac)
        added = allowed - present
        for mac in sorted(added):
            self._call("PUT", BINDINGS,
                       {"mac-address": mac, "type": "bypassed", "comment": TAG})
        # Drop the live host entry so the change applies straight away.
        changed = added | removed
        if changed:
            for host in self._call("GET", HOSTS):
                if host.get("mac-address", "").upper() in changed:
                    self._call("DELETE", f"{HOSTS}/{host['.id']}")
