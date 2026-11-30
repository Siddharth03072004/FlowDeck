import { render, screen } from "@testing-library/react";
import Home from "@/app/page";

describe("Home page", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("checks the session before rendering the board at the root route", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise(() => {})));

    render(<Home />);

    expect(screen.getByRole("status")).toHaveTextContent("Checking sign-in...");
    expect(screen.queryByTestId(/column-/i)).not.toBeInTheDocument();
  });
});
