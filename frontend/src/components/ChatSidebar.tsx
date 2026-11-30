"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import type { BoardData } from "@/lib/kanban";
import {
  sendChatMessage,
  type ChatHistoryMessage,
  type ChatResponse,
} from "@/lib/boardApi";

type ChatSidebarProps = {
  onChatResult: (board: BoardData) => Promise<void>;
};

export const ChatSidebar = ({ onChatResult }: ChatSidebarProps) => {
  const [messages, setMessages] = useState<ChatHistoryMessage[]>([]);
  const [message, setMessage] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (typeof messagesEndRef.current?.scrollIntoView === "function") {
      messagesEndRef.current.scrollIntoView({ block: "nearest" });
    }
  }, [messages, isSending]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmedMessage = message.trim();
    if (!trimmedMessage || isSending) return;

    setError("");
    setIsSending(true);
    try {
      const response: ChatResponse = await sendChatMessage(trimmedMessage, messages);
      await onChatResult(response.board);
      setMessages((current) => [
        ...current,
        { role: "user", content: trimmedMessage },
        { role: "assistant", content: response.reply },
      ]);
      setMessage("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to send the message.");
    } finally {
      setIsSending(false);
    }
  };

  return (
    <aside
      aria-label="AI chat"
      className="flex max-h-[720px] min-h-[420px] flex-col rounded-[24px] border border-[var(--stroke)] bg-white/90 shadow-[var(--shadow)] backdrop-blur"
    >
      <div className="border-b border-[var(--stroke)] px-5 py-4">
        <p className="text-xs font-semibold uppercase tracking-[0.25em] text-[var(--gray-text)]">
          AI assistant
        </p>
        <h2 className="mt-1 text-lg font-semibold text-[var(--navy-dark)]">
          Board chat
        </h2>
      </div>

      <div
        aria-live="polite"
        className="flex-1 space-y-3 overflow-y-auto px-4 py-4"
        role="log"
      >
        {messages.length === 0 && (
          <p className="rounded-2xl bg-[var(--surface)] px-4 py-3 text-sm text-[var(--gray-text)]">
            Ask for a summary or ask me to create, edit, or move a card.
          </p>
        )}
        {messages.map((item, index) => (
          <div
            className={
              item.role === "user"
                ? "ml-8 rounded-2xl rounded-br-sm bg-[var(--primary-blue)] px-4 py-3 text-sm text-white"
                : "mr-8 rounded-2xl rounded-bl-sm bg-[var(--surface)] px-4 py-3 text-sm text-[var(--navy-dark)]"
            }
            key={`${item.role}-${index}`}
          >
            {item.content}
          </div>
        ))}
        {isSending && (
          <p role="status" className="mr-8 text-sm text-[var(--gray-text)]">
            Thinking...
          </p>
        )}
        <div ref={messagesEndRef} />
      </div>

      {error && (
        <p role="alert" className="px-4 pb-2 text-sm text-red-700">
          {error}
        </p>
      )}

      <form className="border-t border-[var(--stroke)] p-4" onSubmit={handleSubmit}>
        <label className="sr-only" htmlFor="ai-chat-message">
          Message the AI assistant
        </label>
        <textarea
          id="ai-chat-message"
          className="min-h-24 w-full resize-none rounded-2xl border border-[var(--stroke)] px-4 py-3 text-sm outline-none focus:border-[var(--primary-blue)]"
          maxLength={4000}
          onChange={(event) => setMessage(event.target.value)}
          placeholder="Ask about or update the board..."
          value={message}
        />
        <button
          type="submit"
          disabled={isSending || !message.trim()}
          className="mt-3 w-full rounded-full bg-[var(--secondary-purple)] px-5 py-3 text-sm font-semibold text-white transition hover:opacity-90 disabled:cursor-wait disabled:opacity-60"
        >
          {isSending ? "Sending..." : "Send"}
        </button>
      </form>
    </aside>
  );
};
