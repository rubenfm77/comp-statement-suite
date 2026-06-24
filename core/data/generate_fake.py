"""
Synthetic compensation data generator.
Run once: python core/data/generate_fake.py
Writes:
  core/data/fake_comp.csv           — one row per employee (current comp)
  core/data/fake_comp_scenarios.csv — three rows per employee (base/target/stretch)
No network, no database. Reproducible with seed 42.
"""

import numpy as np
import pandas as pd
from pathlib import Path

try:
    from faker import Faker
    _faker = Faker("en_GB")
    Faker.seed(42)
    def _fake_name() -> str:
        return _faker.name()
except ImportError:
    # Fallback synthetic names without Faker
    _FIRST = ["Ana","Ben","Carlos","Diana","Elena","Finn","Grace","Hugo",
               "Iris","Jack","Karen","Liam","Mia","Noah","Olivia","Pablo",
               "Quinn","Rosa","Sam","Tara","Uma","Victor","Wendy","Xander",
               "Yara","Zoe","Alex","Blake","Casey","Drew","Emery","Fallon",
               "Gael","Hana","Ivan","Jules","Kim","Leon","Maya","Noel"]
    _LAST  = ["Smith","Johnson","García","Müller","Dupont","Rossi","Silva",
               "Nguyen","Ahmed","Park","Chen","Kumar","Okafor","Hassan",
               "Petrov","Santos","Andersen","Kowalski","Mäkinen","Vlad",
               "Costa","Ferreira","Nkosi","Tanaka","Berg","Fischer","Weber",
               "Wagner","Becker","Hoffmann","Schneider","Meyer","Krause"]
    _rng_names = np.random.default_rng(42)
    def _fake_name() -> str:
        return (
            _FIRST[_rng_names.integers(len(_FIRST))] + " " +
            _LAST[_rng_names.integers(len(_LAST))]
        )


OUTPUT_DIR = Path(__file__).parent

N_EMPLOYEES = 200
SEED        = 42

DEPARTMENTS = ["Risk","Finance","Technology","Operations","Compliance",
               "Sales","HR","Treasury","Legal","Strategy"]
REGIONS     = ["London","Frankfurt","Madrid","Paris","Amsterdam",
               "New York","Singapore","Hong Kong","Dubai","Zurich"]
LEVELS      = ["A","B","C","D","E"]

# Salary range (EUR) per level
SALARY_RANGE = {
    "A": (32_000,  52_000),
    "B": (52_000,  85_000),
    "C": (85_000, 130_000),
    "D": (130_000,200_000),
    "E": (200_000,400_000),
}

# Bonus as fraction of base salary — (min, max) per level
BONUS_RANGE = {
    "A": (0.05, 0.15),
    "B": (0.15, 0.30),
    "C": (0.30, 0.60),
    "D": (0.60, 1.00),
    "E": (0.80, 1.50),
}

# Equity as fraction of base salary — (min, max) per level
EQUITY_RANGE = {
    "A": (0.00, 0.00),
    "B": (0.05, 0.15),
    "C": (0.10, 0.30),
    "D": (0.30, 0.70),
    "E": (0.50, 1.20),
}

# Scenario multipliers applied to each component
SCENARIOS = {
    "base":    {"salary": 1.00, "bonus": 1.00, "equity": 1.00},
    "target":  {"salary": 1.05, "bonus": 1.15, "equity": 1.20},
    "stretch": {"salary": 1.12, "bonus": 1.40, "equity": 1.60},
}


def _level_weights() -> list[float]:
    """Realistic pyramid: many A/B, few D/E."""
    return [0.28, 0.30, 0.22, 0.14, 0.06]


def generate_employees(rng: np.random.Generator) -> pd.DataFrame:
    levels = rng.choice(LEVELS, size=N_EMPLOYEES, p=_level_weights())
    depts  = rng.choice(DEPARTMENTS, size=N_EMPLOYEES)
    regions= rng.choice(REGIONS, size=N_EMPLOYEES)

    rows = []
    for i, (lvl, dept, region) in enumerate(zip(levels, depts, regions)):
        emp_id = f"EMP{i+1:04d}"

        sal_lo, sal_hi  = SALARY_RANGE[lvl]
        base_salary = round(rng.uniform(sal_lo, sal_hi) / 1000) * 1000

        bon_lo, bon_hi  = BONUS_RANGE[lvl]
        bonus = round(base_salary * rng.uniform(bon_lo, bon_hi) / 500) * 500

        eq_lo, eq_hi    = EQUITY_RANGE[lvl]
        equity = round(base_salary * rng.uniform(eq_lo, eq_hi) / 500) * 500

        total_comp = base_salary + bonus + equity

        hire_year = int(rng.integers(2010, 2025))

        rows.append({
            "employee_id": emp_id,
            "name":        _fake_name(),
            "department":  dept,
            "level":       lvl,
            "region":      region,
            "hire_year":   hire_year,
            "base_salary": base_salary,
            "bonus":       bonus,
            "equity":      equity,
            "total_comp":  total_comp,
        })

    df = pd.DataFrame(rows)

    # Assign manager_id: employees above level A get a manager one level up
    level_order = {l: i for i, l in enumerate(LEVELS)}
    for idx, row in df.iterrows():
        if row["level"] == "A":
            same_dept_higher = df[
                (df["department"] == row["department"]) &
                (df.index != idx) &
                (df["level"].map(level_order) > level_order[row["level"]])
            ]
        else:
            same_dept_higher = df[
                (df["department"] == row["department"]) &
                (df.index != idx) &
                (df["level"].map(level_order) == level_order[row["level"]] + 1)
            ]
        if not same_dept_higher.empty:
            df.at[idx, "manager_id"] = same_dept_higher.iloc[0]["employee_id"]
        else:
            df.at[idx, "manager_id"] = None

    return df


def generate_scenarios(employees: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, emp in employees.iterrows():
        for scenario, mults in SCENARIOS.items():
            base = round(emp["base_salary"] * mults["salary"] / 500) * 500
            bonus= round(emp["bonus"]       * mults["bonus"]  / 500) * 500
            equity=round(emp["equity"]      * mults["equity"] / 500) * 500
            rows.append({
                "employee_id": emp["employee_id"],
                "scenario":    scenario,
                "base_salary": base,
                "bonus":       bonus,
                "equity":      equity,
                "total_comp":  base + bonus + equity,
            })
    return pd.DataFrame(rows)


def main() -> None:
    np.random.seed(SEED)
    rng = np.random.default_rng(SEED)

    print("Generating employees…")
    employees = generate_employees(rng)

    print("Generating scenarios…")
    scenarios = generate_scenarios(employees)

    comp_path     = OUTPUT_DIR / "fake_employees.csv"
    scenario_path = OUTPUT_DIR / "fake_comp_scenarios.csv"

    employees.to_csv(comp_path,     index=False)
    scenarios.to_csv(scenario_path, index=False)

    print(f"  {len(employees)} employees  -> {comp_path}")
    print(f"  {len(scenarios)} scenario rows -> {scenario_path}")
    print("Done.")


if __name__ == "__main__":
    main()
