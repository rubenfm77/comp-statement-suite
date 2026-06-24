# Compensation Statement Suite — React Frontend

## Overview

React 18 + TypeScript + Vite frontend that pairs with `apps/api/` (FastAPI).
This is the production-intended UI path for the Compensation Statement Suite.

## Quick Start

```bash
# Prerequisites: Node.js >= 18
cd apps/web
cp .env.example .env
npm install
npm run dev
# Opens at http://localhost:5173
```

The API must be running on `http://localhost:8000` (see `apps/api/README.md`).

## Key Security Properties

### JWT in Memory Only

The JWT returned by `/auth/token` is stored **exclusively in React state**
(via `AuthContext`). It is **never** written to `localStorage`, `sessionStorage`,
or any cookie. This means:
- XSS cannot steal the token from storage.
- The token is lost on page refresh — the user must re-authenticate.
- In production, integrate with the Entra ID MSAL library to handle token
  acquisition and silent refresh transparently.

### Never Trust Client-Supplied Identity

The `employee_id` is embedded in the JWT by the server at login time. All API
calls attach the JWT via the `Authorization: Bearer` header. The FastAPI backend
extracts `employee_id` only from the JWT — never from request body or query
params. The frontend does not pass `employee_id` to any data endpoint.

### All Filtering Server-Side

The frontend receives only the authenticated user's own data. There are no
client-side filters that restrict which employee's data is displayed — the
server enforces this via `core/access.py`.

## Production: Entra ID Swap

To connect to Microsoft Entra ID instead of the mock IdP:

1. Install `@azure/msal-browser` and `@azure/msal-react`.
2. Wrap the app in `<MsalProvider>`.
3. Replace the `login()` call in `Login.tsx` with `useMsal().instance.loginRedirect()`.
4. On the redirect callback, extract the Entra ID token and exchange it for an
   app JWT via `POST /auth/token` (or use the Entra token directly if the API
   validates it).
5. Update `AuthContext` to use MSAL's `acquireTokenSilent` for auto-refresh.

```tsx
// Example MSAL redirect login
import { useMsal } from "@azure/msal-react";

const { instance } = useMsal();
instance.loginRedirect({
  scopes: ["openid", "profile", "email"],
});
```

## Architecture

```
src/
  main.tsx               — React root
  App.tsx                — Router + AuthProvider
  contexts/
    AuthContext.tsx       — JWT in memory, login/logout, auto-expire timer
  pages/
    Login.tsx            — SSO-style login form
    Dashboard.tsx        — 4-view dashboard (Overview, KPI, Bonus, Breakdown)
  components/
    MetricCard.tsx       — KPI card with YoY delta chip
    CompChart.tsx        — Line/stacked bar chart (recharts)
    BonusLedger.tsx      — Earned vs paid + deferred schedule
  api/
    client.ts            — Axios instance with Authorization header
    compensation.ts      — Typed API calls
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8000` | FastAPI backend URL |

The Vite dev server proxies `/api` to `http://localhost:8000` to avoid CORS
issues during local development.
