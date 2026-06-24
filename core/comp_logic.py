"""
All compensation business logic — pure functions, zero I/O, zero framework deps.
Every function is deterministic given its inputs. No database calls here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from core.models import (
    BonusAward,
    BonusPayment,
    CompensationYearly,
    CURRENT_YEAR,
    PaymentStatus,
)


# ─── YoY delta helpers ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class YoYDelta:
    field:         str
    prior_year:    int
    current_year:  int
    prior_value:   float
    current_value: float

    @property
    def absolute(self) -> float:
        return round(self.current_value - self.prior_value, 2)

    @property
    def pct(self) -> Optional[float]:
        if self.prior_value == 0:
            return None
        return round((self.current_value - self.prior_value) / abs(self.prior_value) * 100, 2)


def compute_yoy_deltas(
    records: list[CompensationYearly],
) -> dict[int, dict[str, YoYDelta]]:
    """
    For each consecutive pair of years, compute the delta for every KPI.
    Returns {year: {field_name: YoYDelta}} for years that have a prior year.
    """
    by_year = {r.year: r for r in sorted(records, key=lambda r: r.year)}
    years   = sorted(by_year.keys())
    result: dict[int, dict[str, YoYDelta]] = {}

    fields = [
        "base_salary", "bonus_paid", "car_allowance",
        "healthcare", "pension", "other", "total_fixed", "total_comp",
    ]

    for i in range(1, len(years)):
        y_prev, y_curr = years[i - 1], years[i]
        prev, curr = by_year[y_prev], by_year[y_curr]
        result[y_curr] = {
            f: YoYDelta(
                field        = f,
                prior_year   = y_prev,
                current_year = y_curr,
                prior_value  = getattr(prev, f),
                current_value= getattr(curr, f),
            )
            for f in fields
        }

    return result


# ─── Deferred-bonus engine ────────────────────────────────────────────────────

def expand_award_to_payments(
    award: BonusAward,
    as_of_year: int = CURRENT_YEAR,
) -> list[BonusPayment]:
    """
    Expand a single BonusAward into its full instalment schedule.
    Instalments whose payment_year <= as_of_year are marked PAID; others SCHEDULED.
    The sum of all instalment amounts always equals award.gross_amount (within rounding).
    """
    payments: list[BonusPayment] = []
    for i in range(award.deferral_years):
        payments.append(BonusPayment.from_award(award, i, as_of_year=as_of_year))
    return payments


def expand_all_awards(
    awards: list[BonusAward],
    as_of_year: int = CURRENT_YEAR,
) -> list[BonusPayment]:
    """Expand every award in the list into payments."""
    result: list[BonusPayment] = []
    for award in awards:
        result.extend(expand_award_to_payments(award, as_of_year=as_of_year))
    return result


# ─── Earned vs Paid reconciliation ───────────────────────────────────────────

@dataclass(frozen=True)
class EarnedVsPaid:
    performance_year: int
    calendar_year:    int
    award_id:         str
    gross_awarded:    float        # total award for performance_year
    paid_in_year:     float        # instalment paid in calendar_year
    scheduled:        float        # remaining scheduled (not yet paid)
    status:           PaymentStatus


def earned_vs_paid(
    awards: list[BonusAward],
    payments: list[BonusPayment],
    calendar_year: int,
) -> list[EarnedVsPaid]:
    """
    For a given calendar year, show for each award how much was paid vs what
    remains scheduled. Useful for 'bonus paid this year vs bonus earned this year'.
    """
    pay_by_award: dict[str, list[BonusPayment]] = {}
    for p in payments:
        pay_by_award.setdefault(p.award_id, []).append(p)

    results: list[EarnedVsPaid] = []
    for award in awards:
        ps = pay_by_award.get(award.award_id, [])
        paid_now   = sum(p.amount for p in ps if p.payment_year == calendar_year and p.status == PaymentStatus.PAID)
        scheduled  = sum(p.amount for p in ps if p.status == PaymentStatus.SCHEDULED)
        if paid_now > 0 or scheduled > 0:
            results.append(EarnedVsPaid(
                performance_year = award.performance_year,
                calendar_year    = calendar_year,
                award_id         = award.award_id,
                gross_awarded    = award.gross_amount,
                paid_in_year     = round(paid_now, 2),
                scheduled        = round(scheduled, 2),
                status           = PaymentStatus.PAID if scheduled == 0 else PaymentStatus.SCHEDULED,
            ))

    return results


# ─── Forward bonus pipeline ──────────────────────────────────────────────────

@dataclass(frozen=True)
class ForwardPipelineEntry:
    payment_year:     int
    performance_year: int
    award_id:         str
    amount:           float      # locked-in amount already awarded, not yet paid


def forward_bonus_pipeline(
    payments: list[BonusPayment],
    from_year: int = CURRENT_YEAR + 1,
) -> list[ForwardPipelineEntry]:
    """
    Returns all SCHEDULED payments from from_year onwards — the 'locked-in future bonus'.
    These are already awarded; payment is just deferred.
    """
    return [
        ForwardPipelineEntry(
            payment_year     = p.payment_year,
            performance_year = p.performance_year,
            award_id         = p.award_id,
            amount           = p.amount,
        )
        for p in payments
        if p.status == PaymentStatus.SCHEDULED and p.payment_year >= from_year
    ]


# ─── Total-comp breakdown ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class TotalCompBreakdown:
    year:          int
    base_salary:   float
    bonus_paid:    float
    car_allowance: float
    healthcare:    float
    pension:       float
    other:         float
    total_fixed:   float
    total_comp:    float
    bonus_pct:     float          # bonus as % of total comp


def total_comp_breakdown(comp: CompensationYearly) -> TotalCompBreakdown:
    """Compute the full compensation breakdown for a single year record."""
    total = comp.total_comp
    return TotalCompBreakdown(
        year          = comp.year,
        base_salary   = comp.base_salary,
        bonus_paid    = comp.bonus_paid,
        car_allowance = comp.car_allowance,
        healthcare    = comp.healthcare,
        pension       = comp.pension,
        other         = comp.other,
        total_fixed   = comp.total_fixed,
        total_comp    = total,
        bonus_pct     = round(comp.bonus_paid / total * 100, 2) if total else 0.0,
    )


def total_comp_by_year(records: list[CompensationYearly]) -> list[TotalCompBreakdown]:
    """Return a breakdown for every year, sorted ascending."""
    return [total_comp_breakdown(r) for r in sorted(records, key=lambda r: r.year)]
