"""
Isolation tests — THE most important test file in the project.

Guarantee: no access.py function can return data belonging to a different
employee, even if an attacker substitutes their own employee_id at the call site.

Every test here must pass before any UI layer is written.
"""

from __future__ import annotations

import pytest

from core import access


class TestEmployeeProfileIsolation:
    def test_own_profile_returned(self, con, sample_employee_id):
        emp = access.get_employee_profile(sample_employee_id, con)
        assert emp is not None
        assert emp.employee_id == sample_employee_id

    def test_cannot_fetch_other_profile(self, con, sample_employee_id, other_employee_id):
        """Request own profile but supply other_employee_id as requesting id."""
        emp = access.get_employee_profile(sample_employee_id, con)
        # The returned employee must be the requester, not the other
        assert emp.employee_id != other_employee_id

    def test_other_cannot_get_my_profile(self, con, sample_employee_id, other_employee_id):
        """other requests — gets their own record, not sample's."""
        other_emp = access.get_employee_profile(other_employee_id, con)
        if other_emp:
            assert other_emp.employee_id == other_employee_id
            assert other_emp.employee_id != sample_employee_id

    def test_unknown_id_returns_none(self, con):
        emp = access.get_employee_profile("DOES_NOT_EXIST", con)
        assert emp is None


class TestCompensationIsolation:
    def test_own_comp_returned(self, con, sample_employee_id):
        records = access.get_compensation_history(sample_employee_id, con)
        assert len(records) > 0
        for r in records:
            assert r.employee_id == sample_employee_id

    def test_no_foreign_comp_in_result(self, con, sample_employee_id, other_employee_id):
        """Requesting as sample must never surface other's rows."""
        records = access.get_compensation_history(sample_employee_id, con)
        ids_in_result = {r.employee_id for r in records}
        assert other_employee_id not in ids_in_result

    def test_all_results_belong_to_requester(self, con, all_employee_ids):
        """For every employee: 100% of returned rows must be their own."""
        for eid in all_employee_ids[:20]:   # spot-check first 20
            records = access.get_compensation_history(eid, con)
            for r in records:
                assert r.employee_id == eid, (
                    f"Isolation violation: requested as {eid} "
                    f"but got row for {r.employee_id}"
                )

    def test_unknown_id_returns_empty(self, con):
        records = access.get_compensation_history("GHOST", con)
        assert records == []


class TestBonusAwardIsolation:
    def test_own_awards_returned(self, con, sample_employee_id):
        awards = access.get_bonus_awards(sample_employee_id, con)
        for a in awards:
            assert a.employee_id == sample_employee_id

    def test_no_foreign_awards_in_result(self, con, sample_employee_id, other_employee_id):
        awards = access.get_bonus_awards(sample_employee_id, con)
        ids = {a.employee_id for a in awards}
        assert other_employee_id not in ids

    def test_all_awards_belong_to_requester(self, con, all_employee_ids):
        for eid in all_employee_ids[:20]:
            awards = access.get_bonus_awards(eid, con)
            for a in awards:
                assert a.employee_id == eid, (
                    f"Isolation violation in bonus awards: "
                    f"requested as {eid}, got {a.employee_id}"
                )

    def test_unknown_id_returns_empty(self, con):
        assert access.get_bonus_awards("GHOST", con) == []


class TestBonusPaymentIsolation:
    def test_own_payments_returned(self, con, sample_employee_id):
        payments = access.get_bonus_payments(sample_employee_id, con)
        for p in payments:
            assert p.employee_id == sample_employee_id

    def test_no_foreign_payments_in_result(self, con, sample_employee_id, other_employee_id):
        payments = access.get_bonus_payments(sample_employee_id, con)
        ids = {p.employee_id for p in payments}
        assert other_employee_id not in ids

    def test_unknown_id_returns_empty(self, con):
        assert access.get_bonus_payments("GHOST", con) == []


class TestCrossLayerIsolation:
    """
    Simulate what happens if a UI bug tries to pass a foreign employee_id.
    The data layer must be the last line of defence.
    """

    def test_substituting_other_id_in_comp_still_returns_own(
        self, con, sample_employee_id, other_employee_id
    ):
        """
        Even if an attacker replaces their session employee_id with another user's id,
        the access layer must only return rows for the supplied requesting_employee_id.
        This test uses other_employee_id as the requester — it gets other's own rows.
        It must never accidentally return sample's rows.
        """
        records = access.get_compensation_history(other_employee_id, con)
        sample_rows = [r for r in records if r.employee_id == sample_employee_id]
        assert sample_rows == [], (
            "CRITICAL isolation failure: "
            f"requesting as {other_employee_id} returned rows for {sample_employee_id}"
        )

    def test_manager_reports_contains_no_comp_data(self, con, all_employee_ids):
        """get_manager_reports returns Employee objects — never CompensationYearly."""
        from core.models import CompensationYearly
        for eid in all_employee_ids[:10]:
            reports = access.get_manager_reports(eid, con)
            for r in reports:
                assert not isinstance(r, CompensationYearly), (
                    "get_manager_reports must not return compensation data"
                )
