import { expect, test, type Page } from "@playwright/test";
import { signIn } from "./helpers";

test.beforeEach(async ({ page }) => {
  await signIn(page);
});

// The AI is stubbed: the reply and board come from here, not from OpenRouter.
const stubChat = async (
  page: Page,
  reply: { message: string; addCard?: string; status?: number }
) => {
  await page.route("**/api/chat", async (route) => {
    if (reply.status) {
      await route.fulfill({ status: reply.status, json: { detail: reply.message } });
      return;
    }
    const board = await (await page.request.get("/api/board")).json();
    if (reply.addCard) {
      board.cards["card-stub"] = { id: "card-stub", title: reply.addCard, details: "" };
      board.columns[0].cardIds.push("card-stub");
    }
    await route.fulfill({ json: { message: reply.message, board } });
  });
};

const sendChat = async (page: Page, text: string) => {
  await page.getByRole("button", { name: "Open chat" }).click();
  await page.getByLabel("Message").fill(text);
  await page.getByRole("button", { name: "Send" }).click();
};

test("sends a message and shows the reply", async ({ page }) => {
  await stubChat(page, { message: "You have five columns." });

  await sendChat(page, "What columns do I have?");

  await expect(page.getByText("You have five columns.")).toBeVisible();
  await expect(page.getByText("What columns do I have?")).toBeVisible();
});

test("a card created by the AI appears without a reload", async ({ page }) => {
  await stubChat(page, { message: "Added.", addCard: "Written by the assistant" });

  await sendChat(page, "Add a card called Written by the assistant");

  await expect(page.getByTestId("column-col-backlog").getByText("Written by the assistant")).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(5);
});

test("a failed AI call shows an error and leaves the board unchanged", async ({ page }) => {
  await stubChat(page, { message: "OpenRouter returned HTTP 500", status: 502 });
  const before = await page.getByTestId("column-col-backlog").textContent();

  await sendChat(page, "Add a card");

  await expect(page.getByRole("alert").filter({ hasText: "OpenRouter returned HTTP 500" })).toBeVisible();
  await expect(page.getByLabel("Message")).toHaveValue("Add a card");
  await expect(page.getByTestId("column-col-backlog")).toHaveText(before);
});
