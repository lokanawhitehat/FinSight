# Functional Requirements

## Financial workspace

The analytics engine calculates total income and expenses, net cash flow, savings rate, monthly summaries, category breakdowns, daily spending averages, month-over-month growth, top categories, budget utilization, and spending trends.

The synthetic CSV contains transaction ID, user ID, transaction date/type, category/subcategory, description, amount in integer cents, payment method, currency, and transaction status. Income categories are Salary, Freelance Income, Investments, Rental Income, and Other Income. Expense categories are Housing, Groceries, Transportation, Utilities, Healthcare, Education, Entertainment, Shopping, Dining, Insurance, and Travel. Cleaning fills missing optional description fields, drops invalid rows with warnings, and removes duplicate transaction IDs. Income and expense totals include completed transactions only. Each analytics input must use one currency because conversion is not implemented. Monthly summaries include zero-activity months between the first and last transaction; average daily spending uses the inclusive date range of completed transactions. A zero-income savings rate, zero-prior-period growth rate, or zero-budget utilization is reported as `None` rather than dividing by zero.

The application persists transactions and budgets in PostgreSQL. All financial APIs and write operations are scoped to the authenticated user. Transaction amounts are positive integer cents; budgets use non-negative integer cents and a first-of-month period. Category/type combinations are validated, clients cannot supply the authorized user, and the database prevents duplicate budgets for a user/category/month. Successful writes update PostgreSQL and therefore subsequent dashboard/report analytics; frontend query caches refresh only after the backend confirms a mutation. Deletes require user confirmation in the UI.

Budget utilization, remaining balance, and overspending use persisted budgets and completed expenses for the selected calendar month. No budget or savings goal is fabricated. The database has no transaction-notes field or savings-goal model, so notes and goal CRUD are not supported. Net savings remain an analytics calculation and are not represented as savings-goal contributions.

## Accounts and access control

- Users can register with a unique normalized email address, an optional display name, and a 12–128 character password.
- Users can sign in and out, view/update their own profile, and change their password.
- Passwords are stored as Argon2id hashes, never plaintext. Authentication failures are generic; registration does not reveal whether an email already exists.
- Browser sessions use opaque server-side tokens in HTTP-only cookies, have a fixed expiry, and can be revoked. Password change revokes prior sessions and issues a new current session.
- Unsafe requests require an allowed origin and session-bound CSRF token. Login and registration attempts are rate-limited without storing raw email/IP identifiers.
- Every financial query and mutation uses the authenticated session's user ID. Cross-user record IDs are not disclosed. New accounts start with empty workspaces.
- Existing synthetic data is preserved under its original legacy owners and is not reassigned to new accounts. No demo credentials are provided.
- The frontend protects navigation and clears cached financial data on logout/session expiry; the backend remains the authorization boundary.
- Services run on loopback in local development and must not be exposed publicly. Production settings require a rate-limit secret, database password, and explicit HTTPS CORS origins.

Email verification and password recovery require a configured email provider and remain future work. There is no savings-goal persistence or goal-contribution workflow.
