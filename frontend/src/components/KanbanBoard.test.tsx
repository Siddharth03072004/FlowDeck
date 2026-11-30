import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { KanbanBoard } from "@/components/KanbanBoard";
import { createCard, deleteCard, getBoard, renameColumn, updateCard } from "@/lib/boardApi";
import { initialData } from "@/lib/kanban";

vi.mock("@/lib/boardApi", () => ({
  createCard: vi.fn(),
  deleteCard: vi.fn(),
  getBoard: vi.fn(),
  moveBoardCard: vi.fn(),
  renameColumn: vi.fn(),
  updateCard: vi.fn(),
  sendChatMessage: vi.fn(),
}));

const copyBoard = () => structuredClone(initialData);

describe("KanbanBoard", () => {
  beforeEach(() => {
    vi.mocked(getBoard).mockResolvedValue(copyBoard());
    vi.mocked(createCard).mockImplementation(async (columnId, title, details) => {
      const board = copyBoard();
      const id = "card-created";
      board.cards[id] = { id, title, details };
      board.columns.find((column) => column.id === columnId)?.cardIds.push(id);
      return board;
    });
    vi.mocked(updateCard).mockImplementation(async (cardId, title, details) => {
      const board = copyBoard();
      board.cards[cardId] = { id: cardId, title, details };
      return board;
    });
    vi.mocked(deleteCard).mockResolvedValue(undefined);
    vi.mocked(renameColumn).mockImplementation(async (columnId, title) => {
      const board = copyBoard();
      const column = board.columns.find((item) => item.id === columnId);
      if (column) column.title = title;
      return board;
    });
  });

  it("loads the persisted five-column board", async () => {
    render(<KanbanBoard />);
    expect(await screen.findByRole("heading", { name: "FlowDeck" })).toBeInTheDocument();
    expect(screen.getAllByTestId(/column-/i)).toHaveLength(5);
    expect(getBoard).toHaveBeenCalledOnce();
  });

  it("commits a column rename through the API on blur", async () => {
    render(<KanbanBoard />);
    const column = await screen.findByTestId("column-col-backlog");
    const input = within(column).getByLabelText("Column title");
    await userEvent.clear(input);
    await userEvent.type(input, "New Name");
    await userEvent.tab();

    expect(await screen.findByDisplayValue("New Name")).toBeInTheDocument();
    expect(renameColumn).toHaveBeenCalledWith("col-backlog", "New Name");
  });

  it("creates and removes a card through the API", async () => {
    render(<KanbanBoard />);
    const column = await screen.findByTestId("column-col-backlog");
    await userEvent.click(within(column).getByRole("button", { name: /add a card/i }));
    await userEvent.type(within(column).getByPlaceholderText(/card title/i), "New card");
    await userEvent.type(within(column).getByPlaceholderText(/details/i), "Notes");
    await userEvent.click(within(column).getByRole("button", { name: /add card/i }));

    const createdCard = await screen.findByTestId("card-card-created");
    expect(createCard).toHaveBeenCalledWith("col-backlog", "New card", "Notes");
    await userEvent.click(within(createdCard).getByRole("button", { name: /delete new card/i }));
    expect(await screen.findByRole("heading", { name: "FlowDeck" })).toBeInTheDocument();
    expect(deleteCard).toHaveBeenCalledWith("card-created");
    expect(screen.queryByTestId("card-card-created")).not.toBeInTheDocument();
  });

  it("edits card title and details through the API", async () => {
    render(<KanbanBoard />);
    const card = await screen.findByTestId("card-card-1");
    await userEvent.click(within(card).getByRole("button", { name: "Edit Align roadmap themes" }));
    await userEvent.clear(within(card).getByRole("textbox", { name: "Card title" }));
    await userEvent.type(within(card).getByRole("textbox", { name: "Card title" }), "Plan roadmap");
    await userEvent.clear(within(card).getByRole("textbox", { name: "Card details" }));
    await userEvent.type(within(card).getByRole("textbox", { name: "Card details" }), "Agree on goals.");
    await userEvent.click(within(card).getByRole("button", { name: "Save changes" }));

    expect(await within(card).findByText("Plan roadmap")).toBeInTheDocument();
    expect(updateCard).toHaveBeenCalledWith("card-1", "Plan roadmap", "Agree on goals.");
  });

  it("shows a load error instead of displaying sample board data", async () => {
    vi.mocked(getBoard).mockRejectedValueOnce(new Error("Board unavailable"));
    render(<KanbanBoard />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Board unavailable");
    expect(screen.queryByTestId("column-col-backlog")).not.toBeInTheDocument();
  });
});
