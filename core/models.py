"""
Core domain models — platform-agnostic, no I/O, no framework dependencies.
All monetary values are in the employee's local currency (EUR for this POC).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Optional


DEFERRAL_YEARS: int = 3
DEFAULT_DEFERRAL_SPLIT: tuple[float, ...] = (0.40, 0.30, 0.30)  # must sum to 1.0
CURRENT_YEAR: int = 2025


class PaymentStatus(str, Enum):
    PAID      = "paid"
    SCHEDULED = "scheduled"


class EmployeeRole(str, Enum):
    EMPLOYEE = "employee"
    ADMIN    = "admin"
    HR       = "hr"


class JobBand(str, Enum):
    A = "A"   # Analyst / Junior
    B = "B"   # Associate / Senior Analyst
    C = "C"   # Manager / Senior Associate
    D = "D"   # Director / VP
    E = "E"   # MD / C-suite


@dataclass(frozen=True)
class Employee:
    employee_id:  str
    full_name:    str
    department:   str
    job_band:     JobBand
    location:     str
    manager_id:   Optional[str]
    hire_date:    date
    email:        str
    role:         EmployeeRole = EmployeeRole.EMPLOYEE

    def display_name(self) -> str:
        return self.full_name


@dataclass(frozen=True)
class CompensationYearly:
    """
    Annual compensation snapshot for one employee.
    All amounts in EUR (gross, before tax).
    """
    employee_id:   str
    year:          int
    base_salary:   float
    bonus_paid:    float          # cash actually received this calendar year
    car_allowance: float
    healthcare:    float
    pension:       float
    other:         float = 0.0

    @property
    def total_fixed(self) -> float:
        return self.base_salary + self.car_allowance + self.healthcare + self.pension + self.other

    @property
    def total_comp(self) -> float:
        return self.total_fixed + self.bonus_paid


@dataclass(frozen=True)
class BonusAward:
    """
    A bonus granted for a specific performance year.
    The gross_amount is paid across DEFERRAL_YEARS instalments per deferral_split.
    deferral_split must sum to 1.0 and have exactly len == deferral_years.
    """
    award_id:        str
    employee_id:     str
    performance_year: int          # the year this award is FOR (not necessarily when paid)
    gross_amount:    float
    deferral_years:  int           = DEFERRAL_YEARS
    deferral_split:  tuple[float, ...] = DEFAULT_DEFERRAL_SPLIT
    granted_date:    Optional[date] = None

    def __post_init__(self) -> None:
        if len(self.deferral_split) != self.deferral_years:
            raise ValueError(
                f"deferral_split length ({len(self.deferral_split)}) "
                f"must equal deferral_years ({self.deferral_years})."
            )
        total = round(sum(self.deferral_split), 10)
        if abs(total - 1.0) > 1e-9:
            raise ValueError(f"deferral_split must sum to 1.0, got {total}.")

    def payment_years(self) -> list[int]:
        """Calendar years in which instalments are paid."""
        return [self.performance_year + i for i in range(self.deferral_years)]

    def instalment_amount(self, instalment_index: int) -> float:
        """Gross amount for instalment 0, 1, 2 … (0 = first payment year)."""
        return round(self.gross_amount * self.deferral_split[instalment_index], 2)


@dataclass(frozen=True)
class BonusPayment:
    """
    A single scheduled or completed instalment derived from a BonusAward.
    This is the atomic unit of the deferred-bonus ledger.
    """
    payment_id:       str
    award_id:         str
    employee_id:      str
    performance_year: int          # the award's performance year
    payment_year:     int          # when this instalment hits the payslip
    amount:           float
    status:           PaymentStatus

    @classmethod
    def from_award(
        cls,
        award: BonusAward,
        instalment_index: int,
        as_of_year: int = CURRENT_YEAR,
    ) -> "BonusPayment":
        pay_year = award.performance_year + instalment_index
        return cls(
            payment_id       = f"{award.award_id}_i{instalment_index}",
            award_id         = award.award_id,
            employee_id      = award.employee_id,
            performance_year = award.performance_year,
            payment_year     = pay_year,
            amount           = award.instalment_amount(instalment_index),
            status           = PaymentStatus.PAID if pay_year <= as_of_year else PaymentStatus.SCHEDULED,
        )


@dataclass(frozen=True)
class AccessLogEntry:
    """Immutable audit-log record. Append-only."""
    requesting_employee_id: str
    data_owner_id:          str    # always == requesting_employee_id (enforced by access.py)
    action:                 str    # e.g. "get_compensation_history", "get_bonus_awards"
    timestamp:              str    # ISO-8601
    layer:                  str    # "streamlit" | "api" | "powerbi"
    ip_address:             Optional[str] = None
