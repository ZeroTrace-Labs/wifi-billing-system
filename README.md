# WiFi Billing System

A web platform for selling and managing paid WiFi access: customers pick a package, pay, and get connected automatically.

> **Status:** Early development.

## Working now

- Internet packages (create and list)
- Voucher codes, single use, with an expiry time
- Admin endpoints protected by a token
- Customer page at `/?mac=<device MAC>`
- M-Pesa STK Push (PayBill), priced by the server and confirmed with Safaricom
- Rate limits on payments and voucher redemption

M-Pesa has been tested with a fake gateway only, not yet against the Safaricom sandbox.

## Planned

- MikroTik router integration (grants and removes access)
- Admin dashboard
- Till (Buy Goods) payments

## Tech stack

Python, Flask, SQLite. PostgreSQL, React and Tailwind CSS are planned.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Set the variables listed in .env.example (the file is not loaded automatically)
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
| POST | `/api/orders` | No |
| GET | `/api/orders/<id>` | No |
| POST | `/api/mpesa/callback/<secret>` | No (secret address) |

Admin requests send the token in the `X-Admin-Token` header.

## Security

API keys, router passwords and database credentials belong in a `.env` file and must never be committed.

## Author

Sri Sushmita Dasari
