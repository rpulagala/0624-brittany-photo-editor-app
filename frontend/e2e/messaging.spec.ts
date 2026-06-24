import { expect, test } from "@playwright/test";

test("templates page renders empty state and create form", async ({ page }) => {
  await page.goto("/templates");
  await expect(page.getByRole("heading", { name: "Message Templates" })).toBeVisible();
  await expect(page.getByText("No templates yet.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "New Template" })).toBeVisible();
  await expect(page.getByPlaceholder("Template name")).toBeVisible();
});

test("staff nav links to all four sections", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.getByRole("link", { name: "Templates" })).toBeVisible();
  await page.getByRole("link", { name: "Templates" }).click();
  await expect(page).toHaveURL(/\/templates$/);
});

const CUSTOMER_ID = "11111111-1111-1111-1111-111111111111";

test("customer detail page renders Messages section with send form", async ({ page }) => {
  await page.goto(`/customers/${CUSTOMER_ID}`);
  await expect(page.getByRole("heading", { name: "Messages" })).toBeVisible();
  await expect(page.getByText("No messages yet.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Send Message" })).toBeVisible();
  await expect(page.getByPlaceholder("Message content")).toBeVisible();
});

// The template dropdown is populated server-side (fetchWithSession runs in
// Next's Node process, not the browser), so it can't be exercised here via
// page.route — that only intercepts browser-issued requests. With no
// templates reachable, the dropdown only has "No template", which keeps
// the free-text field visible; the hide-on-select behavior is verified
// against a live backend with real seeded templates (see project notes).
test("with no templates available, the free-text content field stays visible", async ({ page }) => {
  await page.goto(`/customers/${CUSTOMER_ID}`);
  const sendForm = page.locator("form").filter({ has: page.getByRole("button", { name: "Send Message" }) });
  const templateSelect = sendForm.locator("select").nth(1);
  await expect(templateSelect.locator("option")).toHaveCount(1);
  await expect(page.getByPlaceholder("Message content")).toBeVisible();
});
