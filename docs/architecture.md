# StockSync Architecture (Milestone 1)

## 1. Architectural Style
StockSync is built as a **modular monolith** with clear separation between:
- **Frontend (`frontend/`)**: Next.js (App Router, TypeScript, Tailwind CSS, shadcn/ui, Lucide, Recharts) deployed on Vercel.
- **Backend (`backend/app/`)**: Python FastAPI modular monolith using Pydantic v2, SQLAlchemy 2.0, and Alembic deployed on Render.
- **Database & Auth**: Supabase PostgreSQL + Supabase Auth, with Supabase Row Level Security (RLS) acting as defense in depth.

## 2. Multi-Tenancy & Security Boundaries
- Every business-owned table (`business_users`, `products`, `retailers`, `orders`, `order_items`) stores a non-null, indexed `business_id` foreign key to `businesses.id`.
- **Never trust frontend `business_id` values.** Starting in Milestone 2, backend endpoints will extract the authenticated user ID from the Supabase JWT and resolve active `business_id` membership from `business_users`.
- `supabase/migrations/20261209000001_rls_foundation.sql` provides database-level RLS policies as a second safety net.

## 3. Core Business Rules
### Human-in-the-Loop Order Approval
1. Retailer sends an order (e.g. via WhatsApp).
2. Gemini extracts structured product/quantity intent (validated by Pydantic).
3. Backend matches actual catalog SKUs, validates prices/stock, and computes totals server-side.
4. Order is created in `pending_approval` status—**AI never approves orders or deducts stock**.
5. Wholesaler reviews, edits, approves, or rejects the order from the dashboard.
6. On approval, the backend re-validates stock and daily delivery capacity inside a single database transaction and deducts stock atomically.

### Inventory Reliability
- Database `CHECK` constraints forbid negative `stock_quantity`, negative `unit_price`, and non-positive `order_items.quantity`.
- `order_items` persists `product_name_snapshot`, `sku_snapshot`, and `unit_price` so later catalog changes do not alter past orders.
- `orders` enforces a unique `(business_id, source_message_id)` constraint to support webhook idempotency.

### AI Prompt-Injection Protection
- External messages, spreadsheets, and retrieved business records are treated as untrusted data.
- AI capabilities are restricted to explicitly typed Pydantic tools; arbitrary SQL execution is never exposed.
- All state transitions and tenant checks live in deterministic backend services.

## 4. Initial Schema & Later-Milestone Tables
### Milestone 1 Tables (Implemented)
- `businesses`: Wholesaler tenant configuration (`currency`, `daily_delivery_capacity`, WhatsApp Phone Number ID).
- `business_users`: Maps Supabase `auth_user_id` to a business and role (`owner`, `manager`, `staff`).
- `products`: SKU catalog, unit pricing (`NUMERIC(12,2)`), stock quantity, and reorder threshold.
- `retailers`: Customer directory, WhatsApp IDs, credit limit, and outstanding balance.
- `orders`: Order header, lifecycle status, source (`whatsapp`/`dashboard`/`ai_assistant`), backend totals, and approval audit metadata.
- `order_items`: Line items with historical price/SKU snapshots.

### Planned Tables (Later Milestones)
- `inventory_movements` (Milestone 2/3): Immutable stock ledger (`restock`, `order_deduction`, `manual_adjustment`, `return`) referencing `order_id` to prevent duplicate deductions.
- `payments` (Milestone 4): Payment receipts (`upi`, `cash`, `bank_transfer`) linked to retailers and orders.
- `whatsapp_messages` / `webhook_events` (Milestone 3): Raw inbound/outbound message log and idempotency tracking.
- `deliveries` (Milestone 3): Delivery scheduling slots and dispatch status.
- `import_jobs` (Milestone 2/3): CSV/Excel column mapping, validation preview, and duplicate-detection audit logs for wholesaler onboarding.

## 5. Flexible Data Onboarding Roadmap
Wholesalers using spreadsheets will be able to upload CSV or Excel files, map columns to StockSync `products` and `retailers` fields, inspect validation errors (missing required columns, negative prices/stock, duplicate SKUs or phone numbers) in a preview table, and commit clean rows transactionally.
