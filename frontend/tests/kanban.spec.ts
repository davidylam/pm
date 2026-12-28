import { expect, test, type Page } from "@playwright/test";
import { signIn } from "./helpers";

test.beforeEach(async ({ page }) => {
  await signIn(page);
});

const columnFor = (page: Page, columnId: string) => page.getByTestId(`column-${columnId}`);

const dragCard = async (page: Page, cardTestId: string, targetTestId: string) => {
  const card = page.getByTestId(cardTestId);
  const targetColumn = page.getByTestId(targetTestId);
  const cardBox = await card.boundingBox();
  const columnBox = await targetColumn.boundingBox();
  if (!cardBox || !columnBox) {
    throw new Error("Unable to resolve drag coordinates.");
  }
  await page.mouse.move(cardBox.x + cardBox.width / 2, cardBox.y + cardBox.height / 2);
  await page.mouse.down();
  await page.mouse.move(columnBox.x + columnBox.width / 2, columnBox.y + 120, { steps: 12 });
  await page.mouse.up();
};

test("loads the kanban board", async ({ page }) => {
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(5);
  await expect(page.getByTestId("card-card-1")).toBeVisible();
});

test("adds a card and keeps it after reload", async ({ page }) => {
  const firstColumn = columnFor(page, "col-backlog");
  await firstColumn.getByRole("button", { name: /add a card/i }).click();
  await firstColumn.getByPlaceholder("Card title").fill("Persisted card");
  await firstColumn.getByPlaceholder("Details").fill("Added via e2e.");
  await firstColumn.getByRole("button", { name: /add card/i }).click();
  await expect(firstColumn.getByText("Persisted card")).toBeVisible();

  await page.reload();
  await expect(columnFor(page, "col-backlog").getByText("Persisted card")).toBeVisible();
});

test("moves a card between columns and keeps it after reload", async ({ page }) => {
  await dragCard(page, "card-card-1", "column-col-review");
  await expect(columnFor(page, "col-review").getByTestId("card-card-1")).toBeVisible();

  await page.reload();
  await expect(columnFor(page, "col-review").getByTestId("card-card-1")).toBeVisible();
});

// The pointer decides the column, even when the dragged card overlaps a neighbour.
test("drops a card into the column under the pointer", async ({ page }) => {
  const target = await page.getByTestId("column-col-review").boundingBox();
  const card = await page.getByTestId("card-card-3").boundingBox();
  if (!target || !card) {
    throw new Error("Unable to resolve drag coordinates.");
  }
  await page.mouse.move(card.x + card.width / 2, card.y + card.height / 2);
  await page.mouse.down();
  await page.mouse.move(target.x + target.width / 2, target.y + target.height / 2, { steps: 15 });
  await page.mouse.up();
  await expect(columnFor(page, "col-review").getByTestId("card-card-3")).toBeVisible();
});

test("edits a card and keeps the changes after reload", async ({ page }) => {
  const card = page.getByTestId("card-card-2");
  await card.getByRole("button", { name: /edit gather customer signals/i }).click();
  await card.getByLabel("Card title").fill("Edited signals");
  await card.getByLabel("Card details").fill("Edited details.");
  await card.getByRole("button", { name: "Save" }).click();
  await expect(page.getByTestId("card-card-2").getByText("Edited signals")).toBeVisible();

  await page.reload();
  await expect(page.getByTestId("card-card-2").getByText("Edited signals")).toBeVisible();
  await expect(page.getByTestId("card-card-2").getByText("Edited details.")).toBeVisible();
});

test("deletes a card and it stays deleted after reload", async ({ page }) => {
  await page.getByRole("button", { name: "Delete Close onboarding sprint" }).click();
  await expect(page.getByTestId("card-card-8")).toHaveCount(0);

  await page.reload();
  await expect(page.getByTestId("card-card-8")).toHaveCount(0);
});

test("renames a column and keeps the name after reload", async ({ page }) => {
  const title = columnFor(page, "col-discovery").getByLabel("Column title");
  await title.fill("Research");
  await title.press("Enter");
  await expect(page.getByText("Research", { exact: true }).first()).toBeVisible();

  await page.reload();
  await expect(columnFor(page, "col-discovery").getByLabel("Column title")).toHaveValue("Research");
});
