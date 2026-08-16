# FitAI Search Engine

An AI-ready fashion commerce platform: a FastAPI + PostgreSQL backend that powers product search, personalized outfit/size recommendations, body-scan based fit intelligence, wishlists, affiliate/marketplace integrations, and an admin dashboard, paired with a Next.js frontend.

The recommendation stack is **deterministic-first**: a rules/behavior-based scoring engine (V2) produces the actual rankings, and an optional AI layer only adds natural-language explanations on top — it never changes scores or invents product facts. See [`docs/ai-recommendations.md`](docs/ai-recommendations.md) for the full design.

## Status

This is an active work-in-progress MVP. See [`docs/mvp-progress.md`](docs/mvp-progress.md) for the live feature checklist and module completion percentages. As of the last update:

- Auth, wishlist, product comparison, search history, and recently-viewed are **done**.
- Product search, recommendations, profiles, admin, and outfit builder are **partial**.
- Digital Twin, Motion Intelligence, and the AI Shopping Assistant modules are **not started**.

## Tech Stack

**Backend**
- FastAPI + Uvicorn
- PostgreSQL via SQLAlchemy + `psycopg`
- Alembic for migrations
- JWT auth (`PyJWT`) with `pwdlib[argon2]` password hashing
- Pydantic Settings for config
- Pytest for testing

**Frontend**
- Next.js (linked as a `frontend/` submodule — see note below)

**AI / Search integrations**
- Pluggable AI provider abstraction (`mock` provider for dev, OpenAI-compatible provider for production)
- Pluggable product-search provider abstraction (SerpAPI provider, mock catalog, no-op fallback)

**Infra**
- Docker Compose for local PostgreSQL

> **Note on `frontend/`:** in the current repo state this directory is committed as an empty git submodule reference with no resolvable URL. It needs to be re-linked to the actual Next.js frontend repo (or converted to a regular directory) before `git submodule update` will work.

## Project Structure

```
backend/
  app/
    api/            # FastAPI routers (auth, products, search, wishlist, admin, marketplace, ...)
    core/           # settings & security
    data/           # seed data (body presets, brand size charts)
    database/       # SQLAlchemy session/engine setup
    models/         # ORM models
    schemas/        # Pydantic request/response schemas
    services/       # business logic, incl. ai/, ingestion/, outfit/, product_search/, recommendation/
  alembic/          # DB migrations
  data/products.json
  scripts/          # smoke tests, catalog expansion utilities
  tests/            # pytest suite
docs/
  ai-recommendations.md
  mvp-progress.md
frontend/           # Next.js app (submodule — see note above)
docker-compose.yml  # local Postgres
.agent.md           # conventions for AI coding agents working on this repo
```

## Key Features

- **Auth** — email/password JWT auth, email verification, password reset
- **Profiles & body scan** — onboarding, preferred size, body measurements
- **Product search** — catalog filters plus live web search via SerpAPI, with search history for logged-in users
- **Recommendations (V2)** — `final_score = (profile_score × 0.70) + (behavior_score × 0.30)`, with explainable reasons and alternatives; optional AI-written insights layered on top of the top-N candidates only
- **Size recommendation** — rule-based sizing from height/weight/body type, brand-aware size charts
- **Wishlist, Closet/Outfits, Compare (up to 3 products)**
- **Marketplace & affiliate** — ingestion adapters (DummyJSON, JSON, mock), affiliate click tracking, price history/alerts
- **Admin dashboard** — stats, ingestion controls, user management

## Getting Started

### Prerequisites
- Python 3.11+
- Docker (for PostgreSQL) or a local PostgreSQL 16 instance
- Node.js (once the `frontend/` submodule is linked)

### 1. Start the database
```bash
docker compose up -d
```
This starts PostgreSQL on `localhost:5432` with the credentials in `docker-compose.yml`.

### 2. Backend setup
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # then fill in secrets as needed
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Visit `http://localhost:8000/health` and `http://localhost:8000/health/ready` to confirm the API and DB connection are up. Interactive API docs are at `http://localhost:8000/docs`.

### 3. Frontend setup
Once `frontend/` is linked to a real Next.js app:
```bash
cd frontend
npm install
npm run dev   # http://localhost:3000
```

### Running tests
```bash
cd backend
pytest -q
```
There's also a cross-verify smoke script: `python scripts/cross_verify_smoke.py`.

### Key environment variables (`backend/.env`)

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Postgres connection string |
| `SECRET_KEY` | JWT signing secret |
| `AI_ENABLED`, `AI_PROVIDER`, `AI_MODEL`, `AI_API_KEY`, `AI_BASE_URL` | Optional AI insight layer (off by default) |
| `PRODUCT_SEARCH_ENABLED`, `PRODUCT_SEARCH_PROVIDER`, `SERPAPI_API_KEY` | Live product search |
| `ADMIN_EMAIL` | Users registering with this email get `is_admin=true` |
| `SMTP_*`, `FRONTEND_URL` | Transactional email (falls back to auto-verify / dev token in `DEBUG` mode when unset) |

Full list in `backend/.env.example`.

## Roadmap

Per `docs/mvp-progress.md`, current priorities are:
1. Real marketplace integrations
2. Social login (Google/Apple)
3. Full admin portal (product moderation, audit logs)
4. Price alert job using notification preferences
5. Email templates with HTML branding

## Working Conventions

`.agent.md` documents the maintenance conventions for this repo (test-before-commit, no force-pushes, avoid large refactors without approval) — worth a read before making changes, whether by hand or via an AI coding agent.
