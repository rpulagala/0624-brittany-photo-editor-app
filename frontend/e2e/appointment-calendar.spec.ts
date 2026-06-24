import { expect, test } from "@playwright/test";

test("defaults to day view and shows day/week/month switcher", async ({ page }) => {
  await page.goto("/appointments");
  await expect(page).toHaveURL(/\/appointments$/);
  await expect(page.getByRole("link", { name: "day", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "week", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "month", exact: true })).toBeVisible();
});

test("switching to week view updates the URL and renders 7 day columns", async ({ page }) => {
  await page.goto("/appointments");
  await page.getByRole("link", { name: "week", exact: true }).click();
  await expect(page).toHaveURL(/view=week/);
  // Week view renders one weekday-labeled column per day of the week.
  await expect(page.getByText(/\d+ Sun/)).toBeVisible();
  await expect(page.getByText(/\d+ Sat/)).toBeVisible();
});

test("switching to month view shows the month/year label", async ({ page }) => {
  await page.goto("/appointments?view=month");
  const now = new Date();
  const label = now.toLocaleDateString(undefined, { month: "long", year: "numeric" });
  await expect(page.getByText(label)).toBeVisible();
});

test("Next/Prev navigation changes the date param", async ({ page }) => {
  await page.goto("/appointments?view=day&date=2026-06-15");
  await page.getByRole("link", { name: "Next ›" }).click();
  await expect(page).toHaveURL(/date=2026-06-16/);
  await page.getByRole("link", { name: "‹ Prev" }).click();
  await expect(page).toHaveURL(/date=2026-06-15/);
  await page.getByRole("link", { name: "‹ Prev" }).click();
  await expect(page).toHaveURL(/date=2026-06-14/);
});
