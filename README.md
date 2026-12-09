# StockSync

**AI-powered, WhatsApp-first inventory, order approval, and business management platform for wholesalers.**

---

## Project Structure

```text
StockSync/
├── frontend/              # Next.js (App Router, TypeScript, Tailwind CSS, shadcn/ui, Recharts)
│   ├── app/               # Route pages (Overview, Inventory, Orders, Approvals, Retailers, etc.)
│   ├── components/        # Reusable UI primitives, layout shell, and charts
│   ├── hooks/             # Client hooks (e.g. backend health check)
│   ├── lib/               # API helpers, navigation config, className utility
│   └── types/             # Shared TypeScript interfaces
├── backend/
│   ├── app/
│   │   ├── api/v1/        # Versioned FastAPI routes (/api/v1/health)
│   │   ├── core/          # Pydantic settings & configuration
│   │   ├── database/      # SQLAlchemy 2.0 base, engine, session pooling
│   │   ├── models/        # Multi-tenant ORM models
│   │   ├── schemas/       # Pydantic response/request schemas
│   │   ├── repositories/  # Tenant-scoped data access (Milestone 2+)
│   │   ├── services/      # Business workflows & approval logic (Milestone 2+)
│   │   ├── integrations/  # Gemini, Meta WhatsApp, Supabase Auth (Milestone 2+)
│   │   └── workers/       # Async webhook/notification tasks (Milestone 3+)
│   ├── alembic/           # Database migrations
│   └── tests/             # Pytest suite
├── supabase/migrations/   # Row Level Security (RLS) SQL policies
├── docs/                  # Architecture & onboarding documentation
└── README.md
```

---

## Local Setup

### 1. Environment Variables
Copy the example environment templates (never commit real secrets):

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env.local
```

Update `DATABASE_URL` in `backend\.env` with your PostgreSQL or Supabase connection string.

### 2. Backend Setup (FastAPI + SQLAlchemy 2.0 + Alembic)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run database migrations (once `DATABASE_URL` points to a running PostgreSQL/Supabase instance):

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Start the FastAPI development server:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Health Check: `http://localhost:8000/api/v1/health`
- Interactive Swagger Docs: `http://localhost:8000/docs`

Run backend tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### 3. Frontend Setup (Next.js + Tailwind CSS)

```powershell
cd frontend
npm install
npm run dev
```

- Web Dashboard: `http://localhost:3000`
