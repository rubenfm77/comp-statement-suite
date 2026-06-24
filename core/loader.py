"""
Data loader — single access point for all three delivery layers.
Reads from core/data/fake_employees.csv and core/data/fake_comp_scenarios.csv.
No network, no database, no external services.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional

import pandas as pd

_DATA_DIR = Path(__file__).parent / "data"


@lru_cache(maxsize=1)
def employees() -> pd.DataFrame:
    """All 200 employees. Columns: employee_id, name, department, level, region,
    hire_year, base_salary, bonus, equity, total_comp, manager_id."""
    path = _DATA_DIR / "fake_employees.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"Employee data not found at {path}. "
            "Run `python core/data/generate_fake.py` first."
        )
    df = pd.read_csv(path, dtype={"employee_id": str, "manager_id": str})
    df["manager_id"] = df["manager_id"].where(df["manager_id"].notna(), None)
    return df


@lru_cache(maxsize=1)
def scenarios() -> pd.DataFrame:
    """600-row long table. Columns: employee_id, scenario, base_salary, bonus,
    equity, total_comp.  scenario in {base, target, stretch}."""
    path = _DATA_DIR / "fake_comp_scenarios.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"Scenario data not found at {path}. "
            "Run `python core/data/generate_fake.py` first."
        )
    return pd.read_csv(path, dtype={"employee_id": str})


# ── Per-employee helpers ──────────────────────────────────────────────────────

def get_employee(employee_id: str) -> Optional[dict]:
    """Return one employee as a dict, or None if not found."""
    df  = employees()
    row = df[df["employee_id"] == employee_id]
    if row.empty:
        return None
    return row.iloc[0].to_dict()


def get_employee_scenarios(employee_id: str) -> list[dict]:
    """Return the 3 scenario rows for one employee."""
    df = scenarios()
    return df[df["employee_id"] == employee_id].to_dict(orient="records")


def get_direct_reports(manager_id: str) -> pd.DataFrame:
    """Employees whose manager_id matches — profile only, no comp data."""
    df = employees()
    reports = df[df["manager_id"] == manager_id][
        ["employee_id", "name", "department", "level", "region"]
    ]
    return reports


# ── Aggregate helpers ─────────────────────────────────────────────────────────

def summary_by_department() -> pd.DataFrame:
    """Median total_comp and headcount per department."""
    df = employees()
    return (
        df.groupby("department")
        .agg(
            headcount   =("employee_id", "count"),
            median_base =("base_salary", "median"),
            median_bonus=("bonus",       "median"),
            median_total=("total_comp",  "median"),
        )
        .reset_index()
        .sort_values("median_total", ascending=False)
    )


def summary_by_level() -> pd.DataFrame:
    """Median total_comp and headcount per level."""
    df = employees()
    order = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}
    out = (
        df.groupby("level")
        .agg(
            headcount   =("employee_id", "count"),
            median_base =("base_salary", "median"),
            median_bonus=("bonus",       "median"),
            median_total=("total_comp",  "median"),
        )
        .reset_index()
    )
    out["_sort"] = out["level"].map(order)
    return out.sort_values("_sort").drop(columns="_sort").reset_index(drop=True)


def scenario_pivot(employee_id: str) -> pd.DataFrame:
    """Wide-format comparison: rows=component, cols=base/target/stretch."""
    rows = get_employee_scenarios(employee_id)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows).set_index("scenario")[
        ["base_salary", "bonus", "equity", "total_comp"]
    ]
    return df.T   # rows=component, cols=scenario
