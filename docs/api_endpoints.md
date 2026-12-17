# API endpoints

Access: admin, officer, customer (own data only), login (any logged-in user), public. `staff_id` always comes from the token. Every error uses `{ "error": "...", "code": "...", "field": "..." }`.

## 1. Required CRUD (19 endpoints)

| Entity | Endpoint | Access | Success | Owner |
|---|---|---|---|---|
| customer | `POST /customers` | public | 201 | Nadin |
| customer | `GET /customers?page=&limit=&q=` | admin, officer | 200 | Nadin |
| customer | `GET /customers/{id}` | admin, officer, customer | 200 | Nadin |
| customer | `PUT /customers/{id}` (full_name, phone, address) | admin, customer | 200 | Nadin |
| customer | `DELETE /customers/{id}` | admin | 200 or 409 | Nadin |
| drop_point | `POST /drop-points`, `GET /drop-points`, `GET /drop-points/{id}`, `PUT /drop-points/{id}`, `DELETE /drop-points/{id}` | read: login, write: admin | 201 / 200 | Febby |
| waste_type | `POST /waste-types`, `GET /waste-types`, `GET /waste-types/{id}`, `PUT /waste-types/{id}`, `DELETE /waste-types/{id}` | read: login, write: admin | 201 / 200 | Nina |
| deposit_logs (MongoDB) | `POST /deposits/{id}/log` | officer, admin | 201 | Denis |
| deposit_logs (MongoDB) | `GET /deposits/{id}/log` | officer, admin | 200 | Denis |
| deposit_logs (MongoDB) | `PUT /deposits/{id}/log` | officer, admin | 200 | Denis |
| deposit_logs (MongoDB) | `DELETE /deposits/{id}/log` | admin | 200 | Denis |

## 2. Extra CRUD

| Entity | Endpoint | Access | Owner |
|---|---|---|---|
| waste_category | POST / GET / GET {id} / PUT / DELETE `/waste-categories` | read: login, write: admin | Febby |
| staff | POST / GET / GET {id} / PUT / DELETE `/staff` | admin | Nadin |

## 3. Transactions and accounts (create and read only)

| Endpoint | Access | Success | Owner |
|---|---|---|---|
| `POST /auth/login` | public | 200 | Nadin |
| `GET /customers/{id}/balance`, `GET /customers/{id}/ledger` | admin, customer | 200 | Nadin |
| `POST /prices` (sp_set_price) | admin | 201 | Nina |
| `GET /prices/current`, `GET /prices/history/{type_id}` | login | 200 | Nina |
| `POST /deposits`, `GET /deposits?customer_id=`, `GET /deposits/{id}` | officer (POST), officer and admin (GET) | 201 / 200 | Nina |
| `POST /withdrawals` (sp_withdraw), `GET /withdrawals?customer_id=` | officer (POST), officer and admin (GET) | 201 / 200 | Nina |

`PUT` or `DELETE` on deposits, withdrawals or the ledger returns 405. This is by design: corrections are made with a new transaction.

## 4. Insight (read-only, not CRUD)

| Endpoint | Access | Source | Owner |
|---|---|---|---|
| `GET /reports/monthly-waste?from=&to=` (dates optional, YYYY-MM-DD) | admin | Query 1 | Denis |
| `GET /reports/price-review?as_of=` (optional, YYYY-MM-DD) | admin | Query 5 | Denis |
| `GET /audit/balance-mismatch` | admin | Query 6 | Denis |
| `GET /reports/top-customers`, `GET /reports/drop-points` | admin | Query 3, 4 | Denis |

`as_of` sets the end of the 30-day comparison window. Without it the window ends at the latest deposit.

## 5. MongoDB log document

```json
{ "deposit_id": 1, "contamination_level": "high", "officer_notes": "Needs to be sorted again", "photos": ["photo_1_1.jpg"], "created_at": "2026-12-03T14:50:10" }
```

`contamination_level` is `low`, `medium` or `high`. `officer_notes` has at most 500 characters. `photos` has at most 10 file names of at most 100 characters.
