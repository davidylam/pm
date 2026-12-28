"use client";

import { useState, type FormEvent } from "react";
import * as api from "@/lib/api";
import { ApiError, type ChatMessage } from "@/lib/api";
import type { BoardData } from "@/lib/kanban";

export const HISTORY_LIMIT = 20;
export const MESSAGE_LIMIT = 2000;

// The most recent messages, sent with each request so the AI has the conversation.
export const recentHistory = (messages: ChatMessage[], limit = HISTORY_LIMIT) =>
  messages.slice(-limit);

type ChatSidebarProps = {
  onBoardUpdated: (board: BoardData) => void;
  onSignedOut: () => void;
};

export const ChatSidebar = ({ onBoardUpdated, onSignedOut }: ChatSidebarProps) => {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // The message stays in the box if the call fails, so it can be sent again.
  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const text = draft.trim();
    if (!text || sending) {
      return;
    }
    setSending(true);
    setError(null);
    try {
      const reply = await api.sendChat(text, recentHistory(messages));
      setMessages((current) => [
        ...current,
        { role: "user", content: text },
        { role: "assistant", content: reply.message },
      ]);
      setDraft("");
      onBoardUpdated(reply.board);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onSignedOut();
        return;
      }
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setSending(false);
    }
  };

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="fixed bottom-6 right-6 z-30 rounded-full bg-[var(--primary-blue)] px-5 py-3 text-xs font-semibold uppercase tracking-wide text-white shadow-[var(--shadow)]"
      >
        Open chat
      </button>
    );
  }

  return (
    <aside
      aria-label="AI chat"
      className="fixed inset-y-0 right-0 z-30 flex w-full max-w-sm flex-col border-l border-[var(--stroke)] bg-white shadow-[var(--shadow)] lg:static lg:z-auto lg:w-96 lg:max-w-none lg:shrink-0"
    >
      <header className="flex items-center justify-between border-b border-[var(--stroke)] px-5 py-4">
        <h2 className="font-display text-lg font-semibold text-[var(--navy-dark)]">AI assistant</h2>
        <button
          type="button"
          onClick={() => setOpen(false)}
          className="rounded-full border border-[var(--stroke)] px-3 py-1 text-xs font-semibold uppercase tracking-wide text-[var(--gray-text)] transition hover:text-[var(--navy-dark)]"
        >
          Close
        </button>
      </header>

      <div className="flex flex-1 flex-col gap-4 overflow-y-auto px-5 py-4" aria-live="polite">
        {messages.length === 0 && (
          <p className="text-sm text-[var(--gray-text)]">
            Ask about your board, or ask me to add, edit or move cards.
          </p>
        )}
        {messages.map((message, index) => (
          <div key={index} className="flex flex-col gap-1">
            <p className="text-xs font-semibold uppercase tracking-wide text-[var(--gray-text)]">
              {message.role === "user" ? "You" : "Assistant"}
            </p>
            <p className="whitespace-pre-wrap break-words text-sm leading-6 text-[var(--navy-dark)]">
              {message.content}
            </p>
          </div>
        ))}
        {sending && <p className="text-sm font-semibold text-[var(--gray-text)]">Thinking...</p>}
      </div>

      {error && (
        <p role="alert" className="px-5 pb-2 text-sm font-semibold text-[var(--secondary-purple)]">
          {error}
        </p>
      )}

      <form onSubmit={handleSubmit} className="flex gap-2 border-t border-[var(--stroke)] p-4">
        <label htmlFor="chat-input" className="sr-only">
          Message
        </label>
        <input
          id="chat-input"
          type="text"
          value={draft}
          maxLength={MESSAGE_LIMIT}
          disabled={sending}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Ask or request a change"
          className="min-w-0 flex-1 rounded-full border border-[var(--stroke)] bg-[var(--surface)] px-4 py-2 text-sm text-[var(--navy-dark)] outline-none focus:border-[var(--primary-blue)] disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={sending || draft.trim() === ""}
          className="rounded-full bg-[var(--secondary-purple)] px-4 py-2 text-xs font-semibold uppercase tracking-wide text-white transition disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </aside>
  );
};
