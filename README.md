# FlowDeck

FlowDeck is a self-hosted project management app with a persistent, per-user board and an AI assistant. The Next.js frontend is exported as static files and served by the FastAPI backend in a single Docker container. PostgreSQL is hosted by Supabase; it is not run locally.

## Features

- Create an account or sign in with the demo account (`user` / `password`).
- Keep a separate board for each account.
- Rename the five fixed board columns.
- Create, edit, delete, drag, and move cards.
- Ask the AI assistant to create, edit, and move cards.

The AI conversation is kept only in the active browser session. The assistant cannot delete cards or change columns.

## Requirements

- Docker
- A Supabase PostgreSQL database and its connection URI
- An OpenRouter API key to use the AI assistant

## Configure

Create a `.env` file in the repository root with:

```dotenv
DATABASE_URL=postgresql://<user>:<password>@<host>:<port>/<database>?sslmode=require
SESSION_SECRET=<long-random-secret>
OPENROUTER_API_KEY=<your-openrouter-api-key>
```

Use the Supabase direct or session-pooler URI for `DATABASE_URL`. SSL is required; if `sslmode` is omitted, the backend adds `require`. `OPENROUTER_API_KEY` is only needed for AI chat.

Generate a unique, cryptographically secure `SESSION_SECRET` and keep it unchanged between restarts. It signs the login cookie; changing it invalidates existing sessions. Never commit `.env` or share its contents.

## Run with Docker

From the repository root, start the app:

```bash
# macOS or Linux
./scripts/start.sh

# Windows PowerShell
./scripts/start.ps1
```

The script builds the image and starts the container. Open [http://localhost:8000](http://localhost:8000). The health endpoint is [http://localhost:8000/api/health](http://localhost:8000/api/health).

Apply database migrations explicitly after starting the container:

```bash
docker exec pm-app uv run --no-sync alembic -c alembic.ini upgrade head
```

Migrations are not run automatically. Apply them before signing up or loading a board, especially when upgrading an existing database.

Stop the app with:

```bash
# macOS or Linux
./scripts/stop.sh

# Windows PowerShell
./scripts/stop.ps1
```

If the container is already running, the start script leaves it running. Stop it before starting again to rebuild and recreate it.

## Development and tests

### Frontend

From `frontend/`:

```bash
npm ci
npm run lint
npm run test:unit
npm run test:e2e
```

The Playwright tests run against the Next.js development server and mock the API. Use Docker to test the complete FastAPI, database, and frontend integration.

### Backend

From `backend/`:

```bash
uv sync
uv run pytest -m "not postgres and not supabase"
```

PostgreSQL integration and Supabase connectivity checks are opt-in. Follow the safeguards and commands in [docs/DATABASE.md](docs/DATABASE.md) before running them against a database.

## Project layout

| Path | Purpose |
| --- | --- |
| `frontend/` | Next.js application, unit tests, and Playwright tests |
| `backend/app/` | FastAPI routes, authentication, board logic, and AI integration |
| `backend/migrations/` | Alembic database migrations |
| `backend/tests/` | Backend unit, API, and opt-in integration tests |
| `scripts/` | Docker start and stop scripts for macOS, Linux, and Windows |
| `docs/` | Database configuration and AI chat contract |

## Configuration and data

- `DATABASE_URL` connects to Supabase PostgreSQL over SSL. Direct and session-pooler URLs are supported.
- `SESSION_SECRET` must be set for the production container and must remain stable between restarts.
- `OPENROUTER_API_KEY` stays on the backend. The AI integration uses the `openrouter/free` model.
- Each account has one board. Board and card changes are persisted to the database and isolated by account.
- AI chat history is not persisted.

For the database schema and migration details, see [docs/DATABASE.md](docs/DATABASE.md). For the AI request and response format, see [docs/AI_CHAT.md](docs/AI_CHAT.md).
