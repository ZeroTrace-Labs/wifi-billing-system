import pytest

from app import create_app

ADMIN = {"X-Admin-Token": "test-token"}
PACKAGE = {"name": "1 Hour", "price_kes": 10, "duration_minutes": 60}
MAC = "AA:BB:CC:DD:EE:FF"


@pytest.fixture
def client(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "t.db"), "ADMIN_TOKEN": "test-token"})
    return app.test_client()


def make_voucher(client):
    package = client.post("/api/packages", json=PACKAGE, headers=ADMIN).get_json()
    response = client.post("/api/vouchers", headers=ADMIN,
                           json={"package_id": package["id"], "count": 1})
    return response.get_json()["codes"][0]


def test_health(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}


def test_admin_token_required(client):
    assert client.post("/api/packages", json=PACKAGE).status_code == 401


def test_create_and_list_package(client):
    assert client.post("/api/packages", json=PACKAGE, headers=ADMIN).status_code == 201
    assert client.post("/api/packages", json=PACKAGE, headers=ADMIN).status_code == 409
    assert client.get("/api/packages").get_json()[0]["name"] == "1 Hour"


def test_bad_price_rejected(client):
    response = client.post("/api/packages", headers=ADMIN,
                           json={**PACKAGE, "price_kes": -5})
    assert response.status_code == 400


def test_voucher_works_only_once(client):
    code = make_voucher(client)
    payload = {"code": code.lower(), "mac_address": MAC}
    assert client.post("/api/vouchers/redeem", json=payload).status_code == 200
    assert client.post("/api/vouchers/redeem", json=payload).status_code == 409


def test_unknown_voucher_and_bad_mac(client):
    assert client.post("/api/vouchers/redeem",
                       json={"code": "NOPE", "mac_address": MAC}).status_code == 404
    assert client.post("/api/vouchers/redeem",
                       json={"code": "NOPE", "mac_address": "x"}).status_code == 400
