# Row-Level Security Specification — Power BI

## The Core Rule

Every employee sees **only their own rows**. The identity comes from the bank's
existing Entra ID (Azure AD) SSO — no passwords are ever stored in Power BI.

## RLS Role Definition

### Role: `EmployeeView`

Apply this DAX filter to `dim_employee`:

```dax
[email] = USERPRINCIPALNAME()
```

`USERPRINCIPALNAME()` returns the signed-in user's UPN (e.g. `ana.garcia@bank.com`),
which matches the `email` column populated from Entra ID. Bi-directional
relationship filtering propagates this restriction automatically to both
`fact_compensation` and `fact_bonus_payments` through the dim_employee relationship.

> **Why this is the safest path:** The identity claim comes entirely from the
> bank's own IdP. Power BI Service trusts the Entra ID token; no password is
> ever stored or compared inside Power BI. The "we built our own password system
> for salaries" sentence is never spoken in any security review.

## Implementation Steps

### Step 1 — Define the role in Power BI Desktop
1. Open the `.pbix` in Power BI Desktop.
2. Go to **Modelling** → **Manage roles** → **Create**.
3. Name the role `EmployeeView`.
4. Select `dim_employee` → enter the DAX filter: `[email] = USERPRINCIPALNAME()`
5. Click **Save**.

### Step 2 — Test locally
1. **Modelling** → **View as** → select `EmployeeView`.
2. Enter a test email in the **Other user** field.
3. Verify that only that employee's data is visible across all visuals.

### Step 3 — Publish to Power BI Service
1. **File** → **Publish** → select the target workspace.
2. In the Service: open the **dataset** → **Security**.
3. Add the `EmployeeView` role.
4. Assign members: add each employee's UPN **or** an Entra ID security group
   containing all compensation-eligible employees.
5. Each employee receives a **shared link** to their own report — they will see
   only their rows because RLS filters on their UPN at query time.

### Step 4 — Validate in Service
Use **Test as role** in the dataset security page to verify each UPN resolves
correctly before sharing.

## Additional Roles (optional)

| Role | Filter | Use case |
|---|---|---|
| `HRView` | No filter (sees all) | HR admin reviewing all statements |
| `ManagerView` | `[manager_id] = LOOKUPVALUE(dim_employee[employee_id], dim_employee[email], USERPRINCIPALNAME())` | Manager sees direct reports only |

For `HRView`, add individual HR UPNs — do **not** use a broad group.

## Licensing Requirements

| Need | Minimum licence |
|---|---|
| Build & test locally | Power BI Desktop (free) |
| Publish with RLS enforcement | Power BI **Pro** (per user, ~€9/month) |
| Share to employees who only view (not edit) | Pro on both publisher and viewer |
| Large-scale deployment (>500 users) | Power BI **Premium Per User** or **Capacity** |

### Recommendation for a bank
Assign **Pro** to the HR team (publishers) and to the executives/employees
who need to view their statement. Premium is not needed for a compensation
statement use case unless the report audience exceeds ~500 people or you need
automatic refresh on a Premium capacity.

## What RLS Does NOT Protect

- Data in the Power BI **cache** if the dataset is exported to Excel — always
  disable export for sensitive datasets in the Service settings.
- The underlying SQLite/data source — access to `comp.db` is controlled
  separately at the server/file-system level.
- Row-level data in paginated reports (SSRS) — those require separate RLS config.
