# DAX Measures — Compensation Statement Suite

All measures go in a dedicated `_Measures` table (hidden from report view).
Currency is EUR throughout. Amounts in raw EUR; divide by 1000 for K€ display.

---

## Base Compensation Measures

```dax
// ── Current Year Base Salary ────────────────────────────────────────────────
Base Salary Current Year =
CALCULATE(
    SUM(fact_compensation[base_salary]),
    dim_year[is_current] = TRUE()
)

// ── Current Year Total Comp ─────────────────────────────────────────────────
Total Comp Current Year =
CALCULATE(
    SUM(fact_compensation[total_comp]),
    dim_year[is_current] = TRUE()
)

// ── Current Year Bonus Paid ─────────────────────────────────────────────────
Bonus Paid Current Year =
CALCULATE(
    SUM(fact_compensation[bonus_paid]),
    dim_year[is_current] = TRUE()
)

// ── Current Year Total Fixed ────────────────────────────────────────────────
Total Fixed Current Year =
CALCULATE(
    SUM(fact_compensation[total_fixed]),
    dim_year[is_current] = TRUE()
)
```

---

## YoY Delta Measures

```dax
// ── YoY Base Salary (Absolute) ──────────────────────────────────────────────
YoY Base Salary Δ =
VAR CurrentYear = CALCULATE(SUM(fact_compensation[base_salary]), dim_year[is_current] = TRUE())
VAR PriorYear   = CALCULATE(
    SUM(fact_compensation[base_salary]),
    FILTER(dim_year, dim_year[year] = MAX(dim_year[year]) - 1)
)
RETURN CurrentYear - PriorYear

// ── YoY Base Salary (%) ─────────────────────────────────────────────────────
YoY Base Salary % =
VAR CurrentYear = CALCULATE(SUM(fact_compensation[base_salary]), dim_year[is_current] = TRUE())
VAR PriorYear   = CALCULATE(
    SUM(fact_compensation[base_salary]),
    FILTER(dim_year, dim_year[year] = MAX(dim_year[year]) - 1)
)
RETURN IF(PriorYear = 0, BLANK(), DIVIDE(CurrentYear - PriorYear, ABS(PriorYear)))

// ── YoY Total Comp (%) ──────────────────────────────────────────────────────
YoY Total Comp % =
VAR CurrentYear = CALCULATE(SUM(fact_compensation[total_comp]), dim_year[is_current] = TRUE())
VAR PriorYear   = CALCULATE(
    SUM(fact_compensation[total_comp]),
    FILTER(dim_year, dim_year[year] = MAX(dim_year[year]) - 1)
)
RETURN IF(PriorYear = 0, BLANK(), DIVIDE(CurrentYear - PriorYear, ABS(PriorYear)))
```

---

## Bonus Deferred-Ledger Measures

```dax
// ── Total Earned (sum of all gross awards) ──────────────────────────────────
Total Earned =
SUM(fact_bonus_payments[amount])

// ── Total Paid (instalments already received) ───────────────────────────────
Total Paid =
CALCULATE(
    SUM(fact_bonus_payments[amount]),
    dim_payment_status[is_paid] = TRUE()
)

// ── Total Scheduled (locked-in future instalments) ──────────────────────────
Total Scheduled =
CALCULATE(
    SUM(fact_bonus_payments[amount]),
    dim_payment_status[is_paid] = FALSE()
)

// ── Bonus Paid in a Specific Calendar Year ──────────────────────────────────
// Use the INACTIVE payment_year relationship via USERELATIONSHIP
Bonus Paid by Payment Year =
CALCULATE(
    SUM(fact_bonus_payments[amount]),
    USERELATIONSHIP(fact_bonus_payments[payment_year], dim_year[year]),
    dim_payment_status[is_paid] = TRUE()
)

// ── Forward Pipeline (scheduled, future years only) ─────────────────────────
Forward Pipeline =
CALCULATE(
    SUM(fact_bonus_payments[amount]),
    USERELATIONSHIP(fact_bonus_payments[payment_year], dim_year[year]),
    dim_payment_status[is_paid] = FALSE(),
    dim_year[year] > YEAR(TODAY())
)

// ── Deferred Pipeline (scheduled, current + future) ─────────────────────────
Deferred Pipeline All =
CALCULATE(
    SUM(fact_bonus_payments[amount]),
    dim_payment_status[is_paid] = FALSE()
)
```

---

## Ratio Measures

```dax
// ── Bonus as % of Total Comp ────────────────────────────────────────────────
Bonus % of Total Comp =
DIVIDE(
    [Bonus Paid Current Year],
    [Total Comp Current Year],
    0
)

// ── Fixed Pay % of Total Comp ───────────────────────────────────────────────
Fixed Pay % =
DIVIDE(
    [Total Fixed Current Year],
    [Total Comp Current Year],
    0
)
```

---

## Display Formatting

Apply these format strings in the column/measure formatting pane:

| Measure | Format string |
|---|---|
| All EUR amounts | `€#,0` |
| All % measures | `+0.0%;-0.0%;0.0%` |
| YoY Δ absolute | `€+#,0;€-#,0;€0` |

---

## Suggested Visuals

| Visual | X-Axis / Slicer | Values | Notes |
|---|---|---|---|
| Card | — | Total Comp Current Year | KPI headline |
| Card + delta | — | YoY Total Comp % | Conditional formatting |
| Clustered bar | dim_year[year_label] | Base Salary, Bonus Paid, Car, Pension, Healthcare | Stacked for breakdown |
| Line | dim_year[year_label] | All comp components | Toggle via slicer |
| Stacked bar | dim_year[year_label] (payment) | Bonus Paid by Payment Year + Total Scheduled | Deferred schedule view |
| Table | Award, Perf Year, Gross, Paid, Scheduled | — | Bonus ledger detail |
