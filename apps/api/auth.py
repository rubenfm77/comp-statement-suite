"""
OIDCAuthenticator — FastAPI delivery layer auth.

In production: swap MockIdP for msal + OIDC discovery against Entra ID.
MockIdP is ONLY enabled when MOCK_IDP=true env var is set.

JWT: HS256, secret from JWT_SECRET env var, 8-hour expiry.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

JWT_SECRET: str = os.getenv("JWT_SECRET", "CHANGE-ME-IN-PRODUCTION")
JWT_ALGORITHM: str = "HS256"
JWT_EXPIRY_HOURS: int = 8
MOCK_IDP_ENABLED: bool = os.getenv("MOCK_IDP", "false").lower() == "true"

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Mock credentials — static known pairs for local development only
_MOCK_PASSWORD = "mock"


def _create_access_token(employee_id: str) -> str:
    """Create a signed JWT encoding the employee_id with 8h expiry."""
    expire = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRY_HOURS)
    payload = {
        "sub": employee_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> Optional[str]:
    """
    Decode a JWT and return the employee_id (sub claim).
    Returns None if the token is invalid or expired.
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        sub: Optional[str] = payload.get("sub")
        return sub
    except JWTError:
        return None


class MockIdP:
    """
    Local development identity provider.
    Accepts any employee_id that exists in the DB + the static mock password.
    MUST NOT be enabled in production.
    """

    def authenticate(self, employee_id: str, password: str) -> Optional[str]:
        if not MOCK_IDP_ENABLED:
            return None
        if password != _MOCK_PASSWORD:
            return None
        # Validate employee_id exists (import here to avoid circular deps)
        import sqlite3
        from pathlib import Path

        db_path = Path(os.getenv("DB_PATH", "../../comp.db")).resolve()
        try:
            con = sqlite3.connect(str(db_path))
            row = con.execute(
                "SELECT employee_id FROM employees WHERE employee_id = ?",
                (employee_id,),
            ).fetchone()
            con.close()
            return row[0] if row else None
        except Exception:
            return None


class OIDCAuthenticator:
    """
    Pluggable OIDC authenticator.

    For local dev: delegates to MockIdP when MOCK_IDP=true.
    For production: replace the body of `authenticate` with msal token exchange
    and OIDC discovery against Entra ID.
    """

    def __init__(self) -> None:
        self._mock_idp = MockIdP()

    def authenticate(self, credentials: dict) -> Optional[str]:
        """
        Validate credentials and return (employee_id, jwt_token) on success.
        Returns None on failure.
        """
        if MOCK_IDP_ENABLED:
            emp_id = self._mock_idp.authenticate(
                credentials.get("employee_id", ""),
                credentials.get("password", ""),
            )
            if emp_id:
                return emp_id
        # Production path: validate against real OIDC provider
        # Replace with: msal.ConfidentialClientApplication(...).acquire_token_...
        return None

    def issue_token(self, employee_id: str) -> str:
        return _create_access_token(employee_id)
