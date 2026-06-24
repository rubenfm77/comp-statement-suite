"""
Auth helper — verifies credentials against bcrypt hashes in fake_users.csv.
Used by all three delivery layers so auth logic lives in exactly one place.
No network, no database — just CSV + bcrypt.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

import bcrypt
import pandas as pd

_USERS_CSV = Path(__file__).parent / "fake_users.csv"


@dataclass(frozen=True)
class AuthUser:
    user_id:     str
    username:    str
    email:       str
    role:        str          # "admin" | "hr" | "manager" | "employee"
    employee_id: str


@lru_cache(maxsize=1)
def _load_users() -> pd.DataFrame:
    if not _USERS_CSV.exists():
        raise FileNotFoundError(
            f"User data not found at {_USERS_CSV}. "
            "Run `python core/auth/seed_users.py` first."
        )
    return pd.read_csv(_USERS_CSV, dtype=str)


def verify_password(username: str, password: str) -> Optional[AuthUser]:
    """
    Returns an AuthUser if username + password are valid, None otherwise.
    Timing-safe: bcrypt.checkpw runs even for unknown usernames.
    """
    df  = _load_users()
    row = df[df["username"] == username]

    dummy_hash = b"$2b$12$invalidhashfortimingpadding0000000000000000000000000"

    if row.empty:
        # Run the hash check anyway to prevent username enumeration via timing
        bcrypt.checkpw(b"x", dummy_hash)
        return None

    stored_hash = row.iloc[0]["password_hash"].encode()
    if not bcrypt.checkpw(password.encode(), stored_hash):
        return None

    r = row.iloc[0]
    return AuthUser(
        user_id     = r["user_id"],
        username    = r["username"],
        email       = r["email"],
        role        = r["role"],
        employee_id = r["employee_id"],
    )


def get_user_by_id(user_id: str) -> Optional[AuthUser]:
    df  = _load_users()
    row = df[df["user_id"] == user_id]
    if row.empty:
        return None
    r = row.iloc[0]
    return AuthUser(
        user_id     = r["user_id"],
        username    = r["username"],
        email       = r["email"],
        role        = r["role"],
        employee_id = r["employee_id"],
    )


if __name__ == "__main__":
    # Quick smoke-test
    user = verify_password("admin", "CompSuite2025!")
    if user:
        print(f"Login OK: {user.username} ({user.role}) -> employee {user.employee_id}")
    else:
        print("Login FAILED")
