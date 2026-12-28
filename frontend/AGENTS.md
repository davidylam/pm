# Frontend

Next.js 16 + React 19 + Tailwind CSS v4 single-board Kanban. Built as a static export (`output: "export"`) and served by the FastAPI backend at `/`. All data comes from the backend API.

## Stack

- Next.js 16 (App Router), React 19, TypeScript (strict)
- Tailwind CSS v4, fonts from `next/font/google` (Space Grotesk, Manrope)
- Drag and drop: `@dnd-kit/core`, `@dnd-kit/sortable`, `@dnd-kit/utilities`
- Tests: Vitest + jsdom + Testing Library (unit), Playwright (e2e)

## Layout

- `next.config.ts` - production: `output: "export"`. `next dev`: rewrites `/api/*` to the backend on `127.0.0.1:8000`.
- `src/app/page.tsx` - client page. Shows `KanbanBoard`, or `LoginForm` when the board reports the user is signed out.
- `src/app/layout.tsx`, `src/app/globals.css` - root layout, fonts, brand colour variables
- `src/lib/api.ts` - typed wrappers for each backend route, including `sendChat`. `ApiError` carries the HTTP status.
- `src/lib/kanban.ts` - types (`Card`, `Column`, `BoardData`) and the pure `moveCard` function used for drag preview
- `src/components/KanbanBoard.tsx` - loads the board (`loading` / error / ready). Each change is applied on screen first, sent to the API, and replaced with the server's board on success. On failure it restores the previous board and shows the error. Add card waits for the server (it needs the server's ID). A 401 from any call calls `onSignedOut`.
- `src/components/KanbanColumn.tsx` - column title is saved on blur or Enter (not every keystroke)
- `src/components/KanbanCard.tsx` - card with Edit (inline title and details form) and Remove. Role is `group` (not dnd-kit's `button`), so the buttons are not nested in a button.
- `src/components/KanbanCardPreview.tsx` - card shown while dragging
- `src/components/ChatSidebar.tsx` - AI chat. Closed by default ("Open chat" button). Sends the last 20 messages as history. The reply's `board` replaces the board in `KanbanBoard`. Overlays the screen below `lg`, sits beside the board on desktop. Errors keep the draft so it can be sent again. A 401 calls `onSignedOut`.
- `src/components/NewCardForm.tsx` - "Add a card" form. Empty details are saved as "No details yet."
- `src/components/LoginForm.tsx` - sign-in form (`api.login`)
- `tests/helpers.ts` - `signIn(page)` for e2e tests
- `tests/kanban.spec.ts` - board e2e: load, add, drag, edit, delete, rename, each checked after reload
- `tests/login.spec.ts` - sign-in, wrong password, reload, log out
- `tests/chat.spec.ts` - chat with `/api/chat` stubbed via `page.route`: reply shown, AI-created card appears without reload, failed call shows error and leaves the board unchanged

## Data shape

Matches `docs/schema.json` (the backend's board document):

```ts
BoardData = { columns: Column[]; cards: Record<string, Card> }
Column = { id, title, cardIds: string[] }
Card   = { id, title, details }
```

## Conventions

- Path alias `@/*` maps to `src/*`.
- Client components start with `"use client"`.
- Brand colours: accent yellow `#ecad0a`, primary blue `#209dd7`, secondary purple `#753991`, navy `#032147`, gray `#888888`.
- Test IDs: `column-<id>`, `card-<id>`.

## Commands

```bash
npm install
npm run dev            # next dev on :3000; needs the backend on :8000
npm run build          # static export to out/
npm run test:unit      # vitest
npm run test:e2e       # builds, starts the backend on :3100 with a fresh DB, runs Playwright
npm run lint
```

E2e against an already-running server (for example the Docker container on port 8000):

```bash
# Bash:       E2E_BASE_URL=http://localhost:8000 npx playwright test
# PowerShell: $env:E2E_BASE_URL="http://localhost:8000"; npx playwright test
```

Running against the container changes its data, so reset it first if you want a clean board.

## Known gaps

- Only one board, one user. Sessions are in memory on the backend, so a backend restart signs everyone out.
- Two quick changes in a row can briefly show out-of-order server responses. Each response replaces the whole board.
- Chat history lives in the browser only. A reload clears the conversation (the board is kept).
