# Backend Guide

- The backend is a Python FastAPI application in `app/`.
- `app/main.py` serves the static Next.js export at `/` and a health response at `/api/health`.
- In Docker, `static/` is the generated Next.js export. The checked-in scaffold page and stylesheet remain a local test fixture until the production image build supplies the export.
- Dependencies and test configuration live in `pyproject.toml`; use `uv` to manage the project and `uv run pytest` to run tests.
- Tests live in `tests/`. Prefer focused tests for valuable behavior and security boundaries; pytest reports line coverage without enforcing a percentage gate.
- Keep the FastAPI backend as the owner of authentication, database access, and OpenRouter calls. Do not add Supabase Auth or expose server secrets to frontend assets.
- Authentication uses a signed HTTP-only cookie. Add `require_authenticated_user` as a dependency to protected API routes.
- The Docker image runs with `APP_ENV=production`; `SESSION_SECRET` is mandatory there. Keep the same non-empty random secret in `.env` through container restarts and recreation so sessions remain valid. Non-production runs may generate a process-local development secret.
- SQLAlchemy models live in `app/models.py`, database setup in `app/database.py`, and board persistence in `app/board_service.py` / `app/board.py`.
- Use Alembic migrations under `migrations/`; apply them explicitly with `uv run alembic -c alembic.ini upgrade head` from `backend/`. Never migrate automatically at application startup.
- `DATABASE_URL` selects Supabase direct or session-pooler connection details. PostgreSQL URLs are normalized to Psycopg 3 and SSL is required. Keep credentials out of source and logs.
- Board API routes are authenticated. The first board read creates the hardcoded user's board and initial sample cards once; chat history is not persisted.
- Do not add database models or persistence before the user approves the schema in Part 5.
