import { expect, test } from "@playwright/test";

const CUSTOMER_ID = "11111111-1111-1111-1111-111111111111";

test("customer detail page renders Consultation Notes section with empty state and form", async ({
  page,
}) => {
  await page.goto(`/customers/${CUSTOMER_ID}`);
  await expect(page.getByRole("heading", { name: "Consultation Notes" })).toBeVisible();
  await expect(page.getByText("No consultation notes yet.")).toBeVisible();
  await expect(page.getByPlaceholder("Add a consultation note…")).toBeVisible();
  await expect(page.getByRole("button", { name: "Add Note" })).toBeVisible();
});

test("Consultation Notes appears before Progress Timeline", async ({ page }) => {
  await page.goto(`/customers/${CUSTOMER_ID}`);
  const headings = await page.getByRole("heading").allTextContents();
  expect(headings.indexOf("Consultation Notes")).toBeLessThan(headings.indexOf("Progress Timeline"));
});
