import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AuthGate } from "@/components/AuthGate";

vi.mock("@/components/KanbanBoard", () => ({
  KanbanBoard: () => <div data-testid="authenticated-board">Board</div>,
}));

describe("AuthGate", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("does not render the board without an authenticated session", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({ ok: false, status: 401 })
    );

    render(<AuthGate />);

    expect(await screen.findByRole("heading", { name: "Sign in to FlowDeck" })).toBeInTheDocument();
    expect(screen.queryByTestId("authenticated-board")).not.toBeInTheDocument();
  });

  it("shows the board after login and returns to sign-in after logout", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({ ok: false, status: 401 })
      .mockResolvedValueOnce({ ok: true, status: 200 })
      .mockResolvedValueOnce({ ok: true, status: 204 });
    vi.stubGlobal("fetch", fetchMock);

    render(<AuthGate />);
    const user = userEvent.setup();
    await screen.findByRole("heading", { name: "Sign in to FlowDeck" });
    await user.type(screen.getByLabelText("Username"), "user");
    await user.type(screen.getByLabelText("Password"), "password");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByTestId("authenticated-board")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Sign out" }));
    expect(await screen.findByRole("heading", { name: "Sign in to FlowDeck" })).toBeInTheDocument();
  });

  it("returns to sign-in and clears credentials after session expiry", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, status: 200 }));
    render(<AuthGate />);
    expect(await screen.findByTestId("authenticated-board")).toBeInTheDocument();

    act(() => window.dispatchEvent(new Event("pm:session-expired")));

    expect(await screen.findByRole("heading", { name: "Sign in to FlowDeck" })).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("Your session expired. Please sign in again.");
    expect(screen.getByLabelText("Username")).toHaveValue("");
    expect(screen.getByLabelText("Password")).toHaveValue("");
  });

  it("switches to sign-up and creates a new account", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({ ok: false, status: 401 })
      .mockResolvedValueOnce({ ok: true, status: 201 });
    vi.stubGlobal("fetch", fetchMock);

    render(<AuthGate />);
    const user = userEvent.setup();
    await screen.findByRole("heading", { name: "Sign in to FlowDeck" });
    await user.click(screen.getByRole("button", { name: "New to FlowDeck? Create an account" }));
    await screen.findByRole("heading", { name: "Create your FlowDeck account" });

    await user.type(screen.getByLabelText("Username"), "alice");
    await user.type(screen.getByLabelText("Password"), "strong-pass");
    await user.type(screen.getByLabelText("Confirm password"), "strong-pass");
    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByTestId("authenticated-board")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/auth/signup",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          username: "alice",
          password: "strong-pass",
          confirm_password: "strong-pass",
        }),
      })
    );
  });
});
