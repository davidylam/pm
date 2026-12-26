# Frontend (existing code)

Next.js 16 + React 19 + Tailwind CSS v4 demo of a single-board Kanban. Built as a static export (`output: "export"`) and served by the FastAPI backend at `/`. Board state is still in React memory and resets on reload (persistence arrives in Part 7).

## Stack

- Next.js 16.1.6 (App Router), React 19.2.3, TypeScript (strict)
- Tailwind CSS v4 via `@tailwindcss/postcss`, fonts from `next/font/google` (Space Grotesk, Manrope)
- Drag and drop: `@dnd-kit/core`, `@dnd-kit/sortable`, `@dnd-kit/utilities`
- Tests: Vitest + jsdom + Testing Library (unit), Playwright (e2e)

## Layout

- `next.config.ts` - `output: "export"`; `npm run build` writes `out/`, which the Docker build copies into the backend
- `src/app/layout.tsx` - root layout, fonts, metadata ("Kanban Studio")
- `src/app/page.tsx` - client page at `/`. Shows `LoginForm` when signed out, `KanbanBoard` when signed in. Renders nothing until the session is read, so the board never shows to signed-out users.
- `src/components/LoginForm.tsx` - username/password form with an inline error
- `src/lib/auth.ts` - fake sign-in (`user` / `password`, hardcoded). Session is kept in `sessionStorage` (cleared when the tab closes). `subscribe` lets the page re-render on login/logout. Replaced by a backend login in Part 6.
- `src/app/globals.css` - Tailwind import, brand colour CSS variables, `.font-display`
- `src/components/KanbanBoard.tsx` - top-level client component. Owns board state (`useState<BoardData>`), the dnd-kit `DndContext`, and all handlers: drag end (move), rename column, add card, delete card. Renders the header and the five columns.
- `src/components/KanbanColumn.tsx` - droppable column with editable title input (`aria-label="Column title"`), card count, sortable list, empty-state text, and `NewCardForm`.
- `src/components/KanbanCard.tsx` - sortable card with title, details and a "Remove" button (`aria-label="Delete <title>"`).
- `src/components/KanbanCardPreview.tsx` - static card shown in the `DragOverlay` while dragging.
- `src/components/NewCardForm.tsx` - collapsed "Add a card" button that expands to title/details form. Empty title is ignored. Empty details become "No details yet." in the board handler.
- `src/lib/kanban.ts` - types (`Card`, `Column`, `BoardData`), `initialData` (5 columns, 8 cards), pure `moveCard(columns, activeId, overId)` for same-column reorder, cross-column move and drop-on-column, and `createId(prefix)`.
- `src/test/setup.ts` - imports `@testing-library/jest-dom`.
- `src/test/vitest.d.ts` - jest-dom type augmentation for Vitest.
- `tests/kanban.spec.ts` - Playwright e2e: board loads with 5 columns, add a card, drag card-1 to the Review column (signs in first).
- `tests/login.spec.ts` - Playwright e2e for sign-in, wrong password, reload, log out.
- `tests/helpers.ts` - `signIn(page)` helper for e2e tests.

## Data shape

```ts
BoardData = { columns: Column[]; cards: Record<string, Card> }
Column = { id, title, cardIds: string[] }
Card   = { id, title, details }
```

Fixed column IDs: `col-backlog`, `col-discovery`, `col-progress`, `col-review`, `col-done`. Column titles are editable; the columns themselves are fixed.

## Conventions

- Path alias `@/*` maps to `src/*`.
- Client components start with `"use client"`.
- Styling uses Tailwind utility classes plus CSS variables from `globals.css`. Brand colours: accent yellow `#ecad0a`, primary blue `#209dd7`, secondary purple `#753991`, navy `#032147`, gray `#888888`.
- Test IDs: `column-<id>`, `card-<id>`.

## Commands

```bash
npm install
npm run dev            # next dev on :3000
npm run build          # next build
npm run test:unit      # vitest run (src/**/*.test.ts(x))
npm run test:e2e       # playwright (starts dev server on 127.0.0.1:3000)
npm run lint

# e2e against the running Docker container (start it with scripts/start.*)
# Bash:       E2E_BASE_URL=http://localhost:8000 npx playwright test
# PowerShell: $env:E2E_BASE_URL="http://localhost:8000"; npx playwright test
```

## Known gaps (to be addressed by PLAN.md)

- No persistence or API calls (Part 7). Sign-in is fake and client-side only (Part 4).
- The "Remove" button text and its `aria-label` differ; tests query by the aria-label.
