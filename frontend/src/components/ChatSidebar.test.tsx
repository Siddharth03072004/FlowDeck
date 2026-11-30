import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ChatSidebar } from "@/components/ChatSidebar";
import { sendChatMessage } from "@/lib/boardApi";
import { initialData } from "@/lib/kanban";

vi.mock("@/lib/boardApi", () => ({
  sendChatMessage: vi.fn(),
}));

describe("ChatSidebar", () => {
  beforeEach(() => {
    vi.mocked(sendChatMessage).mockResolvedValue({
      reply: "Board summarized.",
      operations: [],
      board: initialData,
    });
  });

  it("sends a message and renders the assistant reply", async () => {
    const onChatResult = vi.fn().mockResolvedValue(undefined);
    render(<ChatSidebar onChatResult={onChatResult} />);

    await userEvent.type(
      screen.getByRole("textbox", { name: "Message the AI assistant" }),
      "Summarize the board",
    );
    await userEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await screen.findByText("Board summarized.")).toBeInTheDocument();
    expect(sendChatMessage).toHaveBeenCalledWith(
      "Summarize the board",
      [],
    );
    expect(onChatResult).toHaveBeenCalledWith(initialData);
  });

  it("includes prior active-session messages in follow-up requests", async () => {
    render(<ChatSidebar onChatResult={vi.fn().mockResolvedValue(undefined)} />);
    const textbox = screen.getByRole("textbox", { name: "Message the AI assistant" });

    await userEvent.type(textbox, "First question");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));
    await screen.findByText("Board summarized.");

    await userEvent.type(textbox, "Follow up");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(sendChatMessage).toHaveBeenLastCalledWith(
      "Follow up",
      [
        { role: "user", content: "First question" },
        { role: "assistant", content: "Board summarized." },
      ],
    );
  });

  it("shows a provider failure without losing the message input", async () => {
    vi.mocked(sendChatMessage).mockRejectedValueOnce(
      new Error("Unable to reach the board service."),
    );
    render(<ChatSidebar onChatResult={vi.fn()} />);

    await userEvent.type(
      screen.getByRole("textbox", { name: "Message the AI assistant" }),
      "Try again",
    );
    await userEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Unable to reach the board service.",
    );
    expect(screen.getByRole("textbox", { name: "Message the AI assistant" })).toHaveValue(
      "Try again",
    );
  });
});
