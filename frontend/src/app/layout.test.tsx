import React, { type ReactElement } from "react";
import { vi } from "vitest";

vi.mock("next/font/google", () => ({
  Manrope: ({ variable }: { variable: string }) => ({ variable }),
  Space_Grotesk: ({ variable }: { variable: string }) => ({ variable }),
}));

import RootLayout from "@/app/layout";

describe("RootLayout", () => {
  it("sets the document language and font variables", () => {
    const child = <main>Board</main>;
    const tree = RootLayout({ children: child }) as ReactElement;
    const body = tree.props.children as ReactElement<{
      className: string;
      children: React.ReactNode;
    }>;

    expect(tree.type).toBe("html");
    expect(tree.props.lang).toBe("en");
    expect(body.type).toBe("body");
    expect(body.props.className).toContain("--font-display");
    expect(body.props.className).toContain("--font-body");
    expect(body.props.children).toBe(child);
  });
});
