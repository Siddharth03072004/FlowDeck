import { render, screen } from "@testing-library/react";
import { KanbanCardPreview } from "@/components/KanbanCardPreview";

describe("KanbanCardPreview", () => {
  it("shows the card title and details in the drag overlay", () => {
    render(
      <KanbanCardPreview
        card={{ id: "card-1", title: "Roadmap", details: "Plan the next release." }}
      />
    );

    expect(screen.getByRole("heading", { name: "Roadmap" })).toBeInTheDocument();
    expect(screen.getByText("Plan the next release.")).toBeInTheDocument();
  });
});
