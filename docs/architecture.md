# StockSync Architecture

StockSync is a multi-tenant modular monolith. This document records the current
architecture; local setup, API details, workflows, and deployment guidance live
in the [repository README](../README.md).

## Components

- **Frontend (`frontend/`)**: Next.js App Router, React, TypeScript, and
  Tailwind CSS. Supabase Auth manages browser sessions; frontend API clients
  call the FastAPI service with the user's access token.
- **Backend (`backend/app/`)**: FastAPI routes, Pydantic schemas, authentication
  dependencies, domain services, repositories, SQLAlchemy models, and external
  integrations.
- **Persistence**: PostgreSQL via SQLAlchemy, with Alembic migrations.
  Supabase Auth provides user identity; Supabase RLS provides additional
  database-level tenant isolation.
- **External services**: Groq for assistant/tool-call and message-extraction
  workflows; Meta WhatsApp Cloud API for inbound webhook messages.

The request path is:

```text
Next.js -> versioned FastAPI route -> verified membership
         -> domain service -> tenant-scoped repository -> PostgreSQL
```

## Multi-tenancy and security boundaries

Authenticated business APIs resolve the user's active membership from the
verified Supabase JWT and `business_users` record. Services receive the resulting
business context; clients must not select or override tenant identity by
submitting a `business_id`. Repository queries and RLS policies both constrain
business-owned data.

Authentication supports Supabase JWT signing configurations using HS256 or
ES256/JWKS. Database access remains in backend repositories; the frontend
receives only browser-safe Supabase configuration. Do not expose service-role
keys, database URLs, or provider secrets to browser code.

## Domain workflows and consistency

- Products, retailers, orders, line items, inventory movements, payments,
  deliveries, business settings, assistant conversations/actions, and WhatsApp
  processing are represented in backend models and services.
- Orders are priced using backend catalog data. Order line items preserve name,
  SKU, and unit-price snapshots.
- Approval rechecks stock in a transaction, updates order state, records
  inventory movements and approval audit details, and creates the related
  delivery. Pending/rejected orders do not deduct stock.
- Manual stock changes use the inventory service and movement ledger.
- Automatic order approval is configurable for a business and disabled by
  default; qualifying orders reuse the approval transaction and stock checks.
- WhatsApp webhook events are validated and deduplicated to avoid processing a
  provider message more than once.

## AI tool boundary

The assistant uses Groq for language-model responses. Model tool calls are
restricted to explicitly registered backend tools with validated arguments.
Tools use the authenticated user's business context rather than trusting tenant
IDs from model output. The model has no direct SQL or database credentials.

AI-prepared stock-in actions are persisted server-side, bound to the current
business and user, expire, and require a separate confirmation or cancellation
request. Confirmation executes through the inventory domain service, which
records the movement. A generated response alone does not perform a mutation.

## Schema and migrations

The SQLAlchemy models and Alembic revisions in `backend/` define application
schema and its evolution. SQL policies under `supabase/migrations/` define
additional RLS controls and are applied separately. Review both layers when
adding business-owned data: include tenant ownership, repository scoping,
constraints/indexes as appropriate, and a policy consistent with access rules.

Principal domain areas include:

- Businesses, business users, roles, and operational settings.
- Products, inventory movement history, and stock thresholds.
- Retailers, orders, order items, approval history, and deliveries.
- Payments and analytics queries.
- Assistant conversations and expiring pending actions.
- WhatsApp provider/business configuration and message idempotency.

## Extension principles

When adding a workflow:

1. Keep input validation in schemas and API boundaries.
2. Put business rules and multi-row transactions in domain services.
3. Keep database access in repositories and consistently scope by business.
4. Preserve audit/movement history for state changes.
5. Treat external content and model output as untrusted.
6. Require explicit confirmation for consequential AI-proposed mutations.
7. Cover behavior with focused backend/frontend tests and update the
   [repository README](../README.md) when user-facing setup or workflows change.
