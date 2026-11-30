import { BoardApiError, createCard, deleteCard, getBoard, moveBoardCard, renameColumn, sendChatMessage, updateCard } from "@/lib/boardApi";
import { initialData } from "@/lib/kanban";

describe("board API client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("loads BoardData using the same-origin session cookie", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => initialData });
    vi.stubGlobal("fetch", fetchMock);

    await expect(getBoard()).resolves.toEqual(initialData);
    expect(fetchMock).toHaveBeenCalledWith("/api/board", expect.objectContaining({ credentials: "same-origin" }));
  });

  it("sends the supported card and column mutation contracts", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => initialData });
    vi.stubGlobal("fetch", fetchMock);

    await createCard("col-backlog", "New", "Details");
    await updateCard("card/1", "Edited", "Notes");
    await moveBoardCard("card-1", "col-review", 2);
    await renameColumn("col-review", "Ready");
    fetchMock.mockResolvedValueOnce({ ok: true, status: 204 });
    await deleteCard("card-1");

    expect(fetchMock.mock.calls.map(([url, init]) => [url, init?.method, init?.body])).toEqual([
      ["/api/board/cards", "POST", JSON.stringify({ columnId: "col-backlog", title: "New", details: "Details" })],
      ["/api/board/cards/card%2F1", "PATCH", JSON.stringify({ title: "Edited", details: "Notes" })],
      ["/api/board/cards/card-1/move", "POST", JSON.stringify({ columnId: "col-review", position: 2 })],
      ["/api/board/columns/col-review", "PATCH", JSON.stringify({ title: "Ready" })],
      ["/api/board/cards/card-1", "DELETE", undefined],
    ]);
  });

  it("signals session expiry on unauthorized board access", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: false, status: 401 });
    const expired = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    window.addEventListener("pm:session-expired", expired);

    await expect(getBoard()).rejects.toBeInstanceOf(BoardApiError);
    expect(expired).toHaveBeenCalledOnce();
    window.removeEventListener("pm:session-expired", expired);
  });

  it("shows a clear failure when the service rejects a request", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 503 }));

    await expect(getBoard()).rejects.toThrow("The board request failed. Please try again.");
  });

  it("sends chat messages and history to the AI endpoint", async () => {
    const chatResponse = {
      reply: "Updated.",
      operations: [],
      board: initialData,
    };
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => chatResponse,
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      sendChatMessage("Summarize the board", [
        { role: "assistant", content: "The board is ready." },
      ]),
    ).resolves.toEqual(chatResponse);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/ai/chat",
      expect.objectContaining({
        credentials: "same-origin",
        method: "POST",
        body: JSON.stringify({
          message: "Summarize the board",
          history: [{ role: "assistant", content: "The board is ready." }],
        }),
      }),
    );
  });
});
