# FinSight REST API

The API is versioned at `/api/v1`. Interactive Swagger UI and the generated OpenAPI schema are available at `/docs` and `/openapi.json`.

## Authentication, local access, and user scope

Health checks are public. Every financial route requires a valid server-side session. The API derives ownership from the session and never accepts a client-supplied `user_id` as authorization. Unauthenticated requests receive 401; missing or cross-user resource IDs receive 404. New registrations begin with an empty workspace. Existing synthetic records remain with their original legacy owners and are not reassigned.

The application is configured for local development. Bind services to `127.0.0.1` and do not expose the unauthenticated development setup publicly. CORS allows only configured origins and supports browser credentials. State-changing API calls require an allowed `Origin` and a matching `X-CSRF-Token`.

The browser session uses an opaque random token in an HTTP-only cookie; only its SHA-256 digest is stored in PostgreSQL. There is no JWT or refresh endpoint. The cookie uses `SameSite=Lax`; production uses `Secure` and the `__Host-finsight_session` name. The local development cookie is `finsight_session`. The current profile response supplies a CSRF token for the current session. Keep it in memory only; never put session credentials in localStorage.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Application process health |
| GET | `/api/v1/health/database` | PostgreSQL connectivity and server version |
| POST | `/api/v1/auth/register` | Register an account (202; generic response) |
| POST | `/api/v1/auth/login` | Authenticate and set a session cookie (200) |
| POST | `/api/v1/auth/logout` | Revoke the current session and clear its cookie (204) |
| GET | `/api/v1/auth/me` | Get current profile and session CSRF token |
| PATCH | `/api/v1/auth/me` | Update the current profile |
| POST | `/api/v1/auth/change-password` | Change password, revoke other sessions, and rotate this session |
| GET | `/api/v1/dashboard/summary` | Income, expenses, net savings, savings rate, monthly averages, transaction count, highest spending category |
| GET | `/api/v1/dashboard/trends` | Monthly income, expenses, net cash flow, and metric growth |
| GET | `/api/v1/dashboard/categories` | Category breakdown for `type=income` or `type=expense` |
| GET | `/api/v1/dashboard/cash-flow` | Monthly and cumulative net cash flow |
| GET | `/api/v1/dashboard/savings` | Total and monthly savings measures |
| GET | `/api/v1/transactions` | Filtered, sorted, paginated transaction history |
| GET | `/api/v1/transactions/{transaction_id}` | One transaction owned by the authenticated user |
| POST | `/api/v1/transactions` | Create a transaction for the authenticated user (201) |
| PATCH | `/api/v1/transactions/{transaction_id}` | Partially update an owned transaction |
| DELETE | `/api/v1/transactions/{transaction_id}` | Delete an owned transaction (204) |
| GET | `/api/v1/income/breakdown` | Completed income totals by category |
| GET | `/api/v1/expenses/breakdown` | Completed expense totals by category |
| GET | `/api/v1/budgets` | List persisted monthly budgets |
| GET | `/api/v1/budgets/{budget_id}` | Get one persisted budget owned by the authenticated user |
| POST | `/api/v1/budgets` | Create a monthly expense-category budget (201) |
| PATCH | `/api/v1/budgets/{budget_id}` | Partially update an owned budget |
| DELETE | `/api/v1/budgets/{budget_id}` | Delete an owned budget (204) |
| GET | `/api/v1/budgets/overview` | Persisted monthly budgets and actual utilization |
| GET | `/api/v1/reports/summary` | Timestamped financial report summary |

The original `GET /health` route remains available with its original `{"status":"ok"}` response.

## Account requests

Registration accepts `email`, a 12–128 character `password`, and optional `display_name` (up to 80 characters):

```json
{
  "email": "person@example.com",
  "password": "<12-128 character passphrase>",
  "display_name": "Personal account"
}
```

The endpoint returns HTTP 202 and the same generic response for new and existing addresses to reduce account enumeration. Email is normalized before storage and protected by a case-insensitive unique database index. Registration does not sign in automatically.

Login accepts `email` and `password`. A successful response contains the authenticated `user` and the session `csrf_token`; the opaque credential is set in `Set-Cookie` and is not included in JSON. Unknown accounts, legacy accounts without credentials, and incorrect passwords receive the same 401 error. Passwords are hashed with Argon2id and are never logged or returned.

Example successful login body (the cookie value is intentionally omitted):

```json
{
  "user": {
    "user_id": "user_example",
    "email": "person@example.com",
    "display_name": "Personal account",
    "created_at": "2026-01-01T00:00:00Z"
  },
  "csrf_token": "<session-bound token>"
}
```

`GET /api/v1/auth/me` returns the current account and its CSRF token so a page reload can restore in-memory CSRF state. `PATCH /api/v1/auth/me` accepts one or both of `email` and `display_name`; it returns the updated session response. `POST /api/v1/auth/change-password` accepts `current_password` and `new_password`; successful password changes revoke all existing sessions and issue a new cookie. Current passwords are verified before the change.

`POST /api/v1/auth/logout` requires `X-CSRF-Token` and an allowed `Origin`, revokes the current database session, and returns 204. All browser writes use `credentials: include`. Do not copy cookie values into logs, application state, or localStorage.

Password policy is 12–128 characters, allowing long passphrases. Login and registration attempts are rate-limited (five per normalized email and 30 per IP address per 15-minute window); identifiers are HMAC-derived with `AUTH_RATE_LIMIT_SECRET`. The secret is required for authentication and is mandatory with PostgreSQL credentials and explicit HTTPS CORS origins when `APP_ENVIRONMENT=production`. Never expose secret values.

Email verification and password recovery are not implemented because no email-delivery service is configured. No endpoint sends email or offers a reset token.

## Transaction writes

`POST /api/v1/transactions` accepts a JSON body such as:

```json
{
  "transaction_date": "2025-01-25",
  "transaction_type": "expense",
  "category": "Groceries",
  "subcategory": "Food",
  "description": "Weekly shop",
  "amount_cents": 4250,
  "payment_method": "Debit Card",
  "currency": "USD",
  "transaction_status": "completed"
}
```

`transaction_date`, `transaction_type`, `category`, and positive `amount_cents` are required. The server defaults omitted `subcategory`, `description`, `payment_method`, `currency`, and `transaction_status`. The API assigns the transaction ID and user scope; `user_id` and unknown fields are rejected. Amounts must fit the database integer range (1–2,147,483,647 cents), currency is a three-letter uppercase code, and the category must match the income/expense type. `PATCH` accepts one or more non-null editable fields and validates the resulting transaction. A successful create returns 201; a missing or out-of-scope ID returns 404; invalid input returns 422; a successful delete returns 204.

There is no transaction `notes` field in the current schema. Notes are not accepted or persisted.

## Budget writes

`POST /api/v1/budgets` accepts:

```json
{
  "category": "Groceries",
  "amount_cents": 80000,
  "period_start": "2025-01-01"
}
```

Only expense categories are supported. `amount_cents` is a non-negative integer no larger than 2,147,483,647, and `period_start` must be the first calendar day of the month. `PATCH` accepts one or more non-null fields and validates the final budget. The database enforces one budget per user/category/month; a duplicate returns 409. Missing or out-of-scope IDs return 404, invalid input returns 422, and deletes return 204.

The budget overview adds `remaining_cents`, `is_overspent`, and `utilization_percent` per persisted category. Remaining amounts may be negative. A zero budget has no finite utilization percentage. The overview includes no generated budgets. No savings-goal model or goal-contribution endpoint exists.

Write operations use database transactions in the existing service/repository layers. SQLAlchemy failures roll back the session; no endpoint accepts a client-provided user ID as authorization. Transaction output is serialized through React as text; the frontend does not inject API values as raw HTML. Structured logs omit request bodies, passwords, cookies, CSRF values, and raw authentication identifiers.

## Filtering and pagination

`GET /api/v1/transactions` supports:

- `start_date` and `end_date` as inclusive ISO dates, or `month` and `year` together (not both forms at once)
- `type` (`income` or `expense`) and `category`
- `min_amount_cents` and `max_amount_cents`
- `search` across transaction ID, category, subcategory, description, and payment method
- `sort_by` (`transaction_date`, `amount_cents`, `category`, `transaction_type`, `transaction_status`) and `sort_order` (`asc`, `desc`)
- `page` (minimum 1) and `page_size` (1–100)

Analytics routes accept inclusive `start_date` and `end_date`. Dashboard summary, trends, cash-flow, savings, category breakdowns, income/expense breakdowns, and report summary also accept optional `transaction_type` and `category` filters. `/api/v1/dashboard/categories` retains its `type` parameter to select which category breakdown is returned; `transaction_type` and `category` further filter the source records. These filters are server-side and remain scoped to the authenticated user.

The transaction history count includes matching rows of every status, whereas monetary analytics use completed transactions, matching the existing analytics engine. If a financial query spans multiple currencies, the API returns a validation error rather than combining unlike amounts. Empty analytics return zero totals and empty series; savings rate is `null` when income is zero. Amounts are integer cents; percentages are JSON decimal strings to avoid binary floating-point representation.

Budget overview accepts paired `month` and `year`; if omitted it uses the current month. The response includes only persisted budgets. It does not fabricate budget or savings-goal records.

## Response errors

Errors use a common structure with a stable code, safe message, request ID, and optional validation issues. Example:

```json
{
  "error": {
    "code": "validation_error",
    "message": "One or more request parameters are invalid.",
    "request_id": "d7311d20dc06482fa5160f55f293f126",
    "details": [
      {
        "field": "query.page_size",
        "message": "Input should be less than or equal to 100",
        "code": "less_than_equal"
      }
    ]
  }
}
```

Responses include `X-Request-ID`. Structured request logs include the request ID, HTTP method, response status, and `duration_ms`. They intentionally omit request bodies, query values, cookies, session/CSRF credentials, and database connection details.

## Example

```text
GET /api/v1/transactions?type=expense&category=Groceries&page=1&page_size=25
```

The response contains `items`, `page`, `page_size`, `total_items`, and `total_pages`. A zero-result page has an empty `items` array and `total_pages: 0`.
