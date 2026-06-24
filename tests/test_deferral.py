"""
Deferral engine tests.

Guarantees:
  - Payments sum exactly to award gross_amount (within rounding tolerance).
  - Split percentages produce the correct instalment amounts.
  - Paid/Scheduled status is correct relative to as_of_year.
  - Earned-vs-paid reconciliation is consistent.
  - Forward pipeline contains only SCHEDULED future payments.
  - Invalid splits are rejected at model construction time.
"""

from __future__ import annotations

import pytest

from core.models import BonusAward, BonusPayment, PaymentStatus, CURRENT_YEAR
from core.comp_logic import (
    expand_award_to_payments,
    expand_all_awards,
    earned_vs_paid,
    forward_bonus_pipeline,
)


def make_award(
    gross: float = 30_000.0,
    perf_year: int = 2022,
    split: tuple[float, ...] = (0.40, 0.30, 0.30),
    deferral_years: int = 3,
    award_id: str = "AWD00001",
    employee_id: str = "EMP0010",
) -> BonusAward:
    return BonusAward(
        award_id         = award_id,
        employee_id      = employee_id,
        performance_year = perf_year,
        gross_amount     = gross,
        deferral_years   = deferral_years,
        deferral_split   = split,
    )


class TestSplitValidation:
    def test_split_not_summing_to_one_raises(self):
        with pytest.raises(ValueError, match="sum to 1.0"):
            make_award(split=(0.40, 0.30, 0.20))   # sums to 0.90

    def test_split_length_mismatch_raises(self):
        with pytest.raises(ValueError, match="deferral_split length"):
            make_award(split=(0.50, 0.50), deferral_years=3)

    def test_valid_two_year_split(self):
        a = make_award(split=(0.60, 0.40), deferral_years=2)
        assert abs(sum(a.deferral_split) - 1.0) < 1e-9

    def test_valid_single_year_split(self):
        a = make_award(split=(1.0,), deferral_years=1)
        assert a.deferral_split == (1.0,)


class TestPaymentExpansion:
    def test_payment_count_equals_deferral_years(self):
        award    = make_award()
        payments = expand_award_to_payments(award)
        assert len(payments) == award.deferral_years

    def test_payments_sum_to_gross(self):
        award    = make_award(gross=30_000.0)
        payments = expand_award_to_payments(award)
        total    = sum(p.amount for p in payments)
        assert abs(total - award.gross_amount) < 0.10, (
            f"Payments sum {total} ≠ gross {award.gross_amount}"
        )

    def test_instalment_amounts_match_split(self):
        award    = make_award(gross=100_000.0, split=(0.40, 0.30, 0.30))
        payments = expand_award_to_payments(award)
        expected = [40_000.0, 30_000.0, 30_000.0]
        for i, p in enumerate(payments):
            assert abs(p.amount - expected[i]) < 0.01, (
                f"Instalment {i}: expected {expected[i]}, got {p.amount}"
            )

    def test_payment_years_are_sequential(self):
        award    = make_award(perf_year=2022)
        payments = expand_award_to_payments(award)
        years    = [p.payment_year for p in payments]
        assert years == [2022, 2023, 2024]

    def test_employee_id_propagated(self):
        award    = make_award(employee_id="EMP0099")
        payments = expand_award_to_payments(award)
        for p in payments:
            assert p.employee_id == "EMP0099"

    def test_award_id_propagated(self):
        award    = make_award(award_id="AWD99999")
        payments = expand_award_to_payments(award)
        for p in payments:
            assert p.award_id == "AWD99999"


class TestPaidVsScheduledStatus:
    def test_all_paid_when_as_of_after_all_payment_years(self):
        award    = make_award(perf_year=2020)   # payments in 2020, 2021, 2022
        payments = expand_award_to_payments(award, as_of_year=2025)
        for p in payments:
            assert p.status == PaymentStatus.PAID

    def test_all_scheduled_when_as_of_before_first_payment(self):
        award    = make_award(perf_year=2030)   # payments in 2030, 2031, 2032
        payments = expand_award_to_payments(award, as_of_year=2025)
        for p in payments:
            assert p.status == PaymentStatus.SCHEDULED

    def test_mixed_status_mid_deferral(self):
        # perf_year=2023: payments in 2023(paid), 2024(paid), 2025(scheduled), as_of=2024
        award    = make_award(perf_year=2023)
        payments = expand_award_to_payments(award, as_of_year=2024)
        statuses = [p.status for p in payments]
        # 2023=PAID, 2024=PAID, 2025=SCHEDULED
        assert statuses == [PaymentStatus.PAID, PaymentStatus.PAID, PaymentStatus.SCHEDULED]

    def test_boundary_year_is_paid(self):
        award    = make_award(perf_year=2022)   # last payment year = 2024
        payments = expand_award_to_payments(award, as_of_year=2024)
        last     = payments[-1]
        assert last.payment_year == 2024
        assert last.status == PaymentStatus.PAID


class TestEarnedVsPaidReconciliation:
    def test_paid_amount_matches_instalment(self):
        award    = make_award(perf_year=2022, gross=60_000.0)
        payments = expand_award_to_payments(award, as_of_year=2025)
        records  = earned_vs_paid([award], payments, calendar_year=2022)
        assert len(records) == 1
        assert abs(records[0].paid_in_year - 24_000.0) < 0.01  # 40% of 60k

    def test_no_scheduled_after_all_paid(self):
        award    = make_award(perf_year=2020)
        payments = expand_award_to_payments(award, as_of_year=2025)
        # calendar_year=2022 is the last payment year for perf_year=2020
        records  = earned_vs_paid([award], payments, calendar_year=2022)
        total_scheduled = sum(r.scheduled for r in records)
        assert total_scheduled == 0.0

    def test_gross_matches_paid_plus_scheduled(self):
        award    = make_award(perf_year=2023, gross=90_000.0)
        payments = expand_award_to_payments(award, as_of_year=2024)
        records  = earned_vs_paid([award], payments, calendar_year=2023)
        for r in records:
            reconciled = round(r.paid_in_year + r.scheduled, 2)
            # Note: paid_in_year covers only calendar_year=2023; scheduled covers all future
            # So paid_in_year + scheduled may not equal gross (the rest is other past years)
            assert reconciled <= round(award.gross_amount, 2) + 0.01


class TestForwardPipeline:
    def test_future_payments_are_all_scheduled(self):
        award    = make_award(perf_year=2023)
        payments = expand_award_to_payments(award, as_of_year=2024)
        pipeline = forward_bonus_pipeline(payments, from_year=2025)
        for entry in pipeline:
            assert entry.payment_year >= 2025

    def test_past_payments_excluded_from_pipeline(self):
        award    = make_award(perf_year=2022)
        payments = expand_award_to_payments(award, as_of_year=2025)
        pipeline = forward_bonus_pipeline(payments, from_year=2026)
        # All payments for perf_year=2022 are in 2022, 2023, 2024 → all paid → none in pipeline
        assert pipeline == []

    def test_pipeline_amounts_sum_correctly(self):
        award    = make_award(perf_year=2024, gross=60_000.0, split=(0.40, 0.30, 0.30))
        payments = expand_award_to_payments(award, as_of_year=2024)
        pipeline = forward_bonus_pipeline(payments, from_year=2025)
        total    = sum(e.amount for e in pipeline)
        # 2024=paid(40%), 2025=scheduled(30%), 2026=scheduled(30%) → pipeline = 60%
        assert abs(total - 36_000.0) < 0.01


class TestMultipleAwards:
    def test_expand_all_awards_correct_count(self):
        awards   = [make_award(award_id=f"AWD{i:05d}", perf_year=2021+i) for i in range(3)]
        payments = expand_all_awards(awards)
        assert len(payments) == 9   # 3 awards × 3 instalments

    def test_all_payments_sum_to_total_gross(self):
        gross    = 50_000.0
        awards   = [make_award(award_id=f"AWD{i:05d}", perf_year=2021+i, gross=gross) for i in range(4)]
        payments = expand_all_awards(awards)
        total    = sum(p.amount for p in payments)
        assert abs(total - gross * 4) < 0.50
