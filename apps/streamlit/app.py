"""
Compensation Statement Suite — Streamlit POC
============================================
Portfolio demo: 3 delivery options for HR comp statements.
Data: synthetic CSVs in core/data/ (no network, no database).
Auth: bcrypt via core/auth/verify.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Ensure repo root is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.auth.verify import verify_password
from core.loader import (
    employees,
    get_employee,
    get_employee_scenarios,
    get_direct_reports,
    summary_by_department,
    summary_by_level,
    scenario_pivot,
)

st.set_page_config(
    page_title="Comp Statement Suite",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

_EUR = lambda v: f"€{v:,.0f}"

# ── Auth ──────────────────────────────────────────────────────────────────────

def _login() -> None:
    st.title("📊 Compensation Statement Suite")
    st.caption("HR Compensation Portal — Demo")
    col, _ = st.columns([1, 2])
    with col:
        with st.form("login"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Sign In", use_container_width=True):
                user = verify_password(username, password)
                if user:
                    st.session_state["user"] = user
                    st.rerun()
                else:
                    st.error("Invalid credentials.")
    st.info("Demo credentials in **DEMO_CREDENTIALS.md** — password: `CompSuite2025!`")


# ── Sidebar ───────────────────────────────────────────────────────────────────

def _sidebar(user) -> str:
    with st.sidebar:
        st.markdown(f"### 👤 {user.username}")
        st.caption(f"Role: **{user.role}** | EMP: {user.employee_id}")
        st.divider()
        pages = ["My Statement", "Scenario Comparison"]
        if user.role in ("manager",):
            pages.append("My Team")
        if user.role in ("hr", "admin"):
            pages += ["Company Overview", "Department Breakdown"]
        page = st.radio("Navigate", pages, label_visibility="collapsed")
        st.divider()
        if st.button("Logout", use_container_width=True):
            del st.session_state["user"]
            st.rerun()
    return page  # type: ignore[return-value]


# ── Pages ─────────────────────────────────────────────────────────────────────

def _page_my_statement(emp_id: str) -> None:
    emp = get_employee(emp_id)
    if not emp:
        st.error(f"Employee {emp_id} not found in dataset.")
        return

    st.header(f"My Compensation — {emp['name']}")
    st.caption(f"{emp['department']} · Level {emp['level']} · {emp['region']}")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Comp",   _EUR(emp["total_comp"]))
    c2.metric("Base Salary",  _EUR(emp["base_salary"]))
    c3.metric("Bonus",        _EUR(emp["bonus"]))
    c4.metric("Equity",       _EUR(emp["equity"]))

    st.divider()
    st.subheader("Comp Breakdown")

    chart_df = pd.DataFrame({
        "Component": ["Base Salary", "Bonus", "Equity"],
        "Amount":    [emp["base_salary"], emp["bonus"], emp["equity"]],
    }).set_index("Component")
    st.bar_chart(chart_df)

    st.subheader("Details")
    st.table(pd.DataFrame([{
        "Employee ID": emp["employee_id"],
        "Department":  emp["department"],
        "Level":       emp["level"],
        "Region":      emp["region"],
        "Hire Year":   emp["hire_year"],
        "Base Salary": _EUR(emp["base_salary"]),
        "Bonus":       _EUR(emp["bonus"]),
        "Equity":      _EUR(emp["equity"]),
        "Total Comp":  _EUR(emp["total_comp"]),
    }]).T.rename(columns={0: "Value"}))


def _page_scenarios(emp_id: str) -> None:
    emp = get_employee(emp_id)
    rows = get_employee_scenarios(emp_id)
    if not rows or not emp:
        st.warning("No scenario data found.")
        return

    st.header(f"Comp Scenarios — {emp['name']}")
    st.caption("Three compensation scenarios: Base (current), Target (+5% salary, +15% bonus), Stretch (+12% salary, +40% bonus, +60% equity)")

    df = pd.DataFrame(rows).set_index("scenario")
    df = df[["base_salary", "bonus", "equity", "total_comp"]]
    df.columns = ["Base Salary", "Bonus", "Equity", "Total Comp"]
    df.index = ["Base", "Target", "Stretch"]

    # KPI comparison
    cols = st.columns(3)
    for col, (scenario, row) in zip(cols, df.iterrows()):
        with col:
            st.metric(f"Total Comp ({scenario})", _EUR(row["Total Comp"]))

    st.divider()

    tab_bar, tab_table = st.tabs(["Chart", "Table"])

    with tab_bar:
        chart_data = df[["Base Salary", "Bonus", "Equity"]]
        st.bar_chart(chart_data)

    with tab_table:
        display = df.copy()
        for col in display.columns:
            if col != "Total Comp":
                display[col] = display[col].apply(_EUR)
        display["Total Comp"] = display["Total Comp"].apply(_EUR)
        st.dataframe(display, use_container_width=True)

    st.divider()
    st.subheader("Total Comp Uplift")
    base_total = df.loc["Base", "Total Comp"]
    for scenario in ["Target", "Stretch"]:
        delta = df.loc[scenario, "Total Comp"] - base_total
        pct   = delta / base_total * 100
        st.write(f"**{scenario}:** +{_EUR(delta)} (+{pct:.1f}% vs Base)")


def _page_my_team(emp_id: str) -> None:
    reports = get_direct_reports(emp_id)
    st.header("My Team")
    if reports.empty:
        st.info("No direct reports found for your employee ID.")
        return
    st.caption(f"{len(reports)} direct report(s)")
    st.dataframe(
        reports.rename(columns={
            "employee_id": "Employee ID", "name": "Name",
            "department": "Department", "level": "Level", "region": "Region"
        }),
        use_container_width=True,
        hide_index=True,
    )
    st.info("Comp data is not shown for reports — each employee views their own statement.")


def _page_company_overview() -> None:
    st.header("Company Overview")
    df = employees()
    st.caption(f"{len(df)} employees across {df['department'].nunique()} departments and {df['level'].nunique()} levels")

    c1, c2, c3 = st.columns(3)
    c1.metric("Employees",      len(df))
    c2.metric("Median Total Comp", _EUR(df["total_comp"].median()))
    c3.metric("Departments",    df["department"].nunique())

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("By Department")
        dept = summary_by_department().set_index("department")
        st.bar_chart(dept["median_total"].rename("Median Total Comp"))

    with col_b:
        st.subheader("By Level")
        lvl = summary_by_level().set_index("level")
        st.bar_chart(lvl["median_total"].rename("Median Total Comp"))


def _page_dept_breakdown() -> None:
    st.header("Department Breakdown")
    df = employees()

    dept_choice = st.selectbox("Department", sorted(df["department"].unique()))
    dept_df = df[df["department"] == dept_choice].copy()

    c1, c2, c3 = st.columns(3)
    c1.metric("Headcount",       len(dept_df))
    c2.metric("Median Total Comp", _EUR(dept_df["total_comp"].median()))
    c3.metric("Avg Base Salary",  _EUR(dept_df["base_salary"].mean()))

    st.divider()
    tab_level, tab_region, tab_table = st.tabs(["By Level", "By Region", "Employee Table"])

    with tab_level:
        lvl_data = dept_df.groupby("level")["total_comp"].median().rename("Median Total Comp")
        st.bar_chart(lvl_data)

    with tab_region:
        reg_data = dept_df.groupby("region")["total_comp"].median().rename("Median Total Comp")
        st.bar_chart(reg_data)

    with tab_table:
        cols_show = ["employee_id", "name", "level", "region", "base_salary", "bonus", "equity", "total_comp"]
        show = dept_df[cols_show].copy()
        for c in ["base_salary", "bonus", "equity", "total_comp"]:
            show[c] = show[c].apply(_EUR)
        st.dataframe(show.rename(columns={
            "employee_id": "ID", "name": "Name", "level": "Level", "region": "Region",
            "base_salary": "Base", "bonus": "Bonus", "equity": "Equity", "total_comp": "Total"
        }), use_container_width=True, hide_index=True)


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    if "user" not in st.session_state:
        _login()
        return

    user = st.session_state["user"]
    page = _sidebar(user)

    if page == "My Statement":
        _page_my_statement(user.employee_id)
    elif page == "Scenario Comparison":
        _page_scenarios(user.employee_id)
    elif page == "My Team":
        _page_my_team(user.employee_id)
    elif page == "Company Overview":
        _page_company_overview()
    elif page == "Department Breakdown":
        _page_dept_breakdown()


main()
