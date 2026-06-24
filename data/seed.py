"""
Synthetic data seed for comp-statement-suite.
ALL DATA IS ENTIRELY FICTIONAL. No real employees or salaries are represented.
Run: python data/seed.py [--db path/to/comp.db]
"""

from __future__ import annotations

import argparse
import hashlib
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DISCLAIMER = (
    "ALL COMPENSATION DATA IN THIS DATABASE IS ENTIRELY FICTIONAL. "
    "Randomly generated for portfolio / demonstration purposes only. "
    "No real individuals, salaries, or organisations are represented."
)

SEED       = 42
DB_PATH    = Path(__file__).parent.parent / "comp.db"
COMP_YEARS = list(range(2021, 2026))   # 2021–2025

# ─── Reference data ──────────────────────────────────────────────────────────

DEPARTMENTS = [
    "Corporate Banking", "Retail Banking", "Risk Management", "Finance & Control",
    "Compliance & Legal", "Technology", "Operations", "HR & Talent",
    "Treasury", "Wealth Management",
]

LOCATIONS = ["Madrid", "Barcelona", "London", "Frankfurt", "Paris", "Amsterdam"]

JOB_BANDS = ["A", "B", "C", "D", "E"]

# Base salary ranges by band (EUR, annual gross)
SALARY_RANGE = {
    "A": (32_000,  52_000),
    "B": (52_000,  80_000),
    "C": (80_000, 120_000),
    "D": (120_000, 200_000),
    "E": (200_000, 400_000),
}

# Bonus as % of base, by band
BONUS_PCT_RANGE = {
    "A": (0.05, 0.15),
    "B": (0.10, 0.25),
    "C": (0.20, 0.50),
    "D": (0.40, 0.90),
    "E": (0.80, 1.80),
}

FIRST_NAMES = [
    "Ana", "Carlos", "Maria", "Jorge", "Laura", "Miguel", "Elena", "David",
    "Sofia", "Pablo", "Isabel", "Alejandro", "Carmen", "Luis", "Cristina",
    "Antonio", "Marta", "Fernando", "Lucia", "Rafael", "Julia", "Sergio",
    "Natalia", "Diego", "Andrea", "Roberto", "Patricia", "Manuel", "Rosa",
    "Javier",
]

LAST_NAMES = [
    "García", "Martínez", "López", "Sánchez", "González", "Rodríguez",
    "Fernández", "Torres", "Ramírez", "Flores", "Díaz", "Moreno",
    "Jiménez", "Ruiz", "Hernández", "Romero", "Alonso", "Gutiérrez",
    "Muñoz", "Molina",
]

# Default deferral split stored as comma-separated string
DEFAULT_SPLIT_STR = "0.40,0.30,0.30"
DEFAULT_DEFERRAL_YEARS = 3

DDL = """
CREATE TABLE IF NOT EXISTS employees (
    employee_id  TEXT PRIMARY KEY,
    full_name    TEXT NOT NULL,
    department   TEXT NOT NULL,
    job_band     TEXT NOT NULL,
    location     TEXT NOT NULL,
    manager_id   TEXT REFERENCES employees(employee_id),
    hire_date    TEXT NOT NULL,
    email        TEXT NOT NULL UNIQUE,
    role         TEXT NOT NULL DEFAULT 'employee',
    password_hash TEXT,
    must_change_password INTEGER NOT NULL DEFAULT 1,
    failed_attempts      INTEGER NOT NULL DEFAULT 0,
    locked_until         TEXT
);

CREATE TABLE IF NOT EXISTS compensation_yearly (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id   TEXT NOT NULL REFERENCES employees(employee_id),
    year          INTEGER NOT NULL,
    base_salary   REAL NOT NULL,
    bonus_paid    REAL NOT NULL DEFAULT 0,
    car_allowance REAL NOT NULL DEFAULT 0,
    healthcare    REAL NOT NULL DEFAULT 0,
    pension       REAL NOT NULL DEFAULT 0,
    other         REAL NOT NULL DEFAULT 0,
    UNIQUE (employee_id, year)
);

CREATE TABLE IF NOT EXISTS bonus_awards (
    award_id         TEXT PRIMARY KEY,
    employee_id      TEXT NOT NULL REFERENCES employees(employee_id),
    performance_year INTEGER NOT NULL,
    gross_amount     REAL NOT NULL,
    deferral_years   INTEGER NOT NULL DEFAULT 3,
    deferral_split   TEXT NOT NULL DEFAULT '0.40,0.30,0.30',
    granted_date     TEXT
);

CREATE INDEX IF NOT EXISTS idx_comp_emp  ON compensation_yearly(employee_id);
CREATE INDEX IF NOT EXISTS idx_award_emp ON bonus_awards(employee_id);
"""


def _rand_date(rng: random.Random, start: date, end: date) -> date:
    return start + timedelta(days=rng.randint(0, (end - start).days))


def _temp_password_hash(employee_id: str) -> str:
    """Deterministic temp password = 'Temp@' + last 4 chars of employee_id."""
    pwd = f"Temp@{employee_id[-4:]}"
    return hashlib.sha256(pwd.encode()).hexdigest()   # bcrypt in real Streamlit layer


def _build_employees(rng: random.Random, n: int = 150):
    rows: list[tuple] = []
    used_names: set[str] = set()

    # Create band-D/E managers first so FKs resolve
    managers_by_dept: dict[str, str] = {}
    for i, dept in enumerate(DEPARTMENTS):
        eid     = f"EMP{i+1:04d}"
        fn      = rng.choice(FIRST_NAMES)
        ln      = rng.choice(LAST_NAMES)
        while (fn, ln) in used_names:
            fn, ln = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
        used_names.add((fn, ln))
        full_name = f"{fn} {ln}"
        loc       = rng.choice(LOCATIONS)
        hire      = _rand_date(rng, date(2005, 1, 1), date(2018, 12, 31))
        email     = f"{fn.lower()}.{ln.lower().replace(' ','')}@fictional-bank.com"
        band      = "D"
        role      = "hr" if dept == "HR & Talent" else "employee"
        managers_by_dept[dept] = eid
        rows.append((
            eid, full_name, dept, band, loc, None, hire.isoformat(),
            email, role, _temp_password_hash(eid), 1, 0, None,
        ))

    # Fill remaining employees
    for i in range(len(DEPARTMENTS), n):
        eid     = f"EMP{i+1:04d}"
        fn      = rng.choice(FIRST_NAMES)
        ln      = rng.choice(LAST_NAMES)
        counter = 0
        while (fn, ln) in used_names:
            ln      = rng.choice(LAST_NAMES)
            counter += 1
            if counter > 50:
                ln = ln + str(i)
                break
        used_names.add((fn, ln))
        full_name = f"{fn} {ln}"
        dept      = rng.choice(DEPARTMENTS)
        loc       = rng.choice(LOCATIONS)
        band      = rng.choices(JOB_BANDS, weights=[30, 35, 20, 12, 3])[0]
        hire      = _rand_date(rng, date(2010, 1, 1), date(2024, 6, 30))
        email     = f"{fn.lower()}.{ln.lower().replace(' ','')}_{eid}@fictional-bank.com"
        manager   = managers_by_dept.get(dept)
        rows.append((
            eid, full_name, dept, band, loc, manager, hire.isoformat(),
            email, "employee", _temp_password_hash(eid), 1, 0, None,
        ))

    # One admin account
    admin_id = "EMP0001"   # first manager row; upgrade role
    rows[0] = rows[0][:8] + ("admin",) + rows[0][9:]

    return rows


def _build_comp(rng: random.Random, employees: list[tuple]) -> list[tuple]:
    rows: list[tuple] = []
    for emp in employees:
        eid, _, _, band = emp[0], emp[1], emp[2], emp[3]
        lo, hi  = SALARY_RANGE[band]
        base_0  = round(rng.uniform(lo, hi), -2)   # round to nearest 100

        for yr_idx, year in enumerate(COMP_YEARS):
            # Small YoY raise (0–6%)
            raise_pct  = rng.uniform(0.0, 0.06)
            base       = round(base_0 * (1 + raise_pct) ** yr_idx, -2)
            car        = round(rng.choice([0, 3_600, 6_000, 9_600, 12_000]), 2) if band >= "C" else 0.0
            health     = round(rng.uniform(800, 2_400), -2)
            pension    = round(base * rng.uniform(0.04, 0.08), -2)
            other      = round(rng.choice([0, 1_000, 2_000, 3_000]), 2)

            # Bonus paid this calendar year = first instalment of prior year's award
            # (populated correctly after awards are built; placeholder here)
            bonus_paid = 0.0

            rows.append((eid, year, base, bonus_paid, car, health, pension, other))

    return rows


def _build_awards(rng: random.Random, employees: list[tuple], comp_rows: list[tuple]) -> list[tuple]:
    """
    For each employee and each performance year 2021–2024, create a bonus award.
    The 2025 award is not yet granted (no row for 2025).
    """
    comp_by_emp_year = {(r[0], r[1]): r for r in comp_rows}
    award_rows: list[tuple] = []
    award_counter = 1

    for emp in employees:
        eid  = emp[0]
        band = emp[3]
        lo_pct, hi_pct = BONUS_PCT_RANGE[band]

        for perf_year in range(2021, 2025):   # awards for 2021–2024
            base = comp_by_emp_year.get((eid, perf_year), (None,) * 8)[2]
            if base is None:
                continue
            bonus_pct   = rng.uniform(lo_pct, hi_pct)
            gross       = round(base * bonus_pct, -2)
            if gross <= 0:
                continue
            granted     = date(perf_year + 1, 2, rng.randint(1, 28))   # granted in Feb of following year
            award_id    = f"AWD{award_counter:05d}"
            award_counter += 1
            award_rows.append((
                award_id, eid, perf_year, gross,
                DEFAULT_DEFERRAL_YEARS, DEFAULT_SPLIT_STR,
                granted.isoformat(),
            ))

    return award_rows


def _update_bonus_paid(
    con: sqlite3.Connection,
    award_rows: list[tuple],
) -> None:
    """
    Back-fill bonus_paid in compensation_yearly:
    For each calendar year, bonus_paid = sum of instalments from all awards
    whose payment falls in that year and whose payment_year <= 2025.
    """
    splits = [float(x) for x in DEFAULT_SPLIT_STR.split(",")]

    # Build {(employee_id, calendar_year): total_bonus_paid}
    paid: dict[tuple[str, int], float] = {}
    for row in award_rows:
        _, eid, perf_year, gross_amount, deferral_years, split_str, _ = row
        split = [float(x) for x in split_str.split(",")]
        for i, frac in enumerate(split):
            pay_year = perf_year + i
            if pay_year <= 2025:
                key = (eid, pay_year)
                paid[key] = paid.get(key, 0.0) + round(gross_amount * frac, 2)

    for (eid, yr), amount in paid.items():
        con.execute(
            "UPDATE compensation_yearly SET bonus_paid = ? WHERE employee_id = ? AND year = ?",
            (round(amount, 2), eid, yr),
        )


def seed(db_path: Path = DB_PATH) -> None:
    rng = random.Random(SEED)
    print(f"Seeding {db_path} …  ({DISCLAIMER[:60]}…)")
    db_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(db_path)
    cur = con.cursor()

    cur.executescript("""
        DROP TABLE IF EXISTS bonus_awards;
        DROP TABLE IF EXISTS compensation_yearly;
        DROP TABLE IF EXISTS employees;
    """)
    cur.executescript(DDL)

    employees = _build_employees(rng, 150)
    cur.executemany(
        "INSERT INTO employees VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        employees,
    )
    print(f"  {len(employees)} employees")

    comp_rows = _build_comp(rng, employees)
    cur.executemany(
        "INSERT INTO compensation_yearly (employee_id,year,base_salary,bonus_paid,"
        "car_allowance,healthcare,pension,other) VALUES (?,?,?,?,?,?,?,?)",
        comp_rows,
    )
    print(f"  {len(comp_rows)} compensation records ({len(employees)} × {len(COMP_YEARS)} years)")

    award_rows = _build_awards(rng, employees, comp_rows)
    cur.executemany(
        "INSERT INTO bonus_awards VALUES (?,?,?,?,?,?,?)",
        award_rows,
    )
    print(f"  {len(award_rows)} bonus awards")

    _update_bonus_paid(con, award_rows)
    con.commit()
    con.close()
    print("Done.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(DB_PATH))
    args = ap.parse_args()
    seed(Path(args.db))
