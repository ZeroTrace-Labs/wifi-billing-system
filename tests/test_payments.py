import pytest

from app import create_app

ADMIN = {"X-Admin-Token": "test-token"}
ORDER = {"package_id": 1, "phone": "0712 345 678", "mac_address": "AA:BB:CC:DD:EE:FF"}


class FakeMpesa:
    result = "pending"

    def stk_push(self, phone, amount, reference):
        self.sent = (phone, amount)
        return "checkout-1"

    def query(self, checkout_id):
        return self.result


@pytest.fixture
def setup(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "t.db"), "ADMIN_TOKEN": "test-token",
                      "CALLBACK_SECRET": "s3cret", "QUERY_INTERVAL": 0})
    fake = app.extensions["mpesa"] = FakeMpesa()
    client = app.test_client()
    client.post("/api/packages", headers=ADMIN,
                json={"name": "1 Day", "price_kes": 50, "duration_minutes": 1440})
    return client, fake


def status(client, order_id):
    return client.get(f"/api/orders/{order_id}").get_json()


def test_server_sets_price(setup):
    client, fake = setup
    assert client.post("/api/orders", json={**ORDER, "amount": 1}).status_code == 201
    assert fake.sent == ("254712345678", 50)


def test_forged_callback_grants_nothing(setup):
    client, _ = setup
    order_id = client.post("/api/orders", json=ORDER).get_json()["order_id"]
    forged = {"Body": {"stkCallback": {"CheckoutRequestID": "checkout-1",
                                       "ResultCode": 0}}}
    assert client.post("/api/mpesa/callback/wrong", json=forged).status_code == 404
    client.post("/api/mpesa/callback/s3cret", json=forged)
    assert status(client, order_id)["status"] == "pending"


def test_confirmed_payment_granted_once(setup):
    client, fake = setup
    order_id = client.post("/api/orders", json=ORDER).get_json()["order_id"]
    fake.result = "paid"
    first = status(client, order_id)
    assert first["status"] == "paid"
    assert status(client, order_id) == first


def test_repeat_request_blocked(setup):
    client, _ = setup
    client.post("/api/orders", json=ORDER)
    assert client.post("/api/orders", json=ORDER).status_code == 429


def test_bad_phone_and_portal(setup):
    client, _ = setup
    assert client.post("/api/orders",
                       json={**ORDER, "phone": "123"}).status_code == 400
    assert client.get("/").status_code == 200
