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
- MikroTik access control with automatic expiry ([setup](router/README.md))
- Admin dashboard at `/admin`
- Buying again adds time to the current access

M-Pesa and the router have been tested with fakes only, not yet against the Safaricom sandbox or a real router.

## Planned

- Production server and HTTPS deployment guide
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

## Credits

Feature ideas were informed by
[DenisTec](https://github.com/zhancompusat/DenisTec-wifi-billing-system),
[jasiri_wifi_billing](https://github.com/Frost-bit-star/jasiri_wifi_billing) and
[mpesa-based-wifi-billing](https://github.com/Frost-bit-star/mpesa-based-wifi-billing).
The code here is written independently.

## Security

API keys, router passwords and database credentials belong in a `.env` file and must never be committed.

## Author

Sri Sushmita Dasari
