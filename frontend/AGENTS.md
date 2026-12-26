# Frontend (existing code)

Next.js 16 + React 19 + Tailwind CSS v4 demo of a single-board Kanban. Currently frontend-only: all state lives in React memory and resets on reload. Not yet configured for static export or Docker.

## Stack

- Next.js 16.1.6 (App Router), React 19.2.3, TypeScript (strict)
- Tailwind CSS v4 via `@tailwindcss/postcss`, fonts from `next/font/google` (Space Grotesk, Manrope)
- Drag and drop: `@dnd-kit/core`, `@dnd-kit/sortable`, `@dnd-kit/utilities`
- Tests: Vitest + jsdom + Testing Library (unit), Playwright (e2e)

## Layout

- `src/app/layout.tsx` - root layout, fonts, metadata ("Kanban Studio")
- `src/app/page.tsx` - renders `KanbanBoard` at `/`
- `src/app/globals.css` - Tailwind import, brand colour CSS variables, `.font-display`
- `src/components/KanbanBoard.tsx` - top-level client component. Owns board state (`useState<BoardData>`), the dnd-kit `DndContext`, and all handlers: drag end (move), rename column, add card, delete card. Renders the header and the five columns.
- `src/components/KanbanColumn.tsx` - droppable column with editable title input (`aria-label="Column title"`), card count, sortable list, empty-state text, and `NewCardForm`.
- `src/components/KanbanCard.tsx` - sortable card with title, details and a "Remove" button (`aria-label="Delete <title>"`).
- `src/components/KanbanCardPreview.tsx` - static card shown in the `DragOverlay` while dragging.
- `src/components/NewCardForm.tsx` - collapsed "Add a card" button that expands to title/details form. Empty title is ignored. Empty details become "No details yet." in the board handler.
- `src/lib/kanban.ts` - types (`Card`, `Column`, `BoardData`), `initialData` (5 columns, 8 cards), pure `moveCard(columns, activeId, overId)` for same-column reorder, cross-column move and drop-on-column, and `createId(prefix)`.
- `src/test/setup.ts` - imports `@testing-library/jest-dom`.
- `src/test/vitest.d.ts` - jest-dom type augmentation for Vitest.
- `tests/kanban.spec.ts` - Playwright e2e: board loads with 5 columns, add a card, drag card-1 to the Review column.
- `public/` - unused Next.js starter SVGs.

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
```

## Known gaps (to be addressed by PLAN.md)

- `next.config.ts` is empty; no `output: "export"` yet (Part 3).
- No login (Part 4), no persistence or API calls (Part 7).
- Starter SVGs in `public/` are unused.
- The "Remove" button text and its `aria-label` differ; tests query by the aria-label.
