import type { BoardData } from "@/lib/kanban";

export type ChatHistoryMessage = {
  role: "user" | "assistant";
  content: string;
};

export type ChatOperation =
  | { action: "create"; columnId: string; title: string; details?: string }
  | { action: "edit"; cardId: string; title?: string; details?: string }
  | { action: "move"; cardId: string; columnId: string; position?: number };

export type ChatResponse = {
  reply: string;
  operations: ChatOperation[];
  board: BoardData;
};

export class BoardApiError extends Error {
  constructor(message: string, public readonly status?: number) {
    super(message);
    this.name = "BoardApiError";
  }
}

const request = async <T>(path: string, init?: RequestInit): Promise<T> => {
  let response: Response;
  try {
    response = await fetch(path, {
      ...init,
      credentials: "same-origin",
      headers: {
        ...(init?.body ? { "Content-Type": "application/json" } : {}),
        ...init?.headers,
      },
    });
  } catch {
    throw new BoardApiError("Unable to reach the board service.");
  }

  if (response.status === 401) {
    if (typeof window !== "undefined") {
      window.dispatchEvent(new Event("pm:session-expired"));
    }
    throw new BoardApiError("Your session has expired. Please sign in again.", 401);
  }
  if (!response.ok) {
    throw new BoardApiError("The board request failed. Please try again.", response.status);
  }
  if (response.status === 204) return undefined as T;

  try {
    return (await response.json()) as T;
  } catch {
    throw new BoardApiError("The board service returned an invalid response.", response.status);
  }
};

export const getBoard = () => request<BoardData>("/api/board");

export const createCard = (columnId: string, title: string, details: string) =>
  request<BoardData>("/api/board/cards", {
    method: "POST",
    body: JSON.stringify({ columnId, title, details }),
  });

export const updateCard = (cardId: string, title: string, details: string) =>
  request<BoardData>(`/api/board/cards/${encodeURIComponent(cardId)}`, {
    method: "PATCH",
    body: JSON.stringify({ title, details }),
  });

export const moveBoardCard = (cardId: string, columnId: string, position: number) =>
  request<BoardData>(`/api/board/cards/${encodeURIComponent(cardId)}/move`, {
    method: "POST",
    body: JSON.stringify({ columnId, position }),
  });

export const deleteCard = (cardId: string) =>
  request<void>(`/api/board/cards/${encodeURIComponent(cardId)}`, { method: "DELETE" });

export const renameColumn = (columnId: string, title: string) =>
  request<BoardData>(`/api/board/columns/${encodeURIComponent(columnId)}`, {
    method: "PATCH",
    body: JSON.stringify({ title }),
  });

export const sendChatMessage = (message: string, history: ChatHistoryMessage[]) =>
  request<ChatResponse>("/api/ai/chat", {
    method: "POST",
    body: JSON.stringify({ message, history }),
  });
