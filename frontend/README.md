# StockSync frontend

The StockSync frontend is a Next.js App Router application built with React,
TypeScript, Tailwind CSS, Supabase Auth, and domain-specific API clients.

For complete project setup, environment variables, authentication, API
integration, testing, deployment, and future scope, see the
[repository README](../README.md).

## Local development

From this directory:

```powershell
npm install
```

Create `frontend\.env.local` with the following values:

```dotenv
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://your-project-ref.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-publishable-or-anon-key
```

Then run:

```powershell
npm run dev
```

The application is served at <http://localhost:3000>. The FastAPI backend must
also be running and configured with the same Supabase project.

## Commands

```powershell
npm run dev
npm test
npm run lint
npm run build
```

`npm test` runs the assistant Markdown renderer tests. Do not put secret keys in
`NEXT_PUBLIC_` variables: they are compiled into browser code. Use only the
Supabase browser-safe anon/publishable key in this frontend.
