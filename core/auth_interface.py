"""
Abstract Authenticator — the contract every delivery layer must implement.
The core never imports a concrete auth implementation; layers inject theirs.
"""

from __future__ import annotations

from typing import Optional, Protocol, runtime_checkable


@runtime_checkable
class Authenticator(Protocol):
    """
    Minimal auth contract.

    Streamlit layer  → LocalBcryptAuthenticator   (session-scoped, bcrypt passwords)
    FastAPI layer    → OIDCAuthenticator           (JWT from Entra ID / mock IdP)
    Power BI layer   → Not applicable (RLS in Power BI Service via UPN)
    """

    def authenticate(self, credentials: dict) -> Optional[str]:
        """
        Validate credentials and return the employee_id on success, None on failure.
        Implementations must:
          - Never reveal whether the employee_id exists (no username enumeration).
          - Apply lockout after MAX_FAILED_ATTEMPTS consecutive failures.
          - Hash passwords with bcrypt or delegate entirely to the IdP (OIDC).
        """
        ...

    def get_current_employee_id(self) -> Optional[str]:
        """
        Return the employee_id of the currently authenticated user in this
        request/session context, or None if unauthenticated.
        Implementations must read from server-side session / JWT — NEVER
        from a client-supplied parameter.
        """
        ...

    def has_role(self, employee_id: str, role: str) -> bool:
        """
        Return True if the employee holds the given role.
        Role strings: "employee" | "admin" | "hr"
        """
        ...

    def logout(self) -> None:
        """Invalidate the current session / token."""
        ...


class UnauthenticatedError(Exception):
    """Raised when a protected resource is accessed without a valid session."""


class LockedOutError(Exception):
    """Raised when the account is temporarily locked after too many failures."""


class MustChangePasswordError(Exception):
    """Raised when the account requires a password reset before proceeding."""
