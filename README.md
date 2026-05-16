# Shoplinky Campaign Generator

Founder-demo-first prototype for a multi-agent campaign generation workflow.

## Stack

- Backend: FastAPI, LangGraph, SQLModel, Anthropic Claude Haiku
- Frontend: React, TypeScript, Vite
- Data: SQLite + seeded creator dataset

## Run

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Environment

Create `backend/.env`:

```bash
ANTHROPIC_API_KEY=your_key
ANTHROPIC_MODEL=claude-haiku-4-5-20251001
DATABASE_URL=sqlite:///./shoplinky.db
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

If `ANTHROPIC_API_KEY` is missing, the workflow will fail fast instead of silently mocking AI behavior.

For deployed frontends, set `VITE_API_BASE_URL` to your public backend URL, for example:

```bash
VITE_API_BASE_URL=https://shoplinky-api.onrender.com/api
```
