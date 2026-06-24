"""
Shared fixtures for the test suite.
All tests use an in-memory SQLite database seeded deterministically.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

# Make sure `core` and `data` are importable without install
sys.path.insert(0, str(Path(__file__).parent.parent))

from data.seed import seed as rebuild_db, DB_PATH


@pytest.fixture(scope="session")
def db_path(tmp_path_factory) -> Path:
    """Build the database once per test session into a temp directory."""
    p = tmp_path_factory.mktemp("db") / "comp_test.db"
    rebuild_db(p)
    return p


@pytest.fixture
def con(db_path) -> sqlite3.Connection:
    """Fresh read-only-ish connection per test (no commit isolation needed)."""
    c = sqlite3.connect(db_path)
    c.row_factory = sqlite3.Row
    yield c
    c.close()


@pytest.fixture(scope="session")
def all_employee_ids(db_path) -> list[str]:
    c = sqlite3.connect(db_path)
    rows = c.execute("SELECT employee_id FROM employees").fetchall()
    c.close()
    return [r[0] for r in rows]


@pytest.fixture(scope="session")
def sample_employee_id(all_employee_ids) -> str:
    """A deterministic non-admin employee to use in isolation tests."""
    return all_employee_ids[5]   # index 5 is always a regular employee after seeding


@pytest.fixture(scope="session")
def other_employee_id(all_employee_ids, sample_employee_id) -> str:
    """A different employee — used to probe isolation."""
    for eid in all_employee_ids:
        if eid != sample_employee_id:
            return eid
    raise RuntimeError("Need at least 2 employees in test DB")
