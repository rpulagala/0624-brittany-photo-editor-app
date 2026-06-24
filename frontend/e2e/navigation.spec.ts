import { expect, test } from "@playwright/test";

test("home page shows entry points to staff dashboard and customer portal", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Hair Restoration & Wig Business/i })).toBeVisible();
  await expect(page.getByRole("link", { name: "Staff Dashboard" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Customer Portal" })).toBeVisible();
});

test("clicking Staff Dashboard navigates to /dashboard", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Staff Dashboard" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
});

test("clicking Customer Portal navigates to /portal", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Customer Portal" }).click();
  await expect(page).toHaveURL(/\/portal$/);
  await expect(page.getByRole("heading", { name: "My Progress" })).toBeVisible();
});
