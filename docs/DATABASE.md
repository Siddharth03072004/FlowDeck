# Database proposal and connection approach

This document records the schema approved for Part 6 and its implemented connection and migration approach.

## Current application baseline

- FastAPI owns authentication. The current MVP session identifies the hardcoded account with the username `user`.
- The existing frontend board payload is defined by `BoardData` in `frontend/src/lib/kanban.ts`: five columns in a stable order and a card map keyed by card ID. The stable column IDs are `col-backlog`, `col-discovery`, `col-progress`, `col-review`, and `col-done`.
- Cards are created, edited, removed, reordered, or moved. Column identity and order are fixed; only titles may change.
- The current board is in memory. AI chat history is intended to stay in the active browser session and must not be written to PostgreSQL.

The proposed browser/API representation is specified in [board-data.schema.json](./board-data.schema.json). The schema enforces five items in canonical order and the existing stable column IDs. Cross-field rules that JSON Schema cannot express portably are listed below.

## Proposed relational model

Use PostgreSQL UUID primary keys for rows and timestamps in UTC (`timestamptz`). The stable frontend column IDs map to the `column_key` values shown here.

| Table | Columns and constraints |
| --- | --- |
| `app_users` | `id uuid primary key`; `username text not null unique`; `password_hash varchar(255) not null`; `created_at timestamptz not null`; `updated_at timestamptz not null`. Store only the PBKDF2 password hash, never plaintext passwords. |
| `boards` | `id uuid primary key`; `user_id uuid not null unique references app_users(id) on delete cascade`; `name text not null`; five required `varchar(120) not null` title fields `backlog_title`, `discovery_title`, `progress_title`, `review_title`, `done_title` with their canonical titles as defaults; `created_at timestamptz not null`; `updated_at timestamptz not null`. The unique `user_id` permits at most one board per user. Storing the five titles as fixed fields makes the board's column set and order part of its schema, so rows cannot be added, removed, or reordered. |
| `cards` | `id uuid primary key`; `board_id uuid not null references boards(id) on delete cascade`; `column_key text not null check (column_key in ('backlog', 'discovery', 'progress', 'review', 'done'))`; `position integer not null check (position >= 0)`; `title varchar(200) not null`; `details text not null default ''`; `created_at timestamptz not null`; `updated_at timestamptz not null`; unique `(board_id, column_key, position)`. |

The board row contains exactly five column-title fields, so the database schema itself cannot represent an added, deleted, or reordered column. The API maps those fields to the stable frontend IDs and only accepts title updates. The card `column_key` check restricts cards to one of those five columns; `board_id` anchors the card to its owning board. The unique position constraint gives each card a deterministic place within its column. A card move or reorder must update affected positions transactionally and leave positions contiguous from zero.

The MVP retains `user` / `password` as the legacy demo account, but new accounts are created through `/api/auth/signup` and receive an independent password hash and board. The signed session stores the normalized username, and each board API derives ownership from that username. The legacy account and signup accounts are both represented by distinct `app_users` rows. Board ownership continues to use the user UUID.

## Example records and payload invariants

Representative relational values (UUIDs shortened for readability):

```text
app_users: (u1, "user", created_at, updated_at)
boards:    (b1, u1, "My Board", "Backlog", "Discovery", "In Progress", "Review", "Done", created_at, updated_at)
cards:     (c1, b1, "backlog", 0, "Align roadmap themes", "Draft quarterly themes.", created_at, updated_at)
```

The API serializes column keys to the current frontend IDs (`backlog` to `col-backlog`, etc.) and serializes cards to the current `BoardData` shape. In addition to JSON Schema validation, board-service validation must ensure:

1. Every `column.cardIds` value resolves to a card in `cards`.
2. Every card ID occurs in exactly one column's `cardIds` array.
3. The card's persisted `board_id` and `column_key` agree with its containing board and column.
4. The returned board contains the five canonical column keys once each, in canonical order.
5. Client requests cannot create, delete, or reorder columns; they may only update a column title.

## Persistence boundary

- Persist `app_users`, the user's password hash, the user's single board, its five column titles/order, and cards including card order.
- Do not create a chat/conversation/message table. Current-session conversation history is sent with an AI request and remains in frontend memory only; it is cleared on logout/new session.
- Do not persist the hardcoded MVP password, session cookie, OpenRouter API key, or AI conversation history.

## Supabase configuration and development approach

- Put the Supabase PostgreSQL connection URI in root `.env` as `DATABASE_URL`; `.env.example` contains variable names only. Never commit the populated `.env` or print credentials in logs or test output.
- Use SQLAlchemy 2.x with Psycopg 3. Standard PostgreSQL URIs are normalized to SQLAlchemy's `postgresql+psycopg://` driver form when creating the engine, retaining provider-supplied host, port, database, user, password, and query parameters. If `sslmode` is omitted, require it; reject `sslmode=disable`.
- Require TLS. Supabase direct and session-pooler connection strings are both supplied via `DATABASE_URL`; select the desired endpoint in the connection string, and keep `sslmode=require` (or a stricter provider-supported SSL mode) in effect. Do not hardcode endpoint addresses or credentials.
- Keep the database optional for auth-only phases and local frontend/backend tests. Routine API tests use in-memory SQLite, which is not PostgreSQL verification. The opt-in PostgreSQL integration test can use the confirmed development `DATABASE_URL`; it requires `RUN_POSTGRES_INTEGRATION=1` and `CONFIRM_DATABASE_IS_DEVELOPMENT=1`, and creates a uniquely named user whose rows it deletes after the test. `TEST_DATABASE_URL` is not required for the current development workflow.
- Use Alembic as the sole schema migration mechanism. Inspect the target schema and current revision before applying a migration. Apply only reviewed forward migrations with `uv run alembic -c alembic.ini upgrade head` from `backend/`; do not create/upgrade tables on application startup. Never downgrade or drop application tables as part of test cleanup.
- Do not add a PostgreSQL service/container to Docker Compose or the application Docker image; PostgreSQL is managed by Supabase.

## Database test categories

- **Unit/API tests:** `uv run pytest -m "not postgres and not supabase"`. These test request behavior and are not evidence of PostgreSQL persistence.
- **PostgreSQL integration test:** After confirming the configured development `DATABASE_URL` is safe for temporary records, set `RUN_POSTGRES_INTEGRATION=1` and `CONFIRM_DATABASE_IS_DEVELOPMENT=1`, then run `uv run pytest tests/test_postgres_migrations.py -q`. The test requires PostgreSQL with SSL and Alembic at `0002_app_user_passwords`; it creates a UUID-suffixed username and exercises board APIs across separate SQLAlchemy sessions. Cleanup deletes only that exact test user, cascading only its board/cards. It does not create/drop schemas or tables, and never runs against production.
- **Supabase connectivity test:** Set `DATABASE_URL` to the intended Supabase endpoint and `RUN_SUPABASE_SMOKE=1`, then run `uv run pytest tests/test_supabase_smoke.py -q`. This read-only test verifies the target is Supabase, runs `SELECT 1`, and confirms the server reports SSL for the active connection.
- **Supabase migration verification:** First inspect the existing schema and Alembic revision read-only. Then apply only `upgrade head` to the confirmed development project and run `alembic check`. Keep this result distinct from the read-only connectivity check.
- **Production-container browser tests:** These are separate from unit/API and PostgreSQL tests. Set `PM_BASE_URL` to the assembled production image and use the opt-in live API and container-restart Playwright cases. They require the production container to reach Supabase. In the current Windows Docker environment, the direct endpoint resolves only to IPv6, and the default bridge reports `Network is unreachable`; use Docker IPv6 routing or an IPv4-capable session-pooler URL for the same project before claiming the container browser suite passed.
- **Production-container API restart check:** The direct container API can be exercised independently when the container has a working route to Supabase. Reuse the same `.env` `SESSION_SECRET`, carry the authenticated cookie over `docker restart`, verify test board/card/column state, then clean only the temporary user and its cascaded rows.

The Part 5 proposal was approved before the Part 6 implementation. No migration is run automatically at startup, and no local PostgreSQL container is used.
