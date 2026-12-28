import type { BoardData } from "@/lib/kanban";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

const request = async <T>(method: string, path: string, body?: unknown): Promise<T> => {
  const response = await fetch(path, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new ApiError(response.status, data.detail ?? response.statusText);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
};

export const login = (username: string, password: string) =>
  request<{ username: string }>("POST", "/api/login", { username, password });

export const logout = () => request<void>("POST", "/api/logout");

export const getBoard = () => request<BoardData>("GET", "/api/board");

export const renameColumn = (columnId: string, title: string) =>
  request<BoardData>("PATCH", `/api/columns/${columnId}`, { title });

export const createCard = (columnId: string, title: string, details: string) =>
  request<BoardData>("POST", "/api/cards", { column_id: columnId, title, details });

export const updateCard = (cardId: string, changes: { title?: string; details?: string }) =>
  request<BoardData>("PATCH", `/api/cards/${cardId}`, changes);

export const deleteCard = (cardId: string) => request<BoardData>("DELETE", `/api/cards/${cardId}`);

export const moveCard = (cardId: string, columnId: string, index: number) =>
  request<BoardData>("POST", `/api/cards/${cardId}/move`, { column_id: columnId, index });

export type ChatMessage = { role: "user" | "assistant"; content: string };

// The server applies any board changes the AI proposed and returns the board.
export const sendChat = (message: string, history: ChatMessage[]) =>
  request<{ message: string; board: BoardData }>("POST", "/api/chat", { message, history });
