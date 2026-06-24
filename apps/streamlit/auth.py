"""
LocalBcryptAuthenticator — Streamlit delivery layer auth.

Security properties:
  - bcrypt for password hashing; SHA256 temp hashes (from seed) are upgraded on
    first successful login.
  - MAX_FAILED_ATTEMPTS = 5, then 15-minute lockout stored in DB.
  - must_change_password = 1 forces password-change screen before dashboard.
  - No username enumeration — identical error whether user does not exist or
    password is wrong.
  - Session stores ONLY employee_id in st.session_state["employee_id"].
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import bcrypt
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

MAX_FAILED_ATTEMPTS: int = 5
LOCKOUT_MINUTES: int = 15
ALLOW_PASSWORD_CHANGE: bool = os.getenv("ALLOW_PASSWORD_CHANGE", "true").lower() == "true"

_DB_PATH: Path = Path(os.getenv("DB_PATH", "../../comp.db"))


def _get_db_path() -> Path:
    """Resolve DB path relative to this file if not absolute."""
    p = Path(os.getenv("DB_PATH", str(Path(__file__).parent / ".." / ".." / "comp.db")))
    return p.resolve()


def _connect() -> sqlite3.Connection:
    con = sqlite3.connect(str(_get_db_path()), check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def _sha256(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def _bcrypt_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def _bcrypt_verify(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except Exception:
        return False


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class LocalBcryptAuthenticator:
    """
    Implements core.auth_interface.Authenticator for the Streamlit layer.
    All state mutations (lockout, password upgrade, must_change_password) write
    to the same comp.db used by core.access.
    """

    # ── authenticate ──────────────────────────────────────────────────────────

    def authenticate(self, credentials: dict) -> Optional[str]:
        """
        Validate username + password.
        Returns employee_id on success; None on failure.
        Never raises — errors are surfaced as None with a uniform message.
        Side-effects: increments failed_attempts, sets locked_until, upgrades
        SHA256 → bcrypt hash on first successful login.
        """
        username: str = credentials.get("username", "").strip()
        password: str = credentials.get("password", "")

        if not username or not password:
            return None

        con = _connect()
        try:
            row = con.execute(
                """
                SELECT employee_id, password_hash, must_change_password,
                       failed_attempts, locked_until
                FROM employees
                WHERE email = ? OR employee_id = ?
                """,
                (username, username),
            ).fetchone()

            # Constant-time branch — same code path whether user exists or not
            if row is None:
                # Run a dummy bcrypt check to prevent timing attacks
                bcrypt.checkpw(b"dummy", bcrypt.hashpw(b"dummy", bcrypt.gensalt()))
                return None

            emp_id: str = row["employee_id"]
            stored_hash: str = row["password_hash"]
            failed: int = row["failed_attempts"] or 0
            locked_until_str: Optional[str] = row["locked_until"]

            # Check lockout
            if locked_until_str:
                locked_until = datetime.fromisoformat(locked_until_str)
                if datetime.now(timezone.utc) < locked_until:
                    # Still locked — return None (same as wrong password)
                    return None
                else:
                    # Lockout expired — reset counter
                    con.execute(
                        "UPDATE employees SET failed_attempts = 0, locked_until = NULL WHERE employee_id = ?",
                        (emp_id,),
                    )
                    con.commit()
                    failed = 0

            # Verify password — support both SHA256 (seed) and bcrypt
            verified = False
            if stored_hash.startswith("$2b$") or stored_hash.startswith("$2a$"):
                verified = _bcrypt_verify(password, stored_hash)
            else:
                # Legacy SHA256 temp hash from seed
                verified = stored_hash == _sha256(password)

            if not verified:
                # Increment failure counter
                new_failed = failed + 1
                if new_failed >= MAX_FAILED_ATTEMPTS:
                    locked_until = datetime.now(timezone.utc) + timedelta(minutes=LOCKOUT_MINUTES)
                    con.execute(
                        """UPDATE employees
                           SET failed_attempts = ?, locked_until = ?
                           WHERE employee_id = ?""",
                        (new_failed, locked_until.isoformat(), emp_id),
                    )
                else:
                    con.execute(
                        "UPDATE employees SET failed_attempts = ? WHERE employee_id = ?",
                        (new_failed, emp_id),
                    )
                con.commit()
                return None

            # Success — reset failure counter and upgrade hash if needed
            updates: dict = {"failed_attempts": 0, "locked_until": None}
            if not (stored_hash.startswith("$2b$") or stored_hash.startswith("$2a$")):
                updates["password_hash"] = _bcrypt_hash(password)

            set_clauses = ", ".join(f"{k} = ?" for k in updates)
            con.execute(
                f"UPDATE employees SET {set_clauses} WHERE employee_id = ?",
                (*updates.values(), emp_id),
            )
            con.commit()
            return emp_id

        finally:
            con.close()

    # ── session helpers ───────────────────────────────────────────────────────

    def get_current_employee_id(self) -> Optional[str]:
        """Read employee_id from Streamlit session state."""
        return st.session_state.get("employee_id")

    def has_role(self, employee_id: str, role: str) -> bool:
        con = _connect()
        try:
            row = con.execute(
                "SELECT role FROM employees WHERE employee_id = ?",
                (employee_id,),
            ).fetchone()
            return bool(row and row["role"] == role)
        finally:
            con.close()

    def logout(self) -> None:
        """Clear session state."""
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

    # ── password change ───────────────────────────────────────────────────────

    def must_change_password(self, employee_id: str) -> bool:
        con = _connect()
        try:
            row = con.execute(
                "SELECT must_change_password FROM employees WHERE employee_id = ?",
                (employee_id,),
            ).fetchone()
            return bool(row and row["must_change_password"])
        finally:
            con.close()

    def change_password(self, employee_id: str, new_password: str) -> bool:
        """Update password to new bcrypt hash and clear must_change_password flag."""
        if not ALLOW_PASSWORD_CHANGE:
            return False
        if len(new_password) < 8:
            return False
        new_hash = _bcrypt_hash(new_password)
        con = _connect()
        try:
            con.execute(
                """UPDATE employees
                   SET password_hash = ?, must_change_password = 0
                   WHERE employee_id = ?""",
                (new_hash, employee_id),
            )
            con.commit()
            return True
        finally:
            con.close()
