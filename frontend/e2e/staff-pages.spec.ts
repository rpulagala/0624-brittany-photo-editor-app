import { expect, test } from "@playwright/test";

test("dashboard page renders metric cards with no-data fallback", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
  await expect(page.getByText("New Leads")).toBeVisible();
  await expect(page.getByText("Active Customers")).toBeVisible();
  await expect(page.getByText("Appointments Scheduled")).toBeVisible();
  await expect(page.getByText("No Show Rate")).toBeVisible();
  await expect(page.getByText("Revenue Metrics")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Customers Needing Attention" })).toBeVisible();
});

test("customers page renders table with empty state", async ({ page }) => {
  await page.goto("/customers");
  await expect(page.getByRole("heading", { name: "Customers" })).toBeVisible();
  await expect(page.getByRole("columnheader", { name: "Name" })).toBeVisible();
  await expect(page.getByRole("columnheader", { name: "Status" })).toBeVisible();
  await expect(page.getByText("No customers yet.")).toBeVisible();
});

test("appointments page renders calendar with empty state", async ({ page }) => {
  await page.goto("/appointments");
  await expect(page.getByRole("heading", { name: "Appointments" })).toBeVisible();
  await expect(page.getByText("No appointments scheduled.")).toBeVisible();
});
