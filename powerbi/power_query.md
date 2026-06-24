# Power Query (M) Transformations

These M scripts run inside Power BI Desktop's Power Query editor.
Paste each block into **Home → Advanced Editor** for the relevant query.

---

## employees → dim_employee

```m
let
    Source      = Odbc.Query("dsn=CompDB", "SELECT * FROM employees"),
    Rename      = Table.RenameColumns(Source, {{"id", "employee_id"}}),
    TypeCast    = Table.TransformColumnTypes(Rename, {
                      {"employee_id", type text},
                      {"full_name",   type text},
                      {"department",  type text},
                      {"job_band",    type text},
                      {"location",    type text},
                      {"manager_id",  type text},
                      {"hire_date",   type date},
                      {"email",       type text}
                  }),
    CleanNulls  = Table.ReplaceValue(TypeCast, null, "—", Replacer.ReplaceValue, {"manager_id"})
in
    CleanNulls
```

---

## compensation_yearly → fact_compensation

```m
let
    Source      = Odbc.Query("dsn=CompDB", "SELECT * FROM compensation_yearly"),
    TypeCast    = Table.TransformColumnTypes(Source, {
                      {"employee_id",   type text},
                      {"year",          Int64.Type},
                      {"base_salary",   type number},
                      {"bonus_paid",    type number},
                      {"car_allowance", type number},
                      {"healthcare",    type number},
                      {"pension",       type number},
                      {"other",         type number}
                  }),
    // Derived columns (mirror Python core logic)
    AddFixed    = Table.AddColumn(TypeCast, "total_fixed", each
                      [base_salary] + [car_allowance] + [healthcare] + [pension] + [other],
                      type number),
    AddTotal    = Table.AddColumn(AddFixed, "total_comp", each
                      [total_fixed] + [bonus_paid],
                      type number)
in
    AddTotal
```

---

## bonus_awards + bonus_payments → fact_bonus_payments

```m
let
    // Load awards
    Awards      = Odbc.Query("dsn=CompDB", "SELECT * FROM bonus_awards"),
    // Load payments expanded view (created by seed.py / expand_award_to_payments)
    Payments    = Odbc.Query("dsn=CompDB",
                      "SELECT ba.award_id,
                              ba.employee_id,
                              ba.perf_year        AS performance_year,
                              bp.payment_year,
                              bp.amount,
                              bp.status,
                              ba.award_id || '_i' || bp.instalment_index AS payment_id
                       FROM   bonus_awards ba
                       JOIN   bonus_payments bp ON bp.award_id = ba.award_id"),
    TypeCast    = Table.TransformColumnTypes(Payments, {
                      {"payment_id",       type text},
                      {"award_id",         type text},
                      {"employee_id",      type text},
                      {"performance_year", Int64.Type},
                      {"payment_year",     Int64.Type},
                      {"amount",           type number},
                      {"status",           type text}
                  })
in
    TypeCast
```

---

## dim_year (generated, not from DB)

```m
let
    YearList    = {2021..2028},
    AsTable     = Table.FromList(YearList, Splitter.SplitByNothing(), {"year"}),
    TypeCast    = Table.TransformColumnTypes(AsTable, {{"year", Int64.Type}}),
    AddLabel    = Table.AddColumn(TypeCast, "year_label", each "FY " & Text.From([year]), type text),
    CurrentYear = Date.Year(DateTime.LocalNow()),
    AddCurrent  = Table.AddColumn(AddLabel, "is_current", each [year] = CurrentYear, type logical)
in
    AddCurrent
```

---

## dim_payment_status (hardcoded reference table)

```m
let
    Rows        = #table(
                      {"status", "status_label", "is_paid"},
                      {
                          {"paid",      "Paid",              true},
                          {"scheduled", "Scheduled (Future)", false}
                      }
                  ),
    TypeCast    = Table.TransformColumnTypes(Rows, {
                      {"status",       type text},
                      {"status_label", type text},
                      {"is_paid",      type logical}
                  })
in
    TypeCast
```

---

## Using CSV files instead of ODBC

If you loaded CSV files (via `python data/export_csv.py`), replace the ODBC
sources with `Csv.Document` calls:

```m
// Example: employees.csv
let
    Source   = Csv.Document(File.Contents("C:\path\to\powerbi\data\employees.csv"),
                   [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ...
```

The remaining transformation steps are identical.

---

## Refresh schedule

1. In Power BI Desktop: **Home → Refresh** to rebuild from the local DB / CSV.
2. After publishing to the Service: **Dataset → Schedule refresh** (requires
   an on-premises data gateway for SQLite ODBC; CSV approach avoids this).
3. For the demo / portfolio presentation, load the CSV files once — the
   synthetic data does not change, so no scheduled refresh is needed.
