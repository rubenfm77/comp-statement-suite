# Power BI Data Model — Compensation Statement Suite

## Star Schema

```
                    ┌─────────────┐
                    │  dim_year   │
                    │─────────────│
                    │ year (PK)   │
                    │ year_label  │
                    │ is_current  │
                    └──────┬──────┘
                           │
          ┌────────────────┼────────────────┐
          │                │                │
   ┌──────▼──────┐  ┌──────▼──────┐  ┌─────▼──────────────┐
   │ dim_employee│  │fact_comp    │  │fact_bonus_payments  │
   │─────────────│  │─────────────│  │────────────────────│
   │employee_id  │◄─│employee_id  │  │payment_id (PK)     │
   │full_name    │  │year         │  │award_id             │
   │department   │  │base_salary  │  │employee_id ─────────►dim_employee
   │job_band     │  │bonus_paid   │  │performance_year ────►dim_year
   │location     │  │car_allowance│  │payment_year ────────►dim_year
   │manager_id   │  │healthcare   │  │amount               │
   │hire_date    │  │pension      │  │status ──────────────►dim_payment_status
   └─────────────┘  │other        │  └────────────────────┘
                    │total_fixed  │
                    │total_comp   │  ┌──────────────────┐
                    └─────────────┘  │dim_payment_status│
                                     │──────────────────│
                                     │status (PK)       │
                                     │status_label      │
                                     │is_paid           │
                                     └──────────────────┘
```

## Tables

### dim_employee
| Column | Type | Description |
|---|---|---|
| employee_id | Text (PK) | Unique identifier — also the RLS filter key |
| full_name | Text | Display name |
| department | Text | Business unit |
| job_band | Text | A / B / C / D / E |
| location | Text | Office location |
| manager_id | Text | FK → dim_employee.employee_id |
| hire_date | Date | |

### dim_year
| Column | Type | Description |
|---|---|---|
| year | Integer (PK) | Calendar year |
| year_label | Text | e.g. "FY 2024" |
| is_current | Boolean | True for most recent year |

### dim_payment_status
| Column | Type | Description |
|---|---|---|
| status | Text (PK) | "paid" \| "scheduled" |
| status_label | Text | "Paid" \| "Scheduled (Future)" |
| is_paid | Boolean | True for paid |

### fact_compensation
| Column | Type | Description |
|---|---|---|
| employee_id | Text (FK) | → dim_employee |
| year | Integer (FK) | → dim_year |
| base_salary | Decimal | EUR gross |
| bonus_paid | Decimal | Cash received this calendar year |
| car_allowance | Decimal | EUR gross |
| healthcare | Decimal | EUR gross |
| pension | Decimal | EUR gross |
| other | Decimal | EUR gross |
| total_fixed | Decimal | Computed: base + allowances |
| total_comp | Decimal | Computed: total_fixed + bonus_paid |

### fact_bonus_payments
| Column | Type | Description |
|---|---|---|
| payment_id | Text (PK) | e.g. "AWD00001_i0" |
| award_id | Text | Source award |
| employee_id | Text (FK) | → dim_employee |
| performance_year | Integer (FK) | → dim_year |
| payment_year | Integer (FK) | → dim_year |
| amount | Decimal | EUR gross instalment |
| status | Text (FK) | → dim_payment_status |

## Relationships (all Many-to-One, single cross-filter direction)

| From | To | Active |
|---|---|---|
| fact_compensation[employee_id] | dim_employee[employee_id] | ✅ |
| fact_compensation[year] | dim_year[year] | ✅ |
| fact_bonus_payments[employee_id] | dim_employee[employee_id] | ✅ |
| fact_bonus_payments[performance_year] | dim_year[year] | ✅ |
| fact_bonus_payments[payment_year] | dim_year[year] | ❌ (inactive — use USERELATIONSHIP in DAX) |
| fact_bonus_payments[status] | dim_payment_status[status] | ✅ |

## Loading the Data

### Option A — SQLite ODBC (recommended for local refresh)
1. Install the [SQLite ODBC Driver](http://www.ch-werner.de/sqliteodbc/)
2. In Power BI Desktop: Get Data → ODBC → DSN pointing to `comp.db`
3. Load tables: `employees`, `compensation_yearly`, `bonus_awards`, `bonus_payments` (computed view)

### Option B — CSV export
Run from the repo root:
```bash
python data/export_csv.py   # generates powerbi/data/*.csv
```
Then load with Power BI's Text/CSV connector.

### Option C — Python script connector
Use Power BI's Python Script data source running `data/seed.py` to generate fresh synthetic data directly in Power Query.
