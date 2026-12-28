"use client";

import { useCallback, useEffect, useState } from "react";
import {
  DndContext,
  DragOverlay,
  PointerSensor,
  useSensor,
  useSensors,
  pointerWithin,
  rectIntersection,
  type CollisionDetection,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { KanbanColumn } from "@/components/KanbanColumn";
import { KanbanCardPreview } from "@/components/KanbanCardPreview";
import { ChatSidebar } from "@/components/ChatSidebar";
import * as api from "@/lib/api";
import { ApiError } from "@/lib/api";
import { moveCard, type BoardData, type Card } from "@/lib/kanban";

type KanbanBoardProps = {
  onSignedOut: () => void;
};

const DEFAULT_DETAILS = "No details yet.";

// Pick the drop target under the pointer. closestCorners compares the dragged
// card's corners instead, so a card could land in a neighbouring column.
const collisionDetection: CollisionDetection = (args) => {
  const underPointer = pointerWithin(args);
  return underPointer.length > 0 ? underPointer : rectIntersection(args);
};

export const KanbanBoard = ({ onSignedOut }: KanbanBoardProps) => {
  const [board, setBoard] = useState<BoardData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [activeCardId, setActiveCardId] = useState<string | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    })
  );

  const handleError = useCallback(
    (err: unknown) => {
      if (err instanceof ApiError && err.status === 401) {
        onSignedOut();
        return;
      }
      setError(err instanceof Error ? err.message : "Something went wrong.");
    },
    [onSignedOut]
  );

  useEffect(() => {
    api.getBoard().then(setBoard).catch(handleError);
  }, [handleError]);

  // Apply the change to the screen straight away, send it to the server, and
  // use the server's board when it answers. If the server fails, go back to
  // the board as it was before the change.
  const applyChange = async (
    change: (current: BoardData) => BoardData,
    send: () => Promise<BoardData>
  ) => {
    if (!board) {
      return;
    }
    const previous = board;
    setBoard(change(previous));
    setError(null);
    try {
      setBoard(await send());
    } catch (err) {
      setBoard(previous);
      handleError(err);
    }
  };

  const handleRename = (columnId: string, title: string) =>
    applyChange(
      (current) => ({
        ...current,
        columns: current.columns.map((column) =>
          column.id === columnId ? { ...column, title } : column
        ),
      }),
      () => api.renameColumn(columnId, title)
    );

  const handleAddCard = (columnId: string, title: string, details: string) =>
    // Not optimistic: the server creates the card and its ID.
    applyChange(
      (current) => current,
      () => api.createCard(columnId, title, details || DEFAULT_DETAILS)
    );

  const handleUpdateCard = (cardId: string, changes: { title: string; details: string }) =>
    applyChange(
      (current) => ({
        ...current,
        cards: { ...current.cards, [cardId]: { ...current.cards[cardId], ...changes } },
      }),
      () => api.updateCard(cardId, changes)
    );

  const handleDeleteCard = (cardId: string) =>
    applyChange(
      (current) => {
        const cards = { ...current.cards };
        delete cards[cardId];
        return {
          cards,
          columns: current.columns.map((column) => ({
            ...column,
            cardIds: column.cardIds.filter((id) => id !== cardId),
          })),
        };
      },
      () => api.deleteCard(cardId)
    );

  const handleDragStart = (event: DragStartEvent) => {
    setActiveCardId(event.active.id as string);
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    setActiveCardId(null);
    if (!board || !over || active.id === over.id) {
      return;
    }
    const cardId = active.id as string;
    const next = moveCard(board.columns, cardId, over.id as string);
    const target = next.find((column) => column.cardIds.includes(cardId));
    if (!target) {
      return;
    }
    const index = target.cardIds.indexOf(cardId);
    void applyChange(
      (current) => ({ ...current, columns: moveCard(current.columns, cardId, over.id as string) }),
      () => api.moveCard(cardId, target.id, index)
    );
  };

  const handleLogout = () => {
    api.logout().then(onSignedOut).catch(handleError);
  };

  if (!board) {
    return (
      <main className="mx-auto flex min-h-screen max-w-[1500px] items-center px-6">
        <p className="text-sm font-semibold text-[var(--gray-text)]">
          {error ?? "Loading board..."}
        </p>
      </main>
    );
  }

  const activeCard: Card | null = activeCardId ? board.cards[activeCardId] : null;

  return (
    <div className="flex min-h-screen">
      <div className="relative min-w-0 flex-1 overflow-hidden">
        <div className="pointer-events-none absolute left-0 top-0 h-[420px] w-[420px] -translate-x-1/3 -translate-y-1/3 rounded-full bg-[radial-gradient(circle,_rgba(32,157,215,0.25)_0%,_rgba(32,157,215,0.05)_55%,_transparent_70%)]" />
        <div className="pointer-events-none absolute bottom-0 right-0 h-[520px] w-[520px] translate-x-1/4 translate-y-1/4 rounded-full bg-[radial-gradient(circle,_rgba(117,57,145,0.18)_0%,_rgba(117,57,145,0.05)_55%,_transparent_75%)]" />

        <main className="relative mx-auto flex min-h-screen max-w-[1500px] flex-col gap-10 px-6 pb-16 pt-12">
          <header className="flex flex-col gap-6 rounded-[32px] border border-[var(--stroke)] bg-white/80 p-8 shadow-[var(--shadow)] backdrop-blur">
            <div className="flex flex-wrap items-start justify-between gap-6">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.35em] text-[var(--gray-text)]">
                  Single Board Kanban
                </p>
                <h1 className="mt-3 font-display text-4xl font-semibold text-[var(--navy-dark)]">
                  Kanban Studio
                </h1>
                <p className="mt-3 max-w-xl text-sm leading-6 text-[var(--gray-text)]">
                  Keep momentum visible. Rename columns, drag cards between stages,
                  and capture quick notes without getting buried in settings.
                </p>
              </div>
              <div className="rounded-2xl border border-[var(--stroke)] bg-[var(--surface)] px-5 py-4">
                <p className="text-xs font-semibold uppercase tracking-[0.25em] text-[var(--gray-text)]">
                  Focus
                </p>
                <p className="mt-2 text-lg font-semibold text-[var(--primary-blue)]">
                  One board. Five columns. Zero clutter.
                </p>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-full border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-wide text-[var(--gray-text)] transition hover:text-[var(--navy-dark)]"
              >
                Log out
              </button>
            </div>
            <div className="flex flex-wrap items-center gap-4">
              {board.columns.map((column) => (
                <div
                  key={column.id}
                  className="flex items-center gap-2 rounded-full border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-[var(--navy-dark)]"
                >
                  <span className="h-2 w-2 rounded-full bg-[var(--accent-yellow)]" />
                  {column.title}
                </div>
              ))}
            </div>
            {error && (
              <p role="alert" className="text-sm font-semibold text-[var(--secondary-purple)]">
                {error}
              </p>
            )}
          </header>

          <DndContext
            sensors={sensors}
            collisionDetection={collisionDetection}
            onDragStart={handleDragStart}
            onDragEnd={handleDragEnd}
          >
            <section className="grid gap-6 lg:grid-cols-5">
              {board.columns.map((column) => (
                <KanbanColumn
                  key={column.id}
                  column={column}
                  cards={column.cardIds.map((cardId) => board.cards[cardId])}
                  onRename={handleRename}
                  onAddCard={handleAddCard}
                  onUpdateCard={handleUpdateCard}
                  onDeleteCard={handleDeleteCard}
                />
              ))}
            </section>
            <DragOverlay>
              {activeCard ? (
                <div className="w-[260px]">
                  <KanbanCardPreview card={activeCard} />
                </div>
              ) : null}
            </DragOverlay>
          </DndContext>
        </main>
      </div>
      <ChatSidebar onBoardUpdated={setBoard} onSignedOut={onSignedOut} />
    </div>
  );
};
