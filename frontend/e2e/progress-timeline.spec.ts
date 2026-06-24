import { expect, test } from "@playwright/test";

const CUSTOMER_ID = "11111111-1111-1111-1111-111111111111";

test("customer detail page renders Progress Timeline section with empty state", async ({ page }) => {
  await page.goto(`/customers/${CUSTOMER_ID}`);
  await expect(page.getByRole("heading", { name: "Progress Timeline" })).toBeVisible();
  await expect(page.getByText("No progress recorded yet.")).toBeVisible();
});

test("Progress Timeline appears before the Photos section", async ({ page }) => {
  await page.goto(`/customers/${CUSTOMER_ID}`);
  const headings = await page.getByRole("heading").allTextContents();
  expect(headings.indexOf("Progress Timeline")).toBeLessThan(headings.indexOf("Photos"));
});
