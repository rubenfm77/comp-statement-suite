"""
Compensation Statement Suite — FastAPI Layer
============================================
Portfolio demo. No database, no external services.
Data: synthetic CSVs via core.loader.
Auth: bcrypt via core.auth.verify (POST /auth/login returns a session token).
"""

from __future__ import annotations

import os
import sys
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from core.auth.verify import verify_password, get_user_by_id, AuthUser
from core.loader import (
    employees,
    get_employee,
    get_employee_scenarios,
    get_direct_reports,
    summary_by_department,
    summary_by_level,
)

app = FastAPI(
    title="Comp Statement Suite API",
    description="HR compensation portal — synthetic demo data, no external services.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# ── Simple in-memory token store (demo only) ──────────────────────────────────
# Maps opaque token -> (user_id, expires_at)
_SESSIONS: dict[str, tuple[str, datetime]] = {}
_SESSION_TTL = timedelta(hours=8)

bearer = HTTPBearer()


def _issue_token(user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    _SESSIONS[token] = (user_id, datetime.now(timezone.utc) + _SESSION_TTL)
    return token


def _resolve_token(token: str) -> Optional[str]:
    entry = _SESSIONS.get(token)
    if not entry:
        return None
    user_id, expires_at = entry
    if datetime.now(timezone.utc) > expires_at:
        del _SESSIONS[token]
        return None
    return user_id


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
) -> AuthUser:
    user_id = _resolve_token(credentials.credentials)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session")
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


# ── Auth endpoints ────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token:       str
    user_id:     str
    username:    str
    role:        str
    employee_id: str
    expires_in:  int   # seconds


@app.post("/auth/login", response_model=LoginResponse)
def login(body: LoginRequest):
    user = verify_password(body.username, body.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = _issue_token(user.user_id)
    return LoginResponse(
        token=token,
        user_id=user.user_id,
        username=user.username,
        role=user.role,
        employee_id=user.employee_id,
        expires_in=int(_SESSION_TTL.total_seconds()),
    )


@app.post("/auth/logout")
def logout(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    _SESSIONS.pop(credentials.credentials, None)
    return {"detail": "logged out"}


# ── Employee endpoints ────────────────────────────────────────────────────────

@app.get("/me")
def get_me(user: AuthUser = Depends(get_current_user)):
    emp = get_employee(user.employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee profile not found")
    return {**emp, "role": user.role, "username": user.username}


@app.get("/employees")
def list_employees(user: AuthUser = Depends(get_current_user)):
    if user.role not in ("hr", "admin"):
        raise HTTPException(status_code=403, detail="HR/admin access required")
    df = employees()
    return df.to_dict(orient="records")


@app.get("/employees/{employee_id}")
def get_one_employee(employee_id: str, user: AuthUser = Depends(get_current_user)):
    if user.role not in ("hr", "admin") and user.employee_id != employee_id:
        raise HTTPException(status_code=403, detail="Access denied")
    emp = get_employee(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Not found")
    return emp


@app.get("/employees/{employee_id}/scenarios")
def get_scenarios(employee_id: str, user: AuthUser = Depends(get_current_user)):
    if user.role not in ("hr", "admin") and user.employee_id != employee_id:
        raise HTTPException(status_code=403, detail="Access denied")
    rows = get_employee_scenarios(employee_id)
    if not rows:
        raise HTTPException(status_code=404, detail="No scenario data found")
    return rows


@app.get("/employees/{employee_id}/reports")
def get_reports(employee_id: str, user: AuthUser = Depends(get_current_user)):
    if user.role not in ("manager", "hr", "admin") and user.employee_id != employee_id:
        raise HTTPException(status_code=403, detail="Access denied")
    df = get_direct_reports(employee_id)
    return df.to_dict(orient="records")


# ── Analytics endpoints ───────────────────────────────────────────────────────

@app.get("/analytics/by-department")
def dept_summary(user: AuthUser = Depends(get_current_user)):
    if user.role not in ("hr", "admin"):
        raise HTTPException(status_code=403, detail="HR/admin access required")
    df = summary_by_department()
    return df.to_dict(orient="records")


@app.get("/analytics/by-level")
def level_summary(user: AuthUser = Depends(get_current_user)):
    if user.role not in ("hr", "admin"):
        raise HTTPException(status_code=403, detail="HR/admin access required")
    df = summary_by_level()
    return df.to_dict(orient="records")


@app.get("/dashboard/summary")
def dashboard_summary(user: AuthUser = Depends(get_current_user)):
    emp = get_employee(user.employee_id)
    scenarios = get_employee_scenarios(user.employee_id)
    reports   = get_direct_reports(user.employee_id).to_dict(orient="records")

    return {
        "profile":   {**emp, "role": user.role} if emp else None,
        "scenarios": scenarios,
        "reports":   reports,
    }
