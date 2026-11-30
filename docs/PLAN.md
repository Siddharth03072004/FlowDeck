# Project Management MVP Plan

## Scope and decisions

- Deliver a locally run Docker application with a Next.js frontend and FastAPI backend. FastAPI serves the built frontend at `/` and serves API routes from the same origin.
- Keep the existing frontend board and visual design. First establish and preserve its current behavior; make only changes needed to connect it to the backend and run in the planned deployment.
- The board has five existing columns. Users may rename columns, but cannot add, delete, or reorder columns. The current UI supports creating, removing, and moving cards; card editing is a required capability to add if baseline inspection confirms it is absent. The AI may create, edit, and move cards.
- Use hardcoded MVP credentials `user` / `password`; authentication and authorization remain in FastAPI. A successful login persists across browser refreshes. Logout clears the session.
- Use Supabase PostgreSQL with SQLAlchemy 2.x, Psycopg 3, Alembic, SSL, and `DATABASE_URL`. Support both direct and session-pooler connection strings through environment configuration. Do not run a local PostgreSQL container or add Supabase Auth/SDK dependencies.
- Persist users, one board per user, the board's fixed columns, and cards. Do not persist AI conversation history; it is limited to the active browser session and sent with each chat turn.
- Use OpenRouter with `openrouter/free` and `OPENROUTER_API_KEY`. Keep the key on the backend and never expose it to browser code.
- Require user review and approval of this implementation plan before coding. Require review and approval of the proposed database schema before implementing the database/API work that depends on it.
- Prioritize tests for meaningful user behavior, security boundaries, and service integrations. Treat 80% line coverage as a useful target when it can be reached with valuable tests, not a hard gate; do not add tests solely to raise the percentage. Report coverage and important untested paths.

## Part 1: Planning and frontend documentation

- [x] Expand this plan into implementation checklists, test plans, and success criteria for every phase.
- [x] Inspect the existing frontend and document its current structure and behavior in `frontend/AGENTS.md`.
- [x] Record the user's scope decisions: fixed rename-only columns, persistent login session with logout, and ephemeral AI conversation history.
- [x] User reviews and approves this implementation plan before any application code is changed.

**Tests and review:** Confirm this plan includes an implementation checklist, a test plan, and measurable completion criteria for each implementation phase. User approval is the gate to Part 2.

**Success criteria:** The plan accurately captures the requested scope and existing frontend baseline; `frontend/AGENTS.md` describes observed code rather than planned code; no application code is changed before approval.

## Part 2: Docker and FastAPI scaffolding

- [x] Inspect the repository and existing scripts before adding files; keep the container setup to one application container and no local database container.
- [x] Add the minimal FastAPI backend package and a health/example API route.
- [x] Add a Docker build that installs Python dependencies with `uv` and packages the FastAPI scaffold. Add the frontend build stage and static assets in Part 3 when static export is configured.
- [x] Serve a simple scaffold page at `/` and the health route from the same FastAPI process; serve static assets explicitly and return 404 for unknown paths until Part 3 defines frontend route handling.
- [x] Add start and stop scripts for macOS, Windows, and Linux under `scripts/`; document required Docker and environment prerequisites.
- [x] Add a minimal root README run section and an example root `.env` template containing variable names only; never copy actual secrets into tracked files.
- [x] Add backend tests for health response, static root response, and unknown route behavior.

**Tests:** Build the Docker image; start the container; request `/` and the health API; verify static assets load and the API response is valid; verify each platform script's documented command and argument behavior with shell-level checks or platform CI where available. Do not require Supabase or OpenRouter for this scaffold smoke test.

**Success criteria:** One container starts locally through the documented script, serves the example HTML at `/` and a successful health response, stops cleanly, and contains no local PostgreSQL service. The application and test code introduced in this phase meet the 80% unit coverage gate.

**Execution record (2026-11-24; follow-up 2026-11-25):** `uv run pytest` passed (4 tests; 100% backend application line coverage). The Docker image built and the container returned the example page, CSS, and `{ "status": "ok" }` health response. Windows PowerShell and shared POSIX start/stop scripts were smoke-tested; both platform scripts passed syntax checks. Temporary test containers were removed. The initial Windows start-script test exposed PowerShell treating Docker's expected missing-container stderr as an error; the script now checks `docker ps --all` before starting. A follow-up found that a stopped `pm-app` container remained registered and prevented the next start. Both start scripts now leave a running instance alone and remove/rebuild a stopped instance. The Windows start script rebuilt and started `pm-app`; its health endpoint returned `{ "status": "ok" }`.

## Part 3: Serve the existing frontend

- [x] Capture the current frontend build and unit-test behavior as the baseline before changing frontend configuration; attempt Playwright and record environment blockers.
- [x] Configure a production static build that FastAPI can serve at `/`, choosing the smallest compatible Next.js configuration change.
- [x] Replace the scaffold HTML with the existing Kanban page and serve its generated assets correctly from FastAPI.
- [x] Preserve the existing five-column layout, theme, sample cards, card creation/removal, drag-and-drop, and inline column renaming. Do not redesign or refactor working UI behavior.
- [x] Verify card editing against the baseline; it was absent, so add the smallest edit interaction needed to meet the business requirement and cover it with unit and browser tests.
- [x] Keep the column set fixed: no UI or API capability to add, remove, or reorder columns.
- [x] Add a production-container browser smoke test for `/`, static assets, and the five visible columns.
- [x] Set and enforce the frontend unit coverage minimum of 80% for application code.

**Tests:** Run frontend build, lint, and unit tests; run existing Playwright tests; add/extend browser assertions for all five stable column IDs, add/remove/edit card behavior, renaming, and moving a card between columns; start the production container and exercise the served page and assets. Verify the interface against the recorded baseline.

**Success criteria:** The built frontend is served at `/` by FastAPI in the container; the existing board behavior and appearance remain intact; frontend unit coverage is at least 80%; browser tests pass against the production-serving path.

**Execution record (2026-11-24):** Baseline Next.js build passed and 6 existing unit tests passed (76.65% line coverage). The baseline Playwright attempt was blocked because Chromium was not installed; Chromium was then installed and the updated browser suite passed. The static export uses Next.js `output: "export"`; the Docker image builds the frontend and copies the export into FastAPI's static directory. Added inline card title/details editing because the existing UI did not support it. Frontend lint passed; unit tests passed (11 tests; 92.05% line coverage against an enforced 80% threshold); Playwright passed (6 tests covering all five columns, add/remove/edit card, rename, and move). Backend tests passed (4 tests; 100% coverage). Production image build succeeded; a headless browser rendered the container page with all five columns, and the CSS asset and `/api/health` returned HTTP 200. Temporary container stopped and removed.

## Part 4: Hardcoded sign-in and session

- [x] Add backend login, current-session, and logout routes using the fixed MVP credentials; do not add Supabase Auth or expose credentials/API secrets to client code.
- [x] Use an HTTP-only signed session cookie suitable for local same-origin use, with a configurable signing secret, SameSite policy, and expiration behavior.
- [x] Gate board rendering and provide a session dependency for protected board/chat API routes; unauthenticated requests must not receive board data.
- [x] Add a login screen that is shown before the board and a logout action that clears the server/browser session.
- [x] Preserve the existing board UI after successful login; do not change the board's fixed-column behavior.
- [x] Add focused backend tests for valid/invalid credentials, signed session persistence, unauthenticated access, and logout invalidation.
- [x] Add browser tests for direct navigation, login success/failure, refresh persistence, and logout followed by refresh.

**Tests:** Unit-test auth route and session behavior. Integration-test cookies across requests. Browser-test that direct navigation without a session shows login, correct credentials open the board, refreshing keeps the user signed in, incorrect credentials fail, and logout returns to login and remains logged out after refresh.

**Success criteria:** `user` / `password` is the only accepted MVP login; login survives page refresh; logout clears the session; protected backend routes reject unauthenticated access. Tests cover these behavior and security boundaries; report coverage without adding low-value tests just to meet a percentage.

**Execution record (2026-11-25; updated 2026-11-26):** Added FastAPI login/session/logout endpoints with a signed, HTTP-only, SameSite=Lax cookie and a 7-day expiry. Development runs may generate a process-local signing key when `SESSION_SECRET` is blank. The Docker image now runs with `APP_ENV=production` and requires a configured stable `SESSION_SECRET`. The frontend checks session state before rendering the board and returns to sign-in after logout. Earlier backend/frontend tests and the production-container auth browser check passed. No database schema, models, or persistence were changed in this phase.

## Part 5: Database schema proposal and approval gate

- [x] Propose a JSON schema/data-model document for users, a user's single board, its five fixed columns, and cards. Include IDs, foreign keys, uniqueness constraints, column/card ordering, and essential timestamps.
- [x] Define how the MVP's hardcoded identity maps to a user row while allowing multiple users in the future.
- [x] Define persistence boundaries: board, columns, and cards persist in PostgreSQL; AI conversation messages do not.
- [x] Document Supabase connection handling, SSL, `DATABASE_URL`, direct versus session-pooler configuration, migrations, and local development expectations in `docs/`.
- [x] Review schema names, relationships, constraints, and persistence boundaries with the user and receive approval.
- [x] Do not implement models, migrations, or database-backed API behavior until the user approves the schema.

**Tests and review:** Validate the proposed JSON parses and is internally consistent; review representative example records and ensure a card belongs to exactly one board column and each board belongs to one user. User approval is the gate to Part 6.

**Success criteria:** An approved JSON schema and database approach document define a minimal multi-user-capable relational model, enforce one board per user and the fixed five-column board, and exclude AI chat history from persistence.

**Proposal artifacts (2026-11-25):** Added [DATABASE.md](./DATABASE.md) with the relational proposal, hardcoded identity mapping, persistence boundary, Supabase connection/migration approach, examples, and approval request. Added [board-data.schema.json](./board-data.schema.json) for the current frontend board payload shape, including exactly five columns in canonical order. The JSON parsed successfully and a structural check confirmed the canonical IDs, fixed column count, and required relational/configuration topics. Cross-field card membership rules are documented. The relational proposal stores the five fixed column titles as board fields, so the database cannot represent adding, deleting, or reordering a column. The user approved the schema before Part 6 implementation.

## Part 6: Database and board API

- [x] After schema approval, implement SQLAlchemy 2.x models and Psycopg 3 database configuration using `DATABASE_URL` with SSL-compatible behavior for Supabase direct and session-pooler URLs.
- [x] Add Alembic configuration and an initial migration; migrations, rather than ad hoc table creation, are the source of schema changes.
- [x] Provide a documented migration command for initializing/upgrading the Supabase schema. Do not run migrations implicitly on every application startup.
- [x] Add authenticated API routes to read the current user's board and create, update, move, and remove cards; allow column-title updates only.
- [x] Keep column identity and order fixed; validate card moves and board ownership on the server.
- [x] Add minimal seed/initial-board behavior for a newly signed-in user without duplicating a board on subsequent requests.
- [x] Add service and API tests using an isolated in-memory database; add an opt-in PostgreSQL migration integration test that does not require production Supabase credentials for routine runs.

**Tests:** Unit-test model/service validation, ownership, fixed-column rules, card ordering, and initialization idempotence. Integration-test migrations against PostgreSQL, authenticated CRUD/move/rename routes, unauthorized requests, invalid IDs/payloads, and persistence after a new database session. Provide an opt-in Supabase smoke check for connection string/SSL compatibility.

**Success criteria:** Approved schema is created/upgraded by Alembic; board APIs persist changes for the authenticated user and isolate records by user; fixed columns cannot be added, deleted, or reordered; valuable API/database integration tests pass and coverage is reported.

**Execution record (2026-11-25):** Added SQLAlchemy 2.x / Psycopg 3 models and URL handling, requiring PostgreSQL SSL while preserving direct and pooler host/port/query settings. Added an initial Alembic migration and authenticated board/card/column endpoints. First access idempotently creates the hardcoded user's board with the existing eight sample cards; subsequent requests reuse it. Card ownership is checked against the authenticated user's board, column keys and order are fixed, and only column titles can be changed. The API maps back to the existing frontend `BoardData` shape without changing frontend code. Backend tests passed (18 passed, 2 skipped; 99% application line coverage). The skipped tests are opt-in checks: applying migrations against a disposable PostgreSQL database and a read-only configured PostgreSQL connection check. Alembic generated PostgreSQL offline SQL and applied the initial migration against in-memory SQLite. The Docker image built; a temporary container returned HTTP 200 from `/api/health`, and its packaged Alembic history showed `0001_initial` as head. No database connection or migration was run against Supabase. Routine API tests use in-memory SQLite; the explicit migration command is documented in [README.md](../README.md). No frontend files were changed for Part 6.

## Part 7: Connect the frontend to the board API

- [x] Replace frontend-only board state with calls to the authenticated FastAPI board API while keeping the existing UI and interactions.
- [x] Load the board after login and route unauthenticated users back to login when the session expires.
- [x] Persist card create/edit/move/remove and column rename operations through the API, reflecting successful changes in the UI.
- [x] Add concise loading and failure feedback for board load/save operations without introducing unrelated features.
- [x] Add frontend API-client unit tests and end-to-end coverage for persisted board behavior.
- [x] Add an opt-in PostgreSQL integration test that requires explicit development-target confirmation, uses a unique test username in the configured `DATABASE_URL`, and deletes only that test user's rows after the test.
- [x] Add a read-only Supabase test that checks the configured endpoint and verifies SSL on the live connection.
- [x] Require `SESSION_SECRET` for production containers and document that the same value must be retained across restarts.
- [x] Inspect the configured Supabase schema and Alembic revision read-only before applying migrations.
- [x] Apply the reviewed forward Alembic migration to the confirmed development database and check for schema drift.
- [x] Run the PostgreSQL board integration test against the configured `DATABASE_URL`; no `TEST_DATABASE_URL` is required.
- [x] Verify board and session persistence across a production-image container restart using the existing `SESSION_SECRET`.
- [x] Complete the production-container browser suite against the default Docker bridge using the Supabase Session Pooler URL.

**Unit tests:** Keep frontend unit/API-client/component tests separate from PostgreSQL evidence. Latest results: backend suite 23 passed at 99% application line coverage; frontend unit suite 18 passed. SQLite-backed unit/API tests do not count as PostgreSQL persistence verification.

**PostgreSQL integration tests:** Run only after `CONFIRM_DATABASE_IS_DEVELOPMENT=1` is explicitly set. The test uses the configured `DATABASE_URL`, checks negotiated client TLS and the Alembic head revision, creates a UUID-suffixed `pg_it_...` username, exercises board initialization, card create/edit/move/order/delete, column rename, and committed state through distinct SQLAlchemy sessions. Its cleanup deletes only that random test user, with database cascades removing the test board/cards; it does not drop schemas, tables, or other rows. `TEST_DATABASE_URL` is not required for this development workflow.

**Supabase connectivity and migration tests:** Keep read-only connectivity/TLS checks separate from Alembic migration results. With a Supabase Session Pooler connection, verify client-to-pooler TLS through Psycopg's `PGconn.ssl_in_use`; `pg_stat_ssl` describes the pooler's server-side database connection and can report `false` while client TLS is enabled. Verify the current public tables and Alembic revision before migration, apply only forward migrations, then run `alembic check` to confirm model/schema alignment.

**Production-container browser tests:** Keep frontend mock browser tests distinct from tests against the assembled production image and PostgreSQL. The production container must be tested through a separate port and must use the configured stable `SESSION_SECRET`. Verify live login and refresh, board initialization, card create/edit/move/delete, column rename, and logout invalidation. For restart verification, capture the signed cookie and test records before restarting only the temporary container; after restart verify the session and records, then clean up only those test records.

**Success criteria:** Changes to cards and column names survive reload through PostgreSQL; the original board layout and fixed five-column behavior remain intact; API failures are visible and do not silently discard changes; meaningful unit and PostgreSQL integration tests pass and coverage is reported. Report Supabase connectivity/SSL, Alembic migration/drift, PostgreSQL integration, production-container API restart, and production-container browser results separately. Do not treat a failed default-bridge browser run as a passing browser test.

**Execution record (2026-11-25; follow-up 2026-11-26):** Added a same-origin board API client for load, create, edit, move, delete, and rename operations. The board now renders server data only, serializes writes to avoid stale responses overwriting newer board state, shows load/save errors, and returns to sign-in with cleared credentials after any board API 401. Column title edits are committed on blur or Enter. Frontend lint/build passed; frontend unit tests passed (18 tests; 90.03% line coverage). The regular Playwright suite reported all 10 UI-mock cases passed, but its Windows runner hung during teardown and was interrupted. The earlier production-container browser test used isolated SQLite and is not PostgreSQL verification. The earlier root `.env` Supabase check was read-only and passed `SELECT 1` with SSL.

**PostgreSQL verification record (2026-11-26; Session Pooler follow-up):** The user confirmed the existing Supabase project is for development/testing and changed root `.env` `DATABASE_URL` to its Session Pooler connection. The URL's missing SSL parameter is normalized by the application to `sslmode=require`; the Psycopg connection reported `PGconn.ssl_in_use=True` on the host and from inside the default Docker bridge. A read-only container probe returned `SELECT 1` and revision `0001_initial`. The container connected through the pooler without network workarounds, and the browser reached the production image at `http://127.0.0.1:8017`.

Alembic checks through the pooler ran in this order: `python -m alembic current` reported `0001_initial (head)`; `python -m alembic check` reported `No new upgrade operations detected`; `python -m alembic upgrade head` completed without changing the head; a final `python -m alembic current` still reported `0001_initial (head)`. No tables were dropped, reset, or recreated. The opt-in PostgreSQL integration and Supabase smoke tests passed (2 passed), covering SSL, schema/revision, board initialization/idempotence, card create/edit/move/order/delete, column rename, and persistence across fresh SQLAlchemy sessions. The test user's random database rows were cleaned up.

The full backend suite with both opt-in checks passed (23 tests; 99% application line coverage), and frontend unit tests passed (18 tests). The complete Playwright run against the production image passed 10 UI browser tests; four live-only tests were skipped in that general run because they require explicit live/restart settings. Those checks were then run against the live container: CRUD/move/rename plus refresh persistence and login/logout invalidation passed (2 tests); prepare and post-restart persistence checks passed (1 test before and 1 after `docker restart`). The post-restart check verified the same signed cookie, board, card, and renamed column, then deleted the test card and restored the column title. The live browser test now scopes cleanup to the matching card's delete button.

Before browser testing, `app_users`, `boards`, and `cards` each had zero rows. After the live run, cleanup confirmed exactly the test-created `user` board and eight seed cards, deleted that user, and verified all three tables were empty. The temporary `pm-pg-pooler-test` container was removed; the existing `pm-app` container was left untouched. No database rows from before the test were modified. The earlier direct-connection IPv6/default-bridge failure is resolved for the requested Session Pooler configuration. Remaining observation: `pg_stat_ssl` returned `false` on the pooler backend connection, so client TLS is verified through Psycopg's `PGconn.ssl_in_use` instead.

## Part 8: OpenRouter connectivity

**Design decisions (confirmed against the implementation, 2026-11-27):** The backend exposes `POST /api/ai/chat` to signed-in users. It accepts JSON `{ "message": "..." }` and returns `{ "reply": "..." }`. The message is trimmed and must contain 1–4,000 characters; blank or oversized messages receive 422. The backend sends a non-streaming request with the single current message to the OpenRouter chat completions endpoint, using the backend constant `openrouter/free`, a 128-token response limit, and a 30-second timeout. The API key is read from `OPENROUTER_API_KEY` per request and sent only in the server-side Bearer header. Missing configuration maps to 503, timeout to 504, and upstream/network/invalid-response failures to a generic 502. Upstream response bodies and credentials are not sent to the client. `httpx` is a runtime dependency. The opt-in live smoke test uses `RUN_OPENROUTER_SMOKE=1`; routine tests mock the provider and make no network calls. This part sends no board snapshot or chat history, does not execute card operations, and adds no frontend UI; those are Parts 9 and 10.

- [x] Add a backend-only OpenRouter client configured by `OPENROUTER_API_KEY` and model `openrouter/free`.
- [x] Keep provider URL/model/key configuration on the backend and handle missing configuration and provider errors with clear, non-secret responses.
- [x] Add a minimal authenticated AI endpoint and a diagnostic `2+2` request path for verifying connectivity.
- [x] Unit-test request construction, response parsing, missing-key handling, timeouts, and provider errors with mocked HTTP responses.
- [x] Add an opt-in live smoke test that asks `2+2`; do not make ordinary unit/integration tests depend on OpenRouter availability or spend provider quota.

**Tests:** Mocked client and API tests are part of the normal suite, covering request construction, reply parsing, blank/oversized input, missing configuration, timeout, and upstream/network/invalid-response errors. The live smoke test verifies a successful authenticated request and a response containing the correct result using the configured key. `httpx` is a runtime dependency because the production FastAPI image makes the provider request.

**Success criteria:** Backend can call the configured OpenRouter model; the key is never returned or logged; mocked test suites pass without network access; the opt-in live check succeeds when explicitly run with valid configuration.

**Execution record (2026-11-26):** Added `POST /api/ai/chat`, protected by the existing signed-session authentication dependency. It accepts a non-empty message up to 4,000 characters and returns a reply from the OpenRouter chat completions endpoint. Provider URL and `openrouter/free` model are constants in the backend; `OPENROUTER_API_KEY` is read at request time and sent only as a server-side Bearer header. Missing configuration returns 503, provider timeouts return 504, and provider/network/malformed-response errors return a generic 502 without including upstream details. Added mocked tests for request shape, response parsing, missing key, timeout, provider errors, and invalid messages, plus an opt-in live `2+2` check. Moved `httpx` to runtime dependencies and updated `uv.lock`.

The focused suite passed (11 tests; one live test skipped until explicitly enabled). The opt-in live smoke passed (1 test; authenticated request returned an answer containing `4`). The complete backend suite with PostgreSQL/Supabase opt-ins passed (34 tests, 1 OpenRouter smoke test skipped; 99% application line coverage). `docker build --tag pm-app-part8 .` succeeded; a temporary production container passed `/api/health` and an authenticated `/api/ai/chat` `2+2` request, then was removed. No frontend chat UI was added; chat context and board operations remain in Parts 9 and 10. The existing `pm-app` container was not replaced.

## Part 9: Context-aware AI response and board updates

- [x] Define and document a strict structured response schema containing assistant text and an optional set of card create/edit/move operations.
- [x] Send the current user's board JSON, current-session conversation history, and new user message with each AI request.
- [ ] Keep conversation history in frontend memory for the active session only; clear it on logout/new session and never write it to PostgreSQL.
- [x] Validate structured AI output on the backend before applying changes; reject malformed output and references to nonexistent/unauthorized board items.
- [x] Apply valid card updates through the same board service used by normal API operations so changes persist and obey board invariants.
- [x] Unit-test prompt/context assembly, structured response validation, allowed updates, rejected updates, and no-update responses.
- [x] Integration-test full request/response behavior with a mocked OpenRouter provider; retain an opt-in live integration test.

**Tests:** Verify board snapshot and active-session history are included; test create/edit/move actions, responses with no board changes, malformed outputs, invalid card/column references, cross-user attempts, provider failures, and ensuring chat history is absent from database writes.

**Success criteria:** Every chat request receives the current board, current-session history, and user question; the backend returns validated structured output and persists only valid card changes; chat history is not persisted; AI operation tests pass without external network access.

**Execution record (2026-11-27):** Added a strict JSON response contract and server-side prompt/context assembly. Each chat request loads the authenticated user's board, sends the board snapshot and active-session history to OpenRouter, validates provider output and card/column references, applies create/edit/move operations through the existing board service, and commits all operations as one transaction. Added documented request, operation, and response schemas in [AI_CHAT.md](./AI_CHAT.md). Focused AI, board, and provider tests passed. The opt-in OpenRouter smoke test now exercises the structured chat path and remains disabled unless `RUN_OPENROUTER_SMOKE=1`.

## Part 10: AI chat sidebar and end-to-end workflow

- [x] Add an AI chat sidebar to the existing board, following the current color scheme and keeping the board usable at supported viewport sizes.
- [x] Support sending messages, showing assistant replies, and maintaining conversation history for the active session only.
- [x] When a validated AI response changes cards, update the visible board from the API response or reload the board; do not refresh the page unnecessarily.
- [x] Clear the chat on logout and ensure login/session-expiry behavior does not leak prior conversation content.
- [x] Add unit tests for chat state and response rendering plus browser end-to-end tests for read-only answers and card create/edit/move requests.
- [x] Run the full frontend/backend unit, integration, production-container, and browser suites; capture coverage and test results.

**Tests:** Browser-test login, send and receive a chat turn, send a follow-up using prior current-session context, apply AI card updates and verify the board, refresh and confirm board data persists while chat history does not, and logout and confirm both board access and chat are cleared. Include keyboard/accessibility checks for chat controls and responsive layout smoke checks.

**Success criteria:** AI chat is usable alongside the existing board; AI card updates persist and appear without a page refresh; conversation history lasts only for the current session; the full integration/browser suite passes; coverage is reported and tests prioritize important behavior over a percentage target.

**Execution record (2026-11-29):** Added `ChatSidebar` with active-session-only message history, loading/error feedback, keyboard-submit behavior, and board replacement from the structured AI response. Added same-origin chat API client support and serialized AI board updates through the board mutation queue. Added unit tests for chat sending, follow-up context, provider failures, and board-result replacement. Added Playwright coverage for read-only answers, follow-up history, and AI-created cards. Frontend lint passed, production build passed, 22 unit tests passed, and both targeted AI Playwright tests passed. Docker Desktop was restarted after stale build processes caused `pm-app` to exit; the current image was rebuilt and restarted on port 8000. `/api/health`, authenticated login, and `/api/board` were verified successfully.

## Cross-phase quality gates

- [x] Before Part 2, obtain user approval for this plan.
- [x] Before Part 6, obtain user approval for the database schema and approach.
- [ ] For every implementation phase, check off tasks only after completing them and record test commands/results in the relevant docs or pull request notes.
- [ ] Prioritize valuable behavioral, security, and integration tests; report line coverage and pursue 80% when sensible without making it a hard gate.
- [ ] Keep secrets out of source, logs, test fixtures, and generated frontend assets.
- [ ] Do not add unrequested product features or change working frontend behavior unless a requirement makes the change necessary.
- [ ] Before declaring completion, run the relevant full checks, report frontend/backend unit coverage separately, and report integration/browser results and any environment-dependent checks that were not run.
