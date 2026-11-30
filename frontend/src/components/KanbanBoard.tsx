"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  DndContext,
  DragOverlay,
  PointerSensor,
  useSensor,
  useSensors,
  closestCorners,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { KanbanColumn } from "@/components/KanbanColumn";
import { KanbanCardPreview } from "@/components/KanbanCardPreview";
import { ChatSidebar } from "@/components/ChatSidebar";
import { moveCard, type BoardData } from "@/lib/kanban";
import {
  createCard,
  deleteCard,
  getBoard,
  moveBoardCard,
  renameColumn,
  updateCard,
} from "@/lib/boardApi";

export const KanbanBoard = () => {
  const [board, setBoard] = useState<BoardData | null>(null);
  const boardRef = useRef<BoardData | null>(null);
  const mutationQueue = useRef<Promise<void>>(Promise.resolve());
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");
  const [activeCardId, setActiveCardId] = useState<string | null>(null);

  const replaceBoard = (next: BoardData) => {
    boardRef.current = next;
    setBoard(next);
  };

  useEffect(() => {
    let isMounted = true;
    getBoard()
      .then((data) => {
        if (isMounted) replaceBoard(data);
      })
      .catch((reason: unknown) => {
        if (isMounted) setError(reason instanceof Error ? reason.message : "Unable to load the board.");
      });
    return () => {
      isMounted = false;
    };
  }, []);

  const runMutation = (operation: (current: BoardData) => Promise<BoardData | void>) => {
    const task = mutationQueue.current.then(async () => {
      const current = boardRef.current;
      if (!current) return;
      setIsSaving(true);
      setError("");
      try {
        const result = await operation(current);
        if (result) replaceBoard(result);
      } catch (reason) {
        setError(reason instanceof Error ? reason.message : "Unable to save the board.");
      } finally {
        setIsSaving(false);
      }
    });
    mutationQueue.current = task.catch(() => undefined);
    return task;
  };

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    })
  );

  const cardsById = useMemo(() => board?.cards ?? {}, [board?.cards]);

  const handleDragStart = (event: DragStartEvent) => {
    setActiveCardId(event.active.id as string);
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    setActiveCardId(null);

    if (!over || active.id === over.id) {
      return;
    }

    void runMutation((current) => {
      const movedColumns = moveCard(current.columns, active.id as string, over.id as string);
      const targetColumn = movedColumns.find((column) => column.cardIds.includes(active.id as string));
      if (!targetColumn) return Promise.resolve();
      const position = targetColumn.cardIds.indexOf(active.id as string);
      return moveBoardCard(active.id as string, targetColumn.id, position);
    });
  };

  const handleRenameColumn = (columnId: string, title: string) => {
    const trimmedTitle = title.trim();
    if (!trimmedTitle || boardRef.current?.columns.find((column) => column.id === columnId)?.title === trimmedTitle) return;
    void runMutation(() => renameColumn(columnId, trimmedTitle));
  };

  const handleAddCard = (columnId: string, title: string, details: string) => {
    void runMutation(() => createCard(columnId, title, details || "No details yet."));
  };

  const handleEditCard = (cardId: string, title: string, details: string) => {
    void runMutation(() => updateCard(cardId, title, details || "No details yet."));
  };

  const handleDeleteCard = (columnId: string, cardId: string) => {
    void runMutation(async (current) => {
      await deleteCard(cardId);
      return {
        ...current,
        cards: Object.fromEntries(Object.entries(current.cards).filter(([id]) => id !== cardId)),
        columns: current.columns.map((column) => column.id === columnId
          ? { ...column, cardIds: column.cardIds.filter((id) => id !== cardId) }
          : column),
      };
    });
  };

  const activeCard = activeCardId ? cardsById[activeCardId] : null;

  const handleChatResult = async (nextBoard: BoardData) => {
    const task = mutationQueue.current.then(() => {
      setIsSaving(true);
      replaceBoard(nextBoard);
      setIsSaving(false);
    });
    mutationQueue.current = task.catch(() => undefined);
    await task;
  };

  if (!board) {
    return (
      <main className="mx-auto flex min-h-[60vh] max-w-[1500px] items-center justify-center px-6">
        {error ? <p role="alert" className="text-sm text-red-700">{error}</p> : <p role="status" className="text-sm text-[var(--gray-text)]">Loading board...</p>}
      </main>
    );
  }

  return (
    <div className="relative overflow-hidden">
      <div className="pointer-events-none absolute left-0 top-0 h-[420px] w-[420px] -translate-x-1/3 -translate-y-1/3 rounded-full bg-[radial-gradient(circle,_rgba(32,157,215,0.25)_0%,_rgba(32,157,215,0.05)_55%,_transparent_70%)]" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-[520px] w-[520px] translate-x-1/4 translate-y-1/4 rounded-full bg-[radial-gradient(circle,_rgba(117,57,145,0.18)_0%,_rgba(117,57,145,0.05)_55%,_transparent_75%)]" />

      <main className="relative mx-auto flex min-h-screen max-w-[1500px] flex-col gap-10 px-6 pb-16 pt-12">
        <header className="flex flex-col gap-6 rounded-[32px] border border-[var(--stroke)] bg-white/80 p-8 shadow-[var(--shadow)] backdrop-blur">
          {(isSaving || error) && (
            <p role={error ? "alert" : "status"} className={error ? "text-sm text-red-700" : "text-sm text-[var(--gray-text)]"}>
              {error || "Saving changes..."}
            </p>
          )}
          <div className="flex flex-wrap items-start justify-between gap-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.35em] text-[var(--gray-text)]">
                Project Board
              </p>
              <h1 className="mt-3 font-display text-4xl font-semibold text-[var(--navy-dark)]">
                FlowDeck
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
        </header>

        <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_320px]">
          <DndContext
            sensors={sensors}
            collisionDetection={closestCorners}
            onDragStart={handleDragStart}
            onDragEnd={handleDragEnd}
          >
            <section className="grid min-w-0 gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
              {board.columns.map((column) => (
                <KanbanColumn
                  key={column.id}
                  column={column}
                  cards={column.cardIds.map((cardId) => board.cards[cardId])}
                  onRename={handleRenameColumn}
                  onEditCard={handleEditCard}
                  onAddCard={handleAddCard}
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
          <ChatSidebar onChatResult={handleChatResult} />
        </div>
      </main>
    </div>
  );
};
