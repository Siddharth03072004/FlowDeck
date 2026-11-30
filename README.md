# Project Management MVP

## Run locally

Install Docker and copy `.env.example` to `.env`. Set `DATABASE_URL` to a Supabase PostgreSQL URI with SSL enabled. Start with `./scripts/start.sh` on macOS/Linux or `./scripts/start.ps1` on Windows. The app is served at `http://localhost:8000`. Stop it with `./scripts/stop.sh` or `./scripts/stop.ps1`.

Set a non-empty, randomly generated `SESSION_SECRET` in `.env` before starting the production container. Keep it unchanged across restarts and container recreation so existing sign-in cookies remain valid. The container exits at startup if it is missing.

After the container starts, apply the schema once with `docker exec pm-app uv run --no-sync alembic -c alembic.ini upgrade head`. This is an explicit command; the app does not run migrations on startup. The migration sequence includes signup password storage for `app_users`.

Sign in with the legacy `user` / `password` account or create a new account from the sign-in screen.

After stopping, run the start script again to rebuild and recreate the stopped container. If it is already running, the script reports its URL without restarting it.

## Backend tests

From `backend/`, run `uv run pytest -m "not postgres and not supabase"` for the unit/API suite. Genuine PostgreSQL integration is separate and opt-in: set `TEST_DATABASE_URL` to an isolated PostgreSQL database and `CONFIRM_TEST_DATABASE_ISOLATED=1`, then run `uv run pytest tests/test_postgres_migrations.py -q`. The test migrates a temporary schema and removes that schema afterward. For Supabase connection/SSL only, set `DATABASE_URL` from `.env`, set `RUN_SUPABASE_SMOKE=1`, and run `uv run pytest tests/test_supabase_smoke.py -q`.
