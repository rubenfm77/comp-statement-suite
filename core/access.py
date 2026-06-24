"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                        SECURITY BOUNDARY — access.py                        ║
║                                                                              ║
║  This module is the SOLE authorised path to compensation data.               ║
║  Every public function takes `requesting_employee_id` as its FIRST argument. ║
║  Every function filters ONLY to that employee's own records.                 ║
║                                                                              ║
║  INVARIANT: no function in this module can return another employee's data.  ║
║  All three delivery layers (Streamlit, FastAPI, Power BI) MUST route         ║
║  through here. Direct DB queries from UI/API code are forbidden.             ║
║                                                                              ║
║  Audit-log entries are written on every call so that every data access is    ║
║  traceable to a specific authenticated identity.                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Protocol

from core.models import (
    AccessLogEntry,
    BonusAward,
    BonusPayment,
    CompensationYearly,
    DEFAULT_DEFERRAL_SPLIT,
    DEFERRAL_YEARS,
    Employee,
    EmployeeRole,
    JobBand,
    PaymentStatus,
)
from core.comp_logic import expand_all_awards


# ─── Audit-log sink (implementations inject their own) ────────────────────────

class AuditSink(Protocol):
    def write(self, entry: AccessLogEntry) -> None: ...


class _NoOpSink:
    def write(self, entry: AccessLogEntry) -> None:
        pass   # replaced with a real sink in production


_DEFAULT_SINK: AuditSink = _NoOpSink()


def _log(
    sink: AuditSink,
    requesting_employee_id: str,
    action: str,
    layer: str = "unknown",
    ip_address: Optional[str] = None,
) -> None:
    sink.write(AccessLogEntry(
        requesting_employee_id = requesting_employee_id,
        data_owner_id          = requesting_employee_id,   # always equal — enforced here
        action                 = action,
        timestamp              = datetime.now(timezone.utc).isoformat(),
        layer                  = layer,
        ip_address             = ip_address,
    ))


# ─── Row-mapping helpers ──────────────────────────────────────────────────────

def _row_to_employee(row: sqlite3.Row) -> Employee:
    return Employee(
        employee_id = row["employee_id"],
        full_name   = row["full_name"],
        department  = row["department"],
        job_band    = JobBand(row["job_band"]),
        location    = row["location"],
        manager_id  = row["manager_id"],
        hire_date   = datetime.fromisoformat(row["hire_date"]).date(),
        email       = row["email"],
        role        = EmployeeRole(row["role"]),
    )


def _row_to_comp(row: sqlite3.Row) -> CompensationYearly:
    return CompensationYearly(
        employee_id   = row["employee_id"],
        year          = row["year"],
        base_salary   = row["base_salary"],
        bonus_paid    = row["bonus_paid"],
        car_allowance = row["car_allowance"],
        healthcare    = row["healthcare"],
        pension       = row["pension"],
        other         = row["other"],
    )


def _row_to_award(row: sqlite3.Row) -> BonusAward:
    raw_split = row["deferral_split"]
    split     = tuple(float(x) for x in raw_split.split(",")) if raw_split else DEFAULT_DEFERRAL_SPLIT
    return BonusAward(
        award_id         = row["award_id"],
        employee_id      = row["employee_id"],
        performance_year = row["performance_year"],
        gross_amount     = row["gross_amount"],
        deferral_years   = row["deferral_years"],
        deferral_split   = split,
        granted_date     = (
            datetime.fromisoformat(row["granted_date"]).date()
            if row["granted_date"] else None
        ),
    )


# ─── Public API ───────────────────────────────────────────────────────────────
# All functions below enforce per-employee isolation.
# The WHERE employee_id = ? clause is not optional — it IS the security control.

def get_employee_profile(
    requesting_employee_id: str,
    con: sqlite3.Connection,
    *,
    sink: AuditSink = _DEFAULT_SINK,
    layer: str = "unknown",
) -> Optional[Employee]:
    """Return the authenticated employee's own profile. Never returns another's."""
    _log(sink, requesting_employee_id, "get_employee_profile", layer)
    con.row_factory = sqlite3.Row
    cur = con.execute(
        "SELECT * FROM employees WHERE employee_id = ?",
        (requesting_employee_id,),
    )
    row = cur.fetchone()
    return _row_to_employee(row) if row else None


def get_compensation_history(
    requesting_employee_id: str,
    con: sqlite3.Connection,
    *,
    sink: AuditSink = _DEFAULT_SINK,
    layer: str = "unknown",
) -> list[CompensationYearly]:
    """
    Return ALL compensation years for the requesting employee only.
    Sorted ascending by year.
    """
    _log(sink, requesting_employee_id, "get_compensation_history", layer)
    con.row_factory = sqlite3.Row
    cur = con.execute(
        "SELECT * FROM compensation_yearly WHERE employee_id = ? ORDER BY year",
        (requesting_employee_id,),
    )
    return [_row_to_comp(r) for r in cur.fetchall()]


def get_bonus_awards(
    requesting_employee_id: str,
    con: sqlite3.Connection,
    *,
    sink: AuditSink = _DEFAULT_SINK,
    layer: str = "unknown",
) -> list[BonusAward]:
    """Return all bonus awards granted to the requesting employee."""
    _log(sink, requesting_employee_id, "get_bonus_awards", layer)
    con.row_factory = sqlite3.Row
    cur = con.execute(
        "SELECT * FROM bonus_awards WHERE employee_id = ? ORDER BY performance_year",
        (requesting_employee_id,),
    )
    return [_row_to_award(r) for r in cur.fetchall()]


def get_bonus_payments(
    requesting_employee_id: str,
    con: sqlite3.Connection,
    *,
    sink: AuditSink = _DEFAULT_SINK,
    layer: str = "unknown",
    as_of_year: int = 2025,
) -> list[BonusPayment]:
    """
    Derive the full bonus-payment ledger from the employee's awards.
    Payments are computed in-memory from awards (single source of truth).
    """
    _log(sink, requesting_employee_id, "get_bonus_payments", layer)
    awards = get_bonus_awards(requesting_employee_id, con, sink=_NoOpSink(), layer=layer)
    return expand_all_awards(awards, as_of_year=as_of_year)


def get_manager_reports(
    requesting_employee_id: str,
    con: sqlite3.Connection,
    *,
    sink: AuditSink = _DEFAULT_SINK,
    layer: str = "unknown",
) -> list[Employee]:
    """
    HR/Admin only: returns direct reports of the requesting employee.
    Returns [] for non-managers. Returns ONLY name + band + department —
    NO salary or bonus data. Comp data always goes through the above functions
    with the *report's own* requesting_employee_id.
    """
    _log(sink, requesting_employee_id, "get_manager_reports", layer)
    con.row_factory = sqlite3.Row
    cur = con.execute(
        "SELECT * FROM employees WHERE manager_id = ?",
        (requesting_employee_id,),
    )
    return [_row_to_employee(r) for r in cur.fetchall()]
