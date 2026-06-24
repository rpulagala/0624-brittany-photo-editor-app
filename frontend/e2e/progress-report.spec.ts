import { expect, test } from "@playwright/test";

const CUSTOMER_ID = "11111111-1111-1111-1111-111111111111";

test("customer detail page renders Progress Report section with empty state and download control", async ({
  page,
}) => {
  await page.goto(`/customers/${CUSTOMER_ID}`);
  await expect(page.getByRole("heading", { name: "Progress Report" })).toBeVisible();
  await expect(page.getByText("No reports generated yet.")).toBeVisible();
  await expect(page.getByPlaceholder("Recommendations (optional)")).toBeVisible();
  await expect(page.getByRole("button", { name: "Download PDF Report" })).toBeVisible();
});

test("Progress Report section appears between Progress Timeline and Photos", async ({ page }) => {
  await page.goto(`/customers/${CUSTOMER_ID}`);
  const headings = await page.getByRole("heading").allTextContents();
  expect(headings.indexOf("Progress Timeline")).toBeLessThan(headings.indexOf("Progress Report"));
  expect(headings.indexOf("Progress Report")).toBeLessThan(headings.indexOf("Photos"));
});
