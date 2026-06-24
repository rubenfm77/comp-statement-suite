# 📊 Compensation Statement Suite

[![Python](https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Power BI](https://img.shields.io/badge/Power%20BI-RLS-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)](https://powerbi.microsoft.com/)
[![bcrypt](https://img.shields.io/badge/Auth-bcrypt-6DB33F?style=for-the-badge&logo=springsecurity&logoColor=white)]()
[![No DB](https://img.shields.io/badge/Data-CSV%20only-lightgrey?style=for-the-badge&logo=files&logoColor=black)]()

**Three delivery options for an HR Compensation Self-Service Portal** — one shared core, zero external dependencies.

| Layer | Live |
|---|---|
| 🟠 Streamlit POC | **[comp-statement-suite.streamlit.app](https://comp-statement-suite-k56tsnqbfthkv4yym3kimc.streamlit.app/)** |
| 🔵 React SPA | **[comp-statement-suite.vercel.app](https://comp-statement-suite.vercel.app/)** |
| 🟡 Power BI HTML | **[Open dashboard](https://htmlpreview.github.io/?https://github.com/rubenfm77/comp-statement-suite/blob/main/powerbi/dashboard.html)** |

All 200 employees are synthetic (generated with `numpy` seed 42 + `Faker`). No real salaries, people, or organisations.

---

## 🎯 What This Demonstrates

A bank employee needs to see their own compensation statement — base salary, bonus, equity, and three forward-looking scenarios — without emailing HR for a spreadsheet. This repo shows three architecturally distinct ways to deliver that, all reading from the same CSV files through the same Python core.

---

## 🗂️ Repo Structure

```
comp-statement-suite/
├── core/
│   ├── data/
│   │   ├── generate_fake.py        # Synthetic data generator (seed 42)
│   │   ├── fake_employees.csv      # 200 employees
│   │   └── fake_comp_scenarios.csv # 600 rows (3 scenarios × 200 employees)
│   ├── auth/
│   │   ├── seed_users.py           # 10 demo users, bcrypt-hashed
│   │   ├── fake_users.csv          # Hashes only — no plaintext
│   │   └── verify.py               # verify_password() — used by all 3 layers
│   └── loader.py                   # Single access point for CSV data
│
├── apps/
│   ├── streamlit/                  # Layer 1 — Streamlit POC
│   │   └── app.py
│   ├── api/                        # Layer 2a — FastAPI REST backend
│   │   └── main.py
│   └── web/                        # Layer 2b — React + TypeScript SPA
│       └── src/…
│
├── powerbi/                        # Layer 3 — Power BI layer
│   ├── dashboard.html              # ← standalone HTML dashboard (open in browser)
│   ├── data_model.md               # Star schema
│   ├── rls_spec.md                 # USERPRINCIPALNAME() RLS
│   ├── dax_measures.md             # All DAX measures
│   ├── power_query.md              # M code for data transforms
│   └── pitch_note.md               # Option comparison + recommendation
│
└── DEMO_CREDENTIALS.md             # Demo usernames + shared password
```

---

## 🔐 Auth & Data — Zero External Services

```
core/data/fake_employees.csv        ← pandas + numpy, seed 42
core/data/fake_comp_scenarios.csv   ← base / target / stretch per employee
core/auth/fake_users.csv            ← bcrypt hashes only, no plaintext
        │
        ▼
core/loader.py          ← read-only DataFrames, filtering helpers
core/auth/verify.py     ← verify_password(username, password) → AuthUser | None
        │
        ├── apps/streamlit/app.py   — Streamlit session, role-based pages
        ├── apps/api/main.py        — FastAPI, opaque token, role guards
        └── apps/web/               — React SPA consuming FastAPI
```

No database. No API keys. No network calls. Data lives in two CSVs, auth in one.

---

## 🚀 Quick Start

### Prerequisites

```bash
pip install pandas numpy bcrypt faker streamlit fastapi uvicorn
# Data already generated — CSVs are committed to the repo
```

### Regenerate data (optional)

```bash
python core/data/generate_fake.py   # recreates fake_employees.csv + fake_comp_scenarios.csv
python core/auth/seed_users.py      # recreates fake_users.csv
python core/auth/verify.py          # smoke-test: Login OK: admin (admin) -> employee EMP0001
```

### 🟠 Layer 1 — Streamlit POC

🔴 **Live:** https://comp-statement-suite-k56tsnqbfthkv4yym3kimc.streamlit.app/

```bash
python -m streamlit run apps/streamlit/app.py
# http://localhost:8501
# Username: admin   Password: CompSuite2025!
```

### 🔵 Layer 2 — FastAPI + React

🟣 **Live (demo mode — bundled data, no backend):** https://comp-statement-suite.vercel.app/

```bash
# Backend
uvicorn apps.api.main:app --reload --port 8000
# http://localhost:8000/docs

# Frontend (new terminal)
cd apps/web && npm install && npm run dev
# http://localhost:5173
# Username: admin   Password: CompSuite2025!
```

### 🟡 Layer 3 — Power BI

🟡 **Live HTML dashboard (no install):** https://htmlpreview.github.io/?https://github.com/rubenfm77/comp-statement-suite/blob/main/powerbi/dashboard.html

The HTML dashboard (`powerbi/dashboard.html`) is a self-contained file with all 200 employees embedded — open it in any browser, zero dependencies. It includes 4 interactive tabs: Overview KPIs, Department Analysis, Employee Lookup, and Scenario Planning.

To build the actual `.pbix` file in Power BI Desktop:
1. Load `core/data/fake_employees.csv` and `fake_comp_scenarios.csv` via Power Query (see `powerbi/power_query.md`)
2. Build the star schema from `powerbi/data_model.md`
3. Paste DAX measures from `powerbi/dax_measures.md`
4. Configure RLS per `powerbi/rls_spec.md`

---

## 📊 Three-Option Comparison

| Dimension | 🟠 Streamlit POC | 🔵 FastAPI + React | 🟡 Power BI + RLS |
|---|---|---|---|
| **Purpose** | Fastest demo | Full-stack web app | Enterprise BI (recommended) |
| **Auth** | bcrypt CSV hashes | bcrypt CSV → opaque token | Entra ID SSO only |
| **Passwords stored?** | Hashes (CSV) | Hashes (CSV) | **No** — SSO only |
| **Per-user data isolation** | `core/loader` + session role | `core/loader` + role guard | Power BI RLS (`USERPRINCIPALNAME()`) |
| **Hosting** | Streamlit Cloud | Any server / cloud | Power BI Service |
| **Licence cost** | Free | Free (self-host) | ~€9/user/month (Pro) |
| **Build effort** | 1 day | 3–5 days | 1–2 days |
| **External dependencies** | None | None | Power BI Desktop + Service |
| **Real-data ready?** | No — demo only | With hardening | Yes, immediately |

Full rationale in `powerbi/pitch_note.md`.

---

## 👤 Demo Credentials

All accounts share password `CompSuite2025!`

| Username | Role | Sees |
|---|---|---|
| `admin` | admin | All employees + all comp data |
| `hr.manager` | hr | All employees + all comp data |
| `alice.manager` | manager | Own data + direct reports (names only) |
| `bob.employee` | employee | Own data only |

Full list in `DEMO_CREDENTIALS.md`.

---

## 📐 Data Schema

### fake_employees.csv (200 rows)

| Field | Description |
|---|---|
| `employee_id` | EMP0001 – EMP0200 |
| `name` | Faker-generated (seed 42) |
| `department` | 10 departments |
| `level` | A / B / C / D / E (analyst → MD) |
| `region` | 10 global offices |
| `hire_year` | 2010–2024 |
| `base_salary` | Level-scaled EUR, rounded to €500 |
| `bonus` | % of base, scaled by level |
| `equity` | % of base, scaled by level (0 for level A) |
| `total_comp` | base + bonus + equity |
| `manager_id` | FK → employee_id of direct manager |

### fake_comp_scenarios.csv (600 rows — 3 per employee)

| Scenario | Salary | Bonus | Equity |
|---|---|---|---|
| `base` | Current | Current | Current |
| `target` | +5% | +15% | +20% |
| `stretch` | +12% | +40% | +60% |

---

## 📖 Glossary

| Term | Definition |
|---|---|
| **Total Comp** | The full value of an employee's package: base salary + bonus + equity |
| **Base Salary** | Fixed annual gross pay, independent of performance |
| **Bonus** | Variable pay tied to individual and firm performance, paid annually |
| **Equity** | Restricted stock or options vesting over time; zero for Band A |
| **Level (Band)** | Seniority tier: A (Analyst) → B (Associate) → C (Manager) → D (Director/VP) → E (MD/C-suite) |
| **Scenario** | A forward-looking compensation model: Base (current), Target (moderate uplift), Stretch (top-quartile uplift) |
| **RLS** | Row-Level Security — Power BI feature that filters rows based on the logged-in user's identity |
| **USERPRINCIPALNAME()** | DAX function returning the Entra ID UPN of the current Power BI user — the RLS identity anchor |
| **bcrypt** | Password hashing algorithm with adaptive cost factor; used here with 12 rounds |
| **Opaque token** | Random session token (not JWT) issued by the FastAPI layer; maps to a user_id in server memory |
| **Deferred bonus** | Portion of a bonus award paid in instalments across multiple years (not modelled in this portfolio edition) |
| **Star schema** | Data warehouse pattern: one fact table surrounded by dimension tables, optimised for BI tools |
| **DAX** | Data Analysis Expressions — formula language for Power BI measures and calculations |
| **Faker** | Python library for generating realistic-looking fake names, emails, and other PII-like data |
