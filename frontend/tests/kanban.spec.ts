import { expect, test } from "@playwright/test";
import { readFile, writeFile } from "node:fs/promises";
import { initialData } from "../src/lib/kanban";

test.beforeEach(async ({ page }) => {
  await page.route("**/api/auth/session", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ username: "user" }),
    })
  );
  const board = structuredClone(initialData);
  let generatedId = 0;
  await page.route("**/api/board**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const parts = url.pathname.split("/").filter(Boolean);
    const method = request.method();
    let status = 200;

    if (method === "GET" && url.pathname === "/api/board") {
      // Return the latest in-memory test board, as the backend does after reload.
    } else if (method === "POST" && url.pathname === "/api/board/cards") {
      const payload = request.postDataJSON() as { columnId: string; title: string; details: string };
      const id = `card-e2e-${++generatedId}`;
      board.cards[id] = { id, title: payload.title, details: payload.details };
      board.columns.find((column) => column.id === payload.columnId)?.cardIds.push(id);
      status = 201;
    } else if (method === "PATCH" && parts[2] === "cards" && parts[4] === "move") {
      const cardId = decodeURIComponent(parts[3]);
      const payload = request.postDataJSON() as { columnId: string; position: number };
      for (const column of board.columns) column.cardIds = column.cardIds.filter((id) => id !== cardId);
      const target = board.columns.find((column) => column.id === payload.columnId);
      target?.cardIds.splice(payload.position, 0, cardId);
    } else if (method === "POST" && parts[2] === "cards" && parts[4] === "move") {
      const cardId = decodeURIComponent(parts[3]);
      const payload = request.postDataJSON() as { columnId: string; position: number };
      for (const column of board.columns) column.cardIds = column.cardIds.filter((id) => id !== cardId);
      const target = board.columns.find((column) => column.id === payload.columnId);
      target?.cardIds.splice(payload.position, 0, cardId);
    } else if (method === "PATCH" && parts[2] === "cards") {
      const cardId = decodeURIComponent(parts[3]);
      Object.assign(board.cards[cardId], request.postDataJSON());
    } else if (method === "DELETE" && parts[2] === "cards") {
      const cardId = decodeURIComponent(parts[3]);
      delete board.cards[cardId];
      for (const column of board.columns) column.cardIds = column.cardIds.filter((id) => id !== cardId);
      status = 204;
    } else if (method === "PATCH" && parts[2] === "columns") {
      const columnId = decodeURIComponent(parts[3]);
      const payload = request.postDataJSON() as { title: string };
      const column = board.columns.find((item) => item.id === columnId);
      if (column) column.title = payload.title;
    } else {
      status = 404;
    }

    await route.fulfill({
      status,
      ...(status === 204 ? { body: "" } : { contentType: "application/json", body: JSON.stringify(board) }),
    });
  });
});

test("requires sign-in before showing the board", async ({ page }) => {
  await page.route("**/api/auth/session", (route) =>
    route.fulfill({ status: 401, contentType: "application/json", body: "{}" })
  );

  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Sign in to Kanban Studio" })).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(0);
});

test("logs in, survives refresh, and clears the session on logout", async ({ page }) => {
  let isAuthenticated = false;
  await page.route("**/api/auth/session", (route) =>
    route.fulfill({
      status: isAuthenticated ? 200 : 401,
      contentType: "application/json",
      body: JSON.stringify(isAuthenticated ? { username: "user" } : {}),
    })
  );
  await page.route("**/api/auth/login", async (route) => {
    const credentials = route.request().postDataJSON() as {
      username: string;
      password: string;
    };
    isAuthenticated = credentials.username === "user" && credentials.password === "password";
    await route.fulfill({
      status: isAuthenticated ? 200 : 401,
      contentType: "application/json",
      body: JSON.stringify(isAuthenticated ? { username: "user" } : {}),
    });
  });
  await page.route("**/api/auth/logout", async (route) => {
    isAuthenticated = false;
    await route.fulfill({ status: 204, body: "" });
  });

  await page.goto("/");
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByTestId("column-col-backlog")).toBeVisible();

  await page.reload();
  await expect(page.getByTestId("column-col-backlog")).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Sign in to Kanban Studio" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Sign in to Kanban Studio" })).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(0);
});

test("shows an error for incorrect credentials", async ({ page }) => {
  await page.route("**/api/auth/session", (route) =>
    route.fulfill({ status: 401, contentType: "application/json", body: "{}" })
  );
  await page.route("**/api/auth/login", (route) =>
    route.fulfill({ status: 401, contentType: "application/json", body: "{}" })
  );

  await page.goto("/");
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("wrong");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(
    page.locator('[role="alert"]').filter({ hasText: "Incorrect username or password." })
  ).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(0);
});

test("loads the kanban board", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).toBeVisible();
  for (const columnId of ["backlog", "discovery", "progress", "review", "done"]) {
    await expect(page.getByTestId(`column-col-${columnId}`)).toBeVisible();
  }
});

test("adds a card to a column", async ({ page }) => {
  await page.goto("/");
  const firstColumn = page.locator('[data-testid^="column-"]').first();
  await firstColumn.getByRole("button", { name: /add a card/i }).click();
  await firstColumn.getByPlaceholder("Card title").fill("Playwright card");
  await firstColumn.getByPlaceholder("Details").fill("Added via e2e.");
  await firstColumn.getByRole("button", { name: /add card/i }).click();
  await expect(firstColumn.getByText("Playwright card")).toBeVisible();
});

test("removes a card from a column", async ({ page }) => {
  await page.goto("/");
  const firstColumn = page.locator('[data-testid^="column-"]').first();
  const card = firstColumn.getByTestId("card-card-1");

  await card.getByRole("button", { name: "Delete Align roadmap themes" }).click();

  await expect(card).toHaveCount(0);
});

test("renames a column", async ({ page }) => {
  await page.goto("/");
  const firstColumn = page.locator('[data-testid^="column-"]').first();
  const title = firstColumn.getByRole("textbox", { name: "Column title" });

  await title.fill("Ready for planning");
  await title.press("Enter");

  await expect(title).toHaveValue("Ready for planning");
  await expect(page.getByText("Ready for planning", { exact: true })).toBeVisible();
});

test("edits a card", async ({ page }) => {
  await page.goto("/");
  const card = page.getByTestId("card-card-1");

  await card.getByRole("button", { name: "Edit Align roadmap themes" }).click();
  await card.getByRole("textbox", { name: "Card title" }).fill("Plan roadmap");
  await card
    .getByRole("textbox", { name: "Card details" })
    .fill("Agree on quarterly goals.");
  await card.getByRole("button", { name: "Save changes" }).click();

  await expect(card.getByText("Plan roadmap")).toBeVisible();
  await expect(card.getByText("Agree on quarterly goals.")).toBeVisible();
});

test("moves a card between columns", async ({ page }) => {
  await page.goto("/");
  const card = page.getByTestId("card-card-1");
  const targetColumn = page.getByTestId("column-col-review");
  const cardBox = await card.boundingBox();
  const columnBox = await targetColumn.boundingBox();
  if (!cardBox || !columnBox) {
    throw new Error("Unable to resolve drag coordinates.");
  }

  await page.mouse.move(
    cardBox.x + cardBox.width / 2,
    cardBox.y + cardBox.height / 2
  );
  await page.mouse.down();
  await page.mouse.move(
    columnBox.x + columnBox.width / 2,
    columnBox.y + 120,
    { steps: 12 }
  );
  await page.mouse.up();
  await expect(targetColumn.getByTestId("card-card-1")).toBeVisible();
});

test("board changes persist after refresh and expired sessions return to sign-in", async ({ page }) => {
  await page.goto("/");
  const backlog = page.getByTestId("column-col-backlog");
  const title = backlog.getByRole("textbox", { name: "Column title" });
  await title.fill("Prioritized");
  await title.press("Enter");
  await backlog.getByRole("button", { name: /add a card/i }).click();
  await backlog.getByPlaceholder("Card title").fill("Persisted card");
  await backlog.getByPlaceholder("Details").fill("Saved by the API");
  await backlog.getByRole("button", { name: /add card/i }).click();
  await expect(backlog.getByText("Persisted card")).toBeVisible();

  await page.reload();
  await expect(page.getByTestId("column-col-backlog").getByRole("textbox", { name: "Column title" })).toHaveValue("Prioritized");
  await expect(page.getByText("Persisted card")).toBeVisible();

  await page.route("**/api/board", (route) =>
    route.fulfill({ status: 401, contentType: "application/json", body: "{}" })
  );
  await page.reload();
  await expect(page.getByRole("heading", { name: "Sign in to Kanban Studio" })).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(0);
});

test("persists card and column changes through the live FastAPI backend", async ({ page }) => {
  test.skip(process.env.PM_REAL_API !== "1", "Requires the production container with its test database initialized.");
  await page.unrouteAll();
  await page.goto("/");
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: "Sign in" }).click();

  const backlog = page.getByTestId("column-col-backlog");
  await expect(backlog).toBeVisible();
  const title = backlog.getByRole("textbox", { name: "Column title" });
  await title.fill("Live API column");
  await title.press("Enter");

  const liveTitle = `Live API card ${Date.now()}`;
  const updatedTitle = `Updated ${liveTitle}`;
  await backlog.getByRole("button", { name: /add a card/i }).click();
  await backlog.getByPlaceholder("Card title").fill(liveTitle);
  await backlog.getByPlaceholder("Details").fill("Persisted in the test database.");
  await backlog.getByRole("button", { name: /add card/i }).click();
  const card = page.locator('[data-testid^="card-"]').filter({ hasText: liveTitle });
  await expect(card).toBeVisible();

  await card.getByRole("button", { name: `Edit ${liveTitle}` }).click();
  const editForm = page.getByRole("form", { name: `Edit ${liveTitle}` });
  await editForm.getByRole("textbox", { name: "Card title" }).fill(updatedTitle);
  await editForm.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText(updatedTitle)).toBeVisible();
  const editedCard = page.locator('[data-testid^="card-"]').filter({ hasText: updatedTitle });

  const target = page.getByTestId("column-col-review");
  const cardBox = await editedCard.boundingBox();
  const targetBox = await target.boundingBox();
  if (!cardBox || !targetBox) throw new Error("Unable to resolve live API drag coordinates.");
  await page.mouse.move(cardBox.x + cardBox.width / 2, cardBox.y + cardBox.height / 2);
  await page.mouse.down();
  await page.mouse.move(targetBox.x + targetBox.width / 2, targetBox.y + 120, { steps: 12 });
  await page.mouse.up();
  await expect(target.getByText(updatedTitle)).toBeVisible();

  const movedCard = target.locator('[data-testid^="card-"]').filter({ hasText: updatedTitle });
  await movedCard.getByRole("button", { name: `Delete ${updatedTitle}` }).click();
  await expect(page.getByText(updatedTitle)).toHaveCount(0);
  await page.reload();
  await expect(page.getByTestId("column-col-backlog").getByRole("textbox", { name: "Column title" })).toHaveValue("Live API column");
  await expect(page.getByText(updatedTitle)).toHaveCount(0);
});

test("live container preserves login across refresh and logout invalidates the session", async ({ page }) => {
  test.skip(process.env.PM_REAL_API !== "1", "Requires the production container with its test database initialized.");
  await page.unrouteAll();
  await page.goto("/");
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByTestId("column-col-backlog")).toBeVisible();

  await page.reload();
  await expect(page.getByTestId("column-col-backlog")).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Sign in to Kanban Studio" })).toBeVisible();

  await page.reload();
  await expect(page.getByRole("heading", { name: "Sign in to Kanban Studio" })).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(0);
});

test("prepares authenticated board state for a container restart check", async ({ page }) => {
  const statePath = process.env.PM_RESTART_STATE_FILE;
  const dataPath = process.env.PM_RESTART_DATA_FILE;
  test.skip(!statePath || !dataPath, "Set restart state paths when preparing a live container restart check.");
  await page.unrouteAll();
  await page.goto("/");
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: "Sign in" }).click();

  const column = page.getByTestId("column-col-review");
  const titleInput = column.getByRole("textbox", { name: "Column title" });
  const originalTitle = await titleInput.inputValue();
  const testColumnTitle = `Restart check ${Date.now()}`;
  const testCardTitle = `Restart persistence ${Date.now()}`;
  await titleInput.fill(testColumnTitle);
  await titleInput.press("Enter");
  const backlog = page.getByTestId("column-col-backlog");
  await backlog.getByRole("button", { name: /add a card/i }).click();
  await backlog.getByPlaceholder("Card title").fill(testCardTitle);
  await backlog.getByPlaceholder("Details").fill("Must remain after the app restarts.");
  await backlog.getByRole("button", { name: /add card/i }).click();
  await expect(backlog.getByText(testCardTitle)).toBeVisible();

  await page.context().storageState({ path: statePath! });
  await writeFile(dataPath!, JSON.stringify({ originalTitle, testColumnTitle, testCardTitle }));
});

test("verifies authenticated board state after a container restart", async ({ page, browser }) => {
  const statePath = process.env.PM_RESTART_STATE_FILE;
  const dataPath = process.env.PM_RESTART_DATA_FILE;
  test.skip(!statePath || !dataPath, "Set restart state paths after restarting the test container.");
  await page.unrouteAll();
  const state = JSON.parse(await readFile(dataPath!, "utf8")) as {
    originalTitle: string;
    testColumnTitle: string;
    testCardTitle: string;
  };
  const context = await browser.newContext({
    baseURL: process.env.PM_BASE_URL ?? "http://127.0.0.1:3000",
    storageState: statePath!,
  });
  const restartedPage = await context.newPage();
  try {
    await restartedPage.goto("/");
    await expect(restartedPage.getByTestId("column-col-backlog")).toBeVisible();
    await expect(restartedPage.getByTestId("column-col-review").getByRole("textbox", { name: "Column title" })).toHaveValue(state.testColumnTitle);
    await expect(restartedPage.getByText(state.testCardTitle)).toBeVisible();

    const backlog = restartedPage.getByTestId("column-col-backlog");
    const persistedCard = backlog.locator('[data-testid^="card-"]').filter({ hasText: state.testCardTitle });
    await persistedCard.getByRole("button", { name: `Delete ${state.testCardTitle}` }).click();
    const review = restartedPage.getByTestId("column-col-review");
    const titleInput = review.getByRole("textbox", { name: "Column title" });
    await titleInput.fill(state.originalTitle);
    await titleInput.press("Enter");
    await expect(titleInput).toHaveValue(state.originalTitle);
  } finally {
    await context.close();
  }
});

test("AI chat answers and preserves follow-up history in the active session", async ({ page }) => {
  const requests: Array<{ message: string; history: Array<{ role: string; content: string }> }> = [];
  await page.route("**/api/ai/chat", async (route) => {
    const payload = route.request().postDataJSON() as {
      message: string;
      history: Array<{ role: string; content: string }>;
    };
    requests.push(payload);
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        reply: requests.length === 1
          ? "The board has five columns."
          : "I used the earlier message as context.",
        operations: [],
        board: initialData,
      }),
    });
  });

  await page.goto("/");
  const chat = page.getByRole("complementary", { name: "AI chat" });
  await chat.getByRole("textbox", { name: "Message the AI assistant" }).fill("Summarize the board");
  await chat.getByRole("button", { name: "Send" }).click();
  await expect(chat.getByText("The board has five columns.")).toBeVisible();

  await chat.getByRole("textbox", { name: "Message the AI assistant" }).fill("Use that context");
  await chat.getByRole("button", { name: "Send" }).click();
  await expect(chat.getByText("I used the earlier message as context.")).toBeVisible();

  expect(requests[1].history).toEqual([
    { role: "user", content: "Summarize the board" },
    { role: "assistant", content: "The board has five columns." },
  ]);
});

test("AI chat applies returned board changes without reloading", async ({ page }) => {
  await page.route("**/api/ai/chat", async (route) => {
    const board = structuredClone(initialData);
    board.cards["card-ai"] = {
      id: "card-ai",
      title: "AI created card",
      details: "Created through chat.",
    };
    board.columns[0].cardIds.push("card-ai");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        reply: "Created the card.",
        operations: [
          {
            action: "create",
            columnId: "col-backlog",
            title: "AI created card",
            details: "Created through chat.",
          },
        ],
        board,
      }),
    });
  });

  await page.goto("/");
  const chat = page.getByRole("complementary", { name: "AI chat" });
  await chat.getByRole("textbox", { name: "Message the AI assistant" }).fill("Create a backlog card");
  await chat.getByRole("button", { name: "Send" }).click();

  await expect(chat.getByText("Created the card.")).toBeVisible();
  await expect(page.getByTestId("card-card-ai")).toBeVisible();
  await expect(page.getByText("Created through chat.")).toBeVisible();
});
