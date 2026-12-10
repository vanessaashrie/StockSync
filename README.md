# StockSync

StockSync is a multi-tenant wholesale operations platform for inventory, retailer
accounts, orders, approvals, payments, deliveries, analytics, and WhatsApp-based
order intake. Its AI assistant answers business questions from tenant-scoped
backend tools and can prepare (but not directly execute) supported inventory
updates for explicit confirmation.

> **Credentials:** Never commit real passwords, API keys, JWT signing secrets, or
> database connection strings. This repository does not include a demo-account
> seeder or a provisioned shared demo account. The following values are
> synthetic documentation examples only; they cannot sign in to any environment:
>
> - Email: `shrievanessa@gmail.com`
> - Password: `12345678`
>
> Do not reuse these example values for a real account. Create a local account
> through signup or request provisioned demo access through an authorized secure
> channel.

## Table of contents

- [Status and capabilities](#status-and-capabilities)
- [Product screenshots](#product-screenshots)
- [Architecture](#architecture)
- [Repository layout](#repository-layout)
- [Requirements](#requirements)
- [Local setup](#local-setup)
- [Configuration reference](#configuration-reference)
- [Database migrations and RLS](#database-migrations-and-rls)
- [Run the application](#run-the-application)
- [Authentication and onboarding](#authentication-and-onboarding)
- [Business workflows](#business-workflows)
- [API overview](#api-overview)
- [Tests and quality checks](#tests-and-quality-checks)
- [Deployment guidance](#deployment-guidance)
- [Troubleshooting](#troubleshooting)
- [Future scope](#future-scope)

## Status and capabilities

The repository currently implements:

- Supabase Auth login, signup, JWT verification, and business-owner onboarding.
- Tenant-scoped product catalog, stock adjustments, and inventory movement history.
- Retailer records, order lifecycle, order approval/rejection, and audit history.
- Business-configurable automatic order approval, disabled by default.
- Payments, retailer balances/dues, delivery scheduling, and delivery status changes.
- Business analytics for sales, products, retailers, payments, and deliveries.
- A live operations overview for pending approvals, low-stock SKUs, today's
  scheduled deliveries, active SKUs, recent orders, and the last seven days of
  confirmed-order volume.
- A persistent AI Business Assistant using Groq and allowlisted backend tools.
- AI chat Markdown rendering and server-side pending stock-in actions with
  authenticated confirm/cancel operations.
- Meta WhatsApp webhook verification, inbound text parsing, retailer/product
  matching, order-draft creation, and a development-only simulation endpoint.
- Alembic schema migrations and Supabase SQL RLS policies.

Some screens outside the overview may still contain prototype content. Check
the relevant page and API module when relying on a specific metric or workflow.
The top-bar health indicator confirms API/database connectivity; it does not
replace the authenticated data requests used by each page. The overview's
Refresh button rechecks health and reloads its live data.
There is **no demo data seeding script** in this repository at this time.

## Product screenshots

These screenshots illustrate the StockSync dashboard and workflows. Displayed
orders, businesses, and analytics values are sample application data; they are
not a promise of live data or production availability.

### Operations overview

The overview brings together operational status, approval queue, stock alerts,
and shortcuts to common tasks.

![StockSync operations overview dashboard](docs/screenshots/overview-dashboard.jpeg)

### AI Business Assistant

The assistant provides conversation sessions and suggested business questions
grounded in the authenticated business's data.

![StockSync AI Business Assistant with conversation sessions](docs/screenshots/ai-assistant-sessions.jpeg)

The assistant is scoped to StockSync operations and refuses unrelated requests.
Business data is accessed through bounded tools rather than arbitrary database
queries.

![StockSync AI assistant explaining its business-only scope](docs/screenshots/ai-assistant-guardrails.jpeg)

### Analytics

Analytics presents sales, confirmed orders, average order value, collections,
outstanding dues, and revenue/order trends over a selected time range.

![StockSync analytics dashboard showing sales and order trends](docs/screenshots/analytics-dashboard.jpeg)

### Business settings

Business settings include automatic order approval controls. The shown amount
is illustrative; approval behavior depends on the configured business setting
and backend eligibility checks.

![StockSync business settings with automatic order approval configuration](docs/screenshots/business-settings.jpeg)

## Architecture

StockSync is a modular monolith:

| Layer | Technology | Responsibility |
| --- | --- | --- |
| Frontend | Next.js App Router, React, TypeScript, Tailwind CSS | Authenticated dashboard and user interaction |
| API | FastAPI, Pydantic | Request validation, authentication dependencies, HTTP responses |
| Domain | Python services and repositories | Business rules, tenant scoping, transactional workflows |
| Persistence | SQLAlchemy 2, PostgreSQL, Alembic | ORM, database access, schema evolution |
| Identity | Supabase Auth | User identities and access tokens |
| AI | Groq Chat Completions | Structured assistant responses and bounded function/tool calls |
| Messaging | Meta WhatsApp Cloud API | Webhook verification and inbound text messages |

Typical backend call path:

```text
Next.js page -> frontend/lib/*-api.ts -> FastAPI route
             -> verified membership dependency -> domain service
             -> tenant-scoped repository -> PostgreSQL
```

### Tenant boundary

Every authenticated API request resolves the Supabase JWT to an active
`business_users` membership. Backend services obtain `business_id` from that
membership; clients must not choose the tenant by submitting a business ID.
Business-owned rows carry a `business_id`, and Supabase RLS provides additional
database-level isolation for supported tables. Keep tenant filters in both new
repository queries and any new database policies.

### Order and stock integrity

- Orders are priced using catalog data on the backend.
- Pending orders do not deduct stock.
- Approval locks the order and products, rechecks available stock, then records
  the order transition, stock movements, approval audit and delivery within the
  existing approval transaction.
- Inventory changes are recorded in the inventory movement ledger.
- Order line items store product name, SKU and unit-price snapshots.
- WhatsApp message IDs are unique per business to support idempotent processing.

### AI safety boundary

The language model does not receive database credentials or arbitrary database
access. It can only request explicitly registered tools with validated
arguments; those tools use the authenticated actor and tenant-scoped services.
An AI-prepared stock-in action is held server-side, bound to its user/business
and product, expires after a short period, and requires a separate authenticated
confirmation. Do not treat generated text as proof that an action succeeded.

## Repository layout

```text
.
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Versioned FastAPI route modules
│   │   ├── core/            # Settings, security, validators, exceptions
│   │   ├── database/        # SQLAlchemy base, engine, session dependency
│   │   ├── integrations/    # Groq assistant/extractor clients
│   │   ├── models/          # SQLAlchemy models
│   │   ├── repositories/    # Tenant-scoped query layer
│   │   ├── schemas/         # Pydantic request/response types
│   │   ├── services/        # Domain rules and transactions
│   │   └── workers/         # Background-work extension point
│   ├── alembic/versions/    # PostgreSQL schema migrations
│   ├── tests/               # Pytest API/service integration tests
│   ├── .env.example         # Safe backend configuration template
│   └── requirements.txt
├── frontend/
│   ├── app/                 # App Router pages
│   ├── components/          # Layout, domain UI, and shared primitives
│   ├── hooks/               # Client hooks
│   ├── lib/                 # Auth, API clients, and shared helpers
│   ├── types/               # Frontend API/domain types
│   └── package.json
├── supabase/migrations/     # SQL policies for PostgreSQL RLS
└── docs/architecture.md     # Architecture and security notes
```

## Requirements

- Windows PowerShell examples below assume the repository is at
  `G:\clutch\StockSync`; adjust the path if yours differs.
- Python 3.10 or later (Python 3.12 is used in the test environment).
- Node.js supported by the installed Next.js release and npm.
- PostgreSQL, or a Supabase project with PostgreSQL enabled.
- A Supabase project for authentication.
- A Groq API key for AI assistant and WhatsApp AI extraction features.
- A Meta WhatsApp Cloud API app and webhook configuration for live WhatsApp
  intake (optional for local development).

## Local setup

### 1. Configure the backend

From the repository root in PowerShell:

```powershell
Copy-Item backend\.env.example backend\.env
notepad backend\.env
```

Set the database URL, Supabase settings, and Groq key as appropriate. See
[Configuration reference](#configuration-reference). Do not paste credentials
into source files, commits, chat, logs, or issue reports.

### 2. Configure the frontend

There is currently no committed frontend environment template. Create
`frontend\.env.local` locally:

```powershell
notepad frontend\.env.local
```

Add these values using the URL and publishable/anon key from your Supabase
project:

```dotenv
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://your-project-ref.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-publishable-or-anon-key
```

The Supabase anon/publishable key is intended for browser use and must be
protected by correct Supabase policies. Never put a Supabase service-role key in
the frontend.

Both `backend\.env` and `frontend\.env.local` are ignored by Git. Keep them
private and do not force-add them.

### 3. Install backend dependencies

```powershell
Set-Location G:\clutch\StockSync\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Install frontend dependencies

In a second terminal:

```powershell
Set-Location G:\clutch\StockSync\frontend
npm install
```

## Configuration reference

### Backend (`backend\.env`)

| Variable | Required | Purpose |
| --- | --- | --- |
| `APP_NAME` | No | API display name |
| `APP_ENV` | No | Environment label; set to `production` in production |
| `DEBUG` | No | FastAPI debug setting; keep false in production |
| `API_V1_PREFIX` | No | API prefix, defaults to `/api/v1` |
| `DATABASE_URL` | Yes | PostgreSQL/Supabase connection URL |
| `DB_POOL_SIZE` | No | SQLAlchemy connection pool size |
| `DB_MAX_OVERFLOW` | No | Additional overflow connections |
| `DB_POOL_PRE_PING` | No | Test connections before checkout |
| `CORS_ORIGINS` | Yes for deployed frontend | Comma-separated allowed browser origins |
| `SUPABASE_URL` | Yes | Supabase project URL; also used for ES256 JWKS verification |
| `SUPABASE_ANON_KEY` | Usually | Supabase project public key/configuration |
| `SUPABASE_JWT_SECRET` | For HS256 tokens | Set only when the project uses HS256 signing |
| `GROQ_API_KEY` | For AI features | Groq API credential |
| `GROQ_MODEL` | No | Model ID; default is `openai/gpt-oss-120b` |
| `GROQ_TIMEOUT_SECONDS` | No | Upstream timeout, bounded by settings validation |
| `ASSISTANT_MAX_TOOL_CALLS` | No | Maximum tool calls in a chat request |
| `ASSISTANT_MAX_HISTORY_MESSAGES` | No | Maximum prior messages sent to Groq |
| `WHATSAPP_VERIFY_TOKEN` | For Meta webhook setup | Secret used for webhook verification handshake |
| `WHATSAPP_APP_SECRET` | For live webhook | Meta app secret used to validate webhook signatures |

`GROQ_MODEL` in `backend\.env` overrides the code default. Keep it set to a
currently supported Groq model with tool-use support. Model availability and
account access can change; consult the
[Groq supported models](https://console.groq.com/docs/models) and
[deprecations](https://console.groq.com/docs/deprecations) pages.

JWT verification supports HS256 and ES256. ES256 verification fetches the
project's public signing keys from its Supabase JWKS endpoint; HS256 requires
`SUPABASE_JWT_SECRET`. Use the algorithm matching the Supabase project's Auth
JWT configuration.

### Frontend (`frontend\.env.local`)

| Variable | Required | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | No | Backend origin; defaults to `http://localhost:8000` |
| `NEXT_PUBLIC_SUPABASE_URL` | Yes for authentication | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Yes for authentication | Browser-safe Supabase anon/publishable key |

`NEXT_PUBLIC_` values are included in browser bundles. Never place secrets in
these variables.

## Database migrations and RLS

### Apply Alembic migrations

After configuring a reachable PostgreSQL database:

```powershell
Set-Location G:\clutch\StockSync\backend
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic upgrade head
```

To inspect available revisions:

```powershell
.\.venv\Scripts\python.exe -m alembic history
.\.venv\Scripts\python.exe -m alembic heads
```

Do not delete or reset existing database records to resolve migration errors.
Investigate the actual schema and Alembic revision state before taking
corrective action.

### Apply Supabase RLS policies

The SQL scripts in `supabase/migrations/` are a separate layer from Alembic.
Apply them in filename order after their referenced tables exist, using the
Supabase SQL editor or the project's approved database migration workflow.
Review each script before applying it to a non-development project. RLS is
defense in depth; the FastAPI membership and tenant checks remain required.

## Run the application

Start the backend from `backend\`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Start the frontend from `frontend\` in another terminal:

```powershell
npm run dev
```

Open:

- Dashboard: <http://localhost:3000>
- API health: <http://localhost:8000/api/v1/health>
- Swagger UI: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>

For production, do not use `--reload`; run the API behind a production ASGI
server and HTTPS reverse proxy or managed platform.

## Authentication and onboarding

1. Configure Supabase project URL and browser-safe key in
   `frontend\.env.local`, and configure JWT verification settings in
   `backend\.env`.
2. Start both applications and open `/signup`.
3. Create a Supabase Auth user with a business name and password. Signup
   requires at least eight characters.
4. If Supabase requires email confirmation, confirm the account, then sign in.
   The signed-in user completes business onboarding and becomes the business
   owner.
5. Use `/login` on subsequent visits.

There is no repository-provided built-in account or demo-data reset command.
Demo accounts, where available, must be created and managed outside the source
tree. Do not add a real or reusable password to this README or to Git.

## Business workflows

### Inventory

Create and manage catalog SKUs in Inventory. Product details include SKU, name,
category, unit, prices, on-hand quantity and minimum stock level. Stock changes
go through the adjustment service and create an audit movement; editing product
metadata does not directly set stock. The ledger records initial stock,
stock-in, stock-out, order deductions, and adjustments.

### Orders and approvals

Dashboard orders and WhatsApp order drafts use backend catalog prices and enter
the approval workflow. Manual approval rechecks stock transactionally, records
movement/audit rows, and creates a delivery snapshot. Rejected orders do not
deduct inventory.

Automatic approval can be enabled in Settings by a business owner or manager.
It is disabled by default and uses a positive decimal monetary limit. Eligible
orders at or below the limit use the existing approval transaction; orders over
the limit remain pending for manual review. If the stock recheck fails, the
service does not complete approval or deduct stock.

### Payments and deliveries

Payments can be recorded against a retailer and optionally allocated to an
order. Retailer dues and analytic totals are calculated from business records.
Confirmed orders create a delivery record. Delivery status transitions are
constrained to valid states and recorded with status timestamps/history.

### AI Business Assistant

The assistant stores conversations per authenticated business user. It can use
allowlisted tools for inventory summaries/low-stock products, sales, top-selling
products, outstanding dues, pending orders, payments, and delivery reporting.
Assistant Markdown is sanitized before rendering.

Supported AI inventory updates currently include **stock-in only**:

1. Ask for a stock-in using a product name/SKU and quantity.
2. The assistant resolves the request against the active catalog in the
   authenticated business and returns a preview.
3. Confirm or cancel using the action card in chat. Pending actions expire
   after ten minutes and are scoped to the current user/business.
4. A confirmed stock-in uses the regular inventory service and movement ledger.

No stock mutation occurs merely because the model produced a tool call. Direct
AI stock-out/adjustment and arbitrary write actions are not supported.

### WhatsApp intake

Meta webhook verification is handled at `/api/v1/whatsapp/webhook`. Inbound text
events require a valid Meta signature, are mapped to a business using its
configured WhatsApp Phone Number ID, and are matched to an active retailer and
catalog products. AI extraction produces a draft that follows the configured
approval workflow. Duplicate webhook message IDs are handled idempotently.

`POST /api/v1/whatsapp/simulate` is intended for development and is disabled
when `APP_ENV=production`. Configure Meta credentials and webhook URLs through
the approved secure provider/configuration workflow; never commit them.

## API overview

All routes below are under `/api/v1`. Except health, authentication onboarding,
and Meta's webhook verification/receive routes, business APIs require a
Supabase Bearer access token. Exact request/response models and query parameters
are available in Swagger at `/docs`.

| Area | Routes |
| --- | --- |
| Health | `GET /health` |
| Auth | `GET /auth/me`, `POST /auth/onboarding` |
| Inventory | `GET/POST /inventory/products`, `GET/PATCH/DELETE /inventory/products/{id}`, `POST /inventory/products/{id}/adjust-stock`, `GET /inventory/products/{id}/movements` |
| Retailers | `GET/POST /retailers`, `GET/PATCH/DELETE /retailers/{id}` |
| Orders | `GET/POST /orders`, `GET/PATCH /orders/{id}`, `POST /orders/{id}/cancel` |
| Approvals | `GET /approvals/orders`, `GET /approvals/orders/{id}`, `POST /approvals/orders/{id}/approve`, `POST /approvals/orders/{id}/reject` |
| Payments | `GET/POST /payments` |
| Deliveries | `GET /deliveries`, `GET /deliveries/{id}`, `PATCH /deliveries/{id}/status` |
| Analytics | `GET /analytics/overview`, `/sales`, `/products`, `/retailers`, `/payments`, `/deliveries` |
| Assistant | `POST /assistant/chat`, `GET /assistant/conversations`, `GET/DELETE /assistant/conversations/{id}`, `POST /assistant/pending-actions/{id}/confirm`, `POST /assistant/pending-actions/{id}/cancel` |
| Settings | `GET/PUT /settings/auto-approval` |
| WhatsApp | `GET/POST /whatsapp/webhook`, `POST /whatsapp/simulate` (non-production only) |

## Tests and quality checks

### Backend

Run all backend tests from `backend\`:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Run selected tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_inventory.py tests\test_orders.py -q
.\.venv\Scripts\python.exe -m pytest tests\test_assistant.py tests\test_approvals.py -q
```

Compile-check backend Python:

```powershell
.\.venv\Scripts\python.exe -m compileall -q app tests
```

Most backend tests use isolated SQLite test databases; production migrations and
RLS behavior still need validation against a non-production PostgreSQL/Supabase
environment.

### Frontend

Run from `frontend\`:

```powershell
npm test
npm run lint
npm run build
```

`npm test` currently runs the assistant Markdown renderer tests.

## Deployment guidance

The intended deployment split is a Next.js frontend and FastAPI backend with
Supabase PostgreSQL/Auth. Before production:

1. Provision the database and review/apply all Alembic revisions.
2. Apply and verify RLS policies in the target Supabase project.
3. Configure Supabase Auth redirect URLs and allowed origins for the production
   frontend.
4. Set server-side backend variables in the hosting platform's secret manager.
   Set only browser-safe Supabase values and the API URL in the frontend build
   environment.
5. Set exact production CORS origins, disable debug mode, and set
   `APP_ENV=production`.
6. Configure HTTPS, health checks, database pooling, logs, backups and alerting.
7. Configure Groq and Meta webhook credentials securely if those features are
   enabled. Test supported model/tool behavior and webhook signature validation
   before accepting real traffic.
8. Run backend tests, frontend lint/build, and smoke tests against a staging
   deployment before promoting.

Do not use production credentials or real customer data in local tests. Do not
run destructive schema/data operations against production.

## Troubleshooting

### Frontend says Supabase is not configured

Verify `frontend\.env.local` has `NEXT_PUBLIC_SUPABASE_URL` and
`NEXT_PUBLIC_SUPABASE_ANON_KEY`, then restart `npm run dev`. These names are
inlined at frontend build time.

### API health reports the database unavailable

Check `DATABASE_URL`, network access, TLS/pooler requirements, database
availability, and whether Alembic migrations have been applied. Do not print a
full connection URL into logs or issue reports.

### Authenticated requests return 401/403

Confirm the browser has a valid Supabase session and the API is receiving its
Bearer token. Ensure `SUPABASE_URL` is correct for ES256/JWKS tokens or the
HS256 JWT secret is correct if that signing algorithm is in use. A verified
user without an active `business_users` membership is forbidden until onboarded.

### AI Assistant reports a Groq upstream error

Check that `GROQ_API_KEY` is valid for the account and `GROQ_MODEL` is currently
available to that account and supports tool use. An explicit `GROQ_MODEL` in
`backend\.env` overrides the application default. Review backend logs for the
sanitized Groq status/request ID; never log the API key, authorization header,
full request payload, or conversation contents.

### WhatsApp webhook is rejected

Check the configured verify token during Meta setup, the app secret used for
signature validation, webhook URL reachability, and the business's WhatsApp
Phone Number ID mapping. Do not disable signature validation to troubleshoot.

## Future scope

The following are planned possibilities, not claims about existing features:

- CSV/Excel product and retailer import with mapping, preview, validation,
  duplicate detection and transactional commit.
- Business profile and operational settings beyond automatic approval, including
  delivery capacity and WhatsApp integration management UI.
- Team invitations, role administration, and additional permission boundaries.
- Outbound WhatsApp order acknowledgments, clarification messages, delivery
  updates and callback processing.
- Background workers and durable retry/queue processing for external
  integrations and notifications.
- More assistant-supported, explicitly confirmed inventory actions, beginning
  with carefully validated stock adjustments.
- Expanded browser/end-to-end tests, staging checks, concurrency tests and
  operational observability.
- Admin-managed sample/demo data provisioning that does not rely on shared
  credentials or destructive reseeding.

Future work must preserve tenant isolation, transactionality, audit history,
human confirmation for consequential AI actions, and the rule that secrets
never belong in tracked files.
