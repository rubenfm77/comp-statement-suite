# Compensation Statement Suite — FastAPI Backend

## Overview

This is the **production-intended** delivery path for the Compensation Statement
Suite. The Streamlit layer is a proof-of-concept; this FastAPI backend + React
frontend is the target architecture for a bank deployment.

## Quick Start (Local Dev)

```bash
# 1. Seed the database (from project root)
python data/seed.py

# 2. Install dependencies
pip install -r apps/api/requirements.txt

# 3. Copy and edit env
cp apps/api/.env.example apps/api/.env
# Edit JWT_SECRET to a strong random value even for dev

# 4. Run
uvicorn apps.api.main:app --reload --port 8000
```

The mock IdP allows login with any valid `employee_id` and password `"mock"`.
This is only active when `MOCK_IDP=true`.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `JWT_SECRET` | `change-me-in-production` | HS256 signing secret — **must** be changed |
| `MOCK_IDP` | `false` | Enable mock identity provider for local dev |
| `DB_PATH` | `../../comp.db` | Path to SQLite database |
| `ALLOWED_ORIGINS` | `http://localhost:5173` | CORS-allowed origins (comma-separated) |

## Authentication Architecture

### Current (Mock IdP)

The `MockIdP` class accepts `{"employee_id": "EMP0001", "password": "mock"}` and
issues a signed HS256 JWT. This is controlled by `MOCK_IDP=true` and must never
be enabled in production.

### Production (Entra ID Swap)

To switch to real OIDC via Microsoft Entra ID:

1. Replace `MockIdP.authenticate()` in `apps/api/auth.py` with an msal-based
   token exchange:
   ```python
   import msal
   app = msal.ConfidentialClientApplication(
       client_id=CLIENT_ID,
       client_credential=CLIENT_SECRET,
       authority=f"https://login.microsoftonline.com/{TENANT_ID}",
   )
   result = app.acquire_token_by_authorization_code(
       code=authorization_code,
       scopes=["User.Read"],
       redirect_uri=REDIRECT_URI,
   )
   ```
2. Extract `oid` or `preferred_username` from the token as `employee_id`.
3. Remove the `MOCK_IDP` flag entirely.
4. The `get_current_employee` FastAPI dependency already reads only from the JWT
   — no other changes needed.

## Security Model

- **JWT extraction only**: `get_current_employee` dependency extracts
  `employee_id` from the JWT `sub` claim. The employee_id is never read from
  request body or query parameters.
- **Access boundary**: all data calls go through `core/access.py`, which enforces
  per-employee isolation at the SQL level.
- **Audit log**: every endpoint that touches compensation data writes to the
  `access_log` table in SQLite. In production, move this sink to PostgreSQL or
  a dedicated audit service.
- **Rate limiting**: 60 requests/minute per IP via slowapi. Tighten in production.
- **Security headers**: X-Content-Type-Options, X-Frame-Options, Referrer-Policy
  on every response.

## Production Deployment Notes

- **Encryption at rest**: the SQLite DB must be replaced with an encrypted
  PostgreSQL instance (or Azure SQL with TDE enabled) for any real employee data.
- **Audit log destination**: move `_SQLiteAuditSink` to a write-only append log
  in PostgreSQL or Azure Monitor — the SQLite audit table is suitable only for
  the POC.
- **Secrets management**: `JWT_SECRET` must come from Azure Key Vault or
  equivalent, not an `.env` file.
- **Deployment**: run behind the bank's API gateway / reverse proxy (nginx,
  Azure API Management). Never expose the FastAPI process directly to the internet.
- **TLS**: enforce HTTPS at the gateway layer; the app itself should only bind
  to localhost.
