# Compensation Statement Suite — Streamlit Dashboard

## IMPORTANT — Demo Auth Only

> **This application uses a local bcrypt-based authenticator backed by a SQLite
> database. This is a PROOF-OF-CONCEPT authentication implementation and is NOT
> suitable for real employee compensation data on any public or shared hosting
> environment.**
>
> For a production deployment, replace `LocalBcryptAuthenticator` with an
> OIDC/Entra ID authenticator and serve behind your organisation's SSO gateway.

---

## Quick Start

```bash
# 1. Seed the database (from project root)
python data/seed.py

# 2. Install dependencies
pip install -r apps/streamlit/requirements.txt

# 3. Copy and edit env
cp apps/streamlit/.env.example apps/streamlit/.env

# 4. Run
streamlit run apps/streamlit/app.py
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `ALLOW_PASSWORD_CHANGE` | `true` | Enable the password-change screen |
| `DB_PATH` | `../../comp.db` | Path to SQLite database |

## Features

- Secure login with bcrypt password hashing
- SHA-256 temporary passwords (from seed) upgraded to bcrypt on first login
- Account lockout after 5 failed attempts (15-minute timeout)
- Forced password change on first login
- Four dashboard views: Overview, KPI Evolution, Bonus Ledger, Total Comp Breakdown
- All data routed through `core/access.py` — no direct SQL in the UI layer
