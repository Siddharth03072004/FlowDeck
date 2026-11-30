# Frontend Guide

## Existing app

- This is a Next.js App Router application using TypeScript, React, and Tailwind CSS.
- `src/app/page.tsx` renders the `KanbanBoard` at `/`; `src/app/layout.tsx` sets page metadata, fonts, and global CSS.
- `src/components/KanbanBoard.tsx` owns the board's in-memory state and drag-and-drop behavior. The initial board data and move helper are in `src/lib/kanban.ts`.
- The board starts with five columns and sample cards. Columns can be renamed. Cards can be added, edited, removed, reordered, and moved between columns. The column set is fixed; do not add controls for adding, removing, or reordering columns.
- `KanbanColumn`, `KanbanCard`, `KanbanCardPreview`, and `NewCardForm` render the board pieces. Styling and theme variables are in `src/app/globals.css`.
- Board state currently exists only in React memory. `AuthGate` checks the FastAPI session before rendering the board and handles sign-in/sign-out; board data is not yet connected to an API or database.

## Project commands and tests

- `npm run dev` starts the local Next.js development server.
- `npm run build` builds the frontend.
- `npm run lint` runs ESLint.
- `npm run test:unit` runs Vitest tests under `src/` in jsdom.
- `npm run test:e2e` runs Playwright tests under `tests/` in Chromium and starts the development server when needed.
- `npm run test:all` runs both unit and browser tests.
- Unit tests cover board behavior, card editing, `AuthGate`, `KanbanBoard`, `KanbanCardPreview`, and app layout/page. Playwright checks sign-in, refresh persistence, logout, board rendering, card operations, renaming, and moving a card.
- Vitest reports line coverage. Prefer focused tests for valuable behavior and security boundaries; do not add tests solely to reach a percentage target.

## Change guidance

- Treat the current board UI and interactions as the working baseline. Make only the changes needed for the approved plan, such as static serving, authentication flow, or backend API integration.
- Preserve the existing five columns and their order; allow title edits only.
- Keep board operations compatible with the shared `BoardData` shape in `src/lib/kanban.ts` unless an approved API contract requires a narrowly scoped change.
- Keep credentials, database connection strings, and OpenRouter secrets out of browser code. Authentication and AI provider calls belong in FastAPI.
- Keep AI conversation history in active frontend session state only. Do not send it to database persistence endpoints.
- Add or update focused unit tests and Playwright coverage alongside behavior changes. Do not silently remove existing tests.
