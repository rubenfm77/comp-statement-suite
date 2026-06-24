"""
Demo user seed — generates core/auth/fake_users.csv.
Run once: python core/auth/seed_users.py

Passwords are bcrypt-hashed. Cleartext demo password is in DEMO_CREDENTIALS.md.
Never store plaintext passwords in any data file or source file.
"""

import csv
from pathlib import Path

import bcrypt
from faker import Faker

Faker.seed(42)
fake = Faker("en_GB")

OUTPUT_FILE  = Path(__file__).parent / "fake_users.csv"
DEMO_PASSWORD = "CompSuite2025!"   # shared demo password — documented in DEMO_CREDENTIALS.md

SEED_USERS = [
    # (user_id, username, email, role, employee_id)
    ("USR001", "admin",          "admin@compbank.demo",    "admin",    "EMP0001"),
    ("USR002", "hr.manager",     "hr@compbank.demo",       "hr",       "EMP0002"),
    ("USR003", "alice.manager",  "alice@compbank.demo",    "manager",  "EMP0003"),
    ("USR004", "bob.employee",   "bob@compbank.demo",      "employee", "EMP0004"),
    ("USR005", "carol.employee", "carol@compbank.demo",    "employee", "EMP0005"),
    ("USR006", "dave.manager",   "dave@compbank.demo",     "manager",  "EMP0006"),
    ("USR007", "eve.employee",   "eve@compbank.demo",      "employee", "EMP0007"),
    ("USR008", "frank.hr",       "frank.hr@compbank.demo", "hr",       "EMP0008"),
    ("USR009", "grace.employee", "grace@compbank.demo",    "employee", "EMP0009"),
    ("USR010", "henry.admin",    "henry@compbank.demo",    "admin",    "EMP0010"),
]


def _hash(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def main() -> None:
    rows = []
    for user_id, username, email, role, emp_id in SEED_USERS:
        rows.append({
            "user_id":       user_id,
            "username":      username,
            "email":         email,
            "role":          role,
            "employee_id":   emp_id,
            "password_hash": _hash(DEMO_PASSWORD),
        })

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"  {len(rows)} demo users -> {OUTPUT_FILE}")
    print("  (plaintext password documented in DEMO_CREDENTIALS.md only)")


if __name__ == "__main__":
    main()
