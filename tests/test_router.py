from app import create_app
from app.router import TAG, MikroTik

ADMIN = {"X-Admin-Token": "t"}
MAC = "AA:BB:CC:DD:EE:FF"


class FakeRouter:
    allowed = set()

    def sync(self, allowed):
        self.allowed = allowed


def test_sync_only_touches_own_bindings():
    router = MikroTik("https://router", "u", "p")
    calls = []

    def call(method, path, payload=None):
        calls.append((method, path, payload))
        if method == "GET" and path.endswith("ip-binding"):
            return [{".id": "*1", "comment": TAG, "mac-address": "11:11:11:11:11:11"},
                    {".id": "*2", "comment": "office printer",
                     "mac-address": "22:22:22:22:22:22"}]
        return []

    router._call = call
    router.sync({MAC})
    deleted = [path for method, path, _ in calls if method == "DELETE"]
    assert deleted == ["/ip/hotspot/ip-binding/*1"]
    assert [p["mac-address"] for m, _, p in calls if m == "PUT"] == [MAC]


def test_redeem_grants_access_stacks_time_and_reports(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "t.db"), "ADMIN_TOKEN": "t"})
    router = app.extensions["router"] = FakeRouter()
    client = app.test_client()
    client.post("/api/packages", headers=ADMIN,
                json={"name": "1 Hour", "price_kes": 10, "duration_minutes": 60})
    codes = client.post("/api/vouchers", headers=ADMIN,
                        json={"package_id": 1, "count": 2}).get_json()["codes"]
    first, second = [client.post("/api/vouchers/redeem",
                                 json={"code": code, "mac_address": MAC}).get_json()
                     for code in codes]
    assert second["expires_at"] > first["expires_at"]
    assert router.allowed == {MAC}
    assert client.get("/api/admin/summary").status_code == 401
    summary = client.get("/api/admin/summary", headers=ADMIN).get_json()
    assert summary["active_devices"] == 1
    assert client.get("/admin").status_code == 200
