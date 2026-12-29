"""Minimal Safaricom Daraja client for M-Pesa Express (STK Push), PayBill only."""
import base64
import json
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

EAT = timezone(timedelta(hours=3))
HOSTS = {
    "sandbox": "https://sandbox.safaricom.co.ke",
    "production": "https://api.safaricom.co.ke",
}
# Result codes treated as final failures. Anything else unknown stays pending.
FAILED_CODES = {"1", "1032", "1037", "2001"}


class MpesaError(Exception):
    pass


class Daraja:
    def __init__(self, config):
        self.base = HOSTS[config["MPESA_ENV"]]
        self.key = config["MPESA_CONSUMER_KEY"]
        self.secret = config["MPESA_CONSUMER_SECRET"]
        self.shortcode = config["MPESA_SHORTCODE"]
        self.passkey = config["MPESA_PASSKEY"]
        self.callback_url = (config["PUBLIC_URL"].rstrip("/")
                             + "/api/mpesa/callback/" + config["CALLBACK_SECRET"])

    def _send(self, path, headers, payload=None):
        data = None if payload is None else json.dumps(payload).encode()
        request = urllib.request.Request(self.base + path, data=data, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            raise MpesaError("M-Pesa request failed") from error

    def _post(self, path, payload):
        basic = base64.b64encode(f"{self.key}:{self.secret}".encode()).decode()
        token = self._send("/oauth/v1/generate?grant_type=client_credentials",
                           {"Authorization": "Basic " + basic}).get("access_token")
        if not token:
            raise MpesaError("No access token")
        stamp = datetime.now(EAT).strftime("%Y%m%d%H%M%S")
        password = base64.b64encode(
            f"{self.shortcode}{self.passkey}{stamp}".encode()).decode()
        payload = {"BusinessShortCode": self.shortcode, "Password": password,
                   "Timestamp": stamp, **payload}
        return self._send(path, {"Authorization": "Bearer " + token,
                                 "Content-Type": "application/json"}, payload)

    def stk_push(self, phone, amount, reference):
        result = self._post("/mpesa/stkpush/v1/processrequest", {
            "TransactionType": "CustomerPayBillOnline",
            "Amount": amount,
            "PartyA": phone,
            "PartyB": self.shortcode,
            "PhoneNumber": phone,
            "CallBackURL": self.callback_url,
            "AccountReference": reference,
            "TransactionDesc": "WiFi",
        })
        if str(result.get("ResponseCode")) != "0" or not result.get("CheckoutRequestID"):
            raise MpesaError("STK push rejected")
        return result["CheckoutRequestID"]

    def query(self, checkout_id):
        """Return 'paid', 'failed' or 'pending', as reported by Safaricom."""
        result = self._post("/mpesa/stkpushquery/v1/query",
                            {"CheckoutRequestID": checkout_id})
        code = str(result.get("ResultCode"))
        if code == "0":
            return "paid"
        return "failed" if code in FAILED_CODES else "pending"
