# Deployment & Operations Guide

## Local Development (SQLite WAL + Next.js)
1. Backend:
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
2. Frontend:
   ```powershell
   cd frontend
   npm run dev
   ```

## Supabase Migration Instructions
1. Link Supabase project or use local Supabase CLI (`supabase start`):
   ```bash
   supabase db push
   ```
   Or execute `supabase/migrations/001_initial_schema.sql` and `002_rls_and_functions.sql` in the Supabase SQL Editor.
2. Set `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_JWT_SECRET` in `backend/.env`.
3. Set `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` in `frontend/.env.local`. Never place `SUPABASE_SERVICE_ROLE_KEY` in `frontend/.env*`.

## Docker Compose Production Startup
```bash
docker compose up --build -d
```
