# WiFi Billing System

A web platform for selling and managing paid WiFi access: customers pick a package, pay, and get connected automatically.

> **Status:** Early development.

## Working now

- Internet packages (create and list)
- Voucher codes, single use, with an expiry time
- Admin endpoints protected by a token

## Planned

- Captive portal for customers
- M-Pesa STK Push payments (Daraja API)
- MikroTik router integration (grants and removes access)
- Admin dashboard
- Rate limiting on voucher redemption

## Tech stack

Python, Flask, SQLite. PostgreSQL, React and Tailwind CSS are planned.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export ADMIN_TOKEN=your-secret  # PowerShell: $env:ADMIN_TOKEN="your-secret"
python run.py
python -m pytest
```

## API

| Method | Path | Admin |
|---|---|---|
| GET | `/api/health` | No |
| GET | `/api/packages` | No |
| POST | `/api/packages` | Yes |
| POST | `/api/vouchers` | Yes |
| POST | `/api/vouchers/redeem` | No |

Admin requests send the token in the `X-Admin-Token` header.

## Security

API keys, router passwords and database credentials belong in a `.env` file and must never be committed.

## Author

Sri Sushmita Dasari
