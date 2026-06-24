# Demo Credentials

All 10 demo accounts share a single password:

```
Password: CompSuite2025!
```

## Accounts by Role

| Username | Role | Employee | Notes |
|---|---|---|---|
| `admin` | admin | EMP0001 | Full access — all employees |
| `henry.admin` | admin | EMP0010 | Full access |
| `hr.manager` | hr | EMP0002 | HR view — all comp data |
| `frank.hr` | hr | EMP0008 | HR view |
| `alice.manager` | manager | EMP0003 | Sees own data + direct reports (profile only) |
| `dave.manager` | manager | EMP0006 | Sees own data + direct reports |
| `bob.employee` | employee | EMP0004 | Own data only |
| `carol.employee` | employee | EMP0005 | Own data only |
| `eve.employee` | employee | EMP0007 | Own data only |
| `grace.employee` | employee | EMP0009 | Own data only |

## Role Permissions

| Role | Own comp data | Other employees' comp | Employee list |
|---|---|---|---|
| `employee` | Yes | No | No |
| `manager` | Yes | No (profile name only for reports) | Direct reports only |
| `hr` | Yes | Yes (all) | Yes |
| `admin` | Yes | Yes (all) | Yes |

## Auth Implementation

Passwords are bcrypt-hashed (12 rounds) and stored in `core/auth/fake_users.csv`.
The hash file contains **no plaintext passwords**. Only this file documents the cleartext.

Auth is handled by `core/auth/verify.py`:
```python
from core.auth.verify import verify_password

user = verify_password("admin", "CompSuite2025!")
# Returns AuthUser(user_id, username, email, role, employee_id) or None
```

## Testing Each Role

```bash
python core/auth/verify.py
# Expected: Login OK: admin (admin) -> employee EMP0001
```

## Security Note

This demo password is intentionally documented here for testing purposes.
In a real deployment, passwords would be set individually via a secure provisioning
flow and no shared cleartext would exist anywhere in the repository.
