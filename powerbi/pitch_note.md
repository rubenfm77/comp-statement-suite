# Option Comparison & Pitch Note

## One-Page Summary for the Decision Makers

This POC demonstrates three delivery options for the Compensation Statement.
The core business logic — deferred-bonus math, YoY deltas, earned-vs-paid
reconciliation — is **identical across all three** (written once in `core/`
and proven by 39 automated tests). What differs is the delivery layer:
who authenticates users, where the data sits, and what licence is needed.

---

## Comparison Matrix

| Dimension | Streamlit POC | FastAPI + React | Power BI + RLS |
|---|---|---|---|
| **Purpose** | Demo / internal pilot | Full production web app | Production BI (recommended) |
| **Auth** | bcrypt local passwords | OIDC/JWT (Entra ID ready) | Entra ID SSO via `USERPRINCIPALNAME()` |
| **Passwords stored?** | Yes (bcrypt in SQLite) | No (delegated to IdP) | **No** (SSO only) |
| **Per-user isolation** | `core/access.py` + session | `core/access.py` + JWT | Power BI RLS + Entra ID |
| **Audit log** | None | Yes (SQLite `access_log`) | Power BI activity log (Service) |
| **Hosting** | Streamlit Cloud (free) | Bank infra / cloud VM | Power BI Service |
| **Infrastructure cost** | €0 (free tier) | VM + SSL + CI/CD | €0 (uses existing PBI licences) |
| **Per-user licence cost** | €0 | €0 | Pro: ~€9/user/month |
| **Build effort** | 1–2 days | 1–2 weeks | 2–3 days (Desktop + publish) |
| **DPO / security review risk** | High — custom passwords | Medium — standard OIDC | **Low** — identity = bank's own SSO |
| **Works-council risk** | High | Medium | **Low** — no new system, same IdP |
| **Offline / no-internet** | No | No | Yes (Desktop only) |
| **Scheduled refresh** | On demand (rebuild DB) | CI/CD pipeline | Power BI Service (daily/hourly) |
| **Export risk (salary leak)** | Medium | Low (server-side filter) | Disable export in Service settings |
| **Maturity for real data** | ❌ Not recommended | ✅ With hardening | ✅ Immediately |

---

## Recommendation

**Lead the pitch with Power BI + RLS.**

Reasons:
1. **Identity is free**: `USERPRINCIPALNAME()` maps directly to Entra ID — the
   bank already manages those identities. No new password system is introduced.
2. **DPO conversation is short**: "Salary data stays inside the bank's Power BI
   Service tenant, access controlled by the same SSO that controls Outlook."
3. **Works-council is simpler**: no new HR system, no new vendor, no new
   software installation for employees — just a link in their email.
4. **Fastest to production**: Desktop + publish + RLS role assignment = one day.
   The data model and DAX are documented in `powerbi/` and ready to copy.
5. **Existing licences**: if executives already have Pro licences (common in
   banks), the incremental cost is zero.

**Frame the pitch as:**
> "Here is the secure production path using your existing Microsoft stack.
> Here is the POC on fictional data showing it works.
> Here is why it needs a proper licence and a data-protection sign-off
> before we load real salaries."

Getting the DPO nod early — before writing real data — is faster than retrofitting
a custom system after the fact.

---

## If Power BI is rejected (licence budget refused)

Fall back to **FastAPI + React** with Entra ID OIDC:
- Replace `MockIdP` with `msal.ConfidentialClientApplication`
- Add encryption at rest on the database (SQLCipher or Postgres with TDE)
- Move audit log to a durable store (Postgres, Azure Monitor)
- Deploy behind the bank's reverse proxy (NGINX + mTLS)
- Get a penetration test before go-live

The Streamlit POC is **not suitable for real salary data on any public host**.
It uses bcrypt local passwords — functional for a demo, inadequate for production
compensation data under GDPR.

---

## Timeline Estimate

| Phase | Duration |
|---|---|
| DPO / works-council approval | 2–4 weeks (not in our control) |
| Power BI model + RLS + publish | 1–2 days |
| Data pipeline (real data → Power BI dataset) | 3–5 days |
| UAT with 2–3 test users | 1 week |
| Full rollout | 1 day |

**Total from approval to go-live: ~2–3 weeks** (assuming Pro licences exist).
