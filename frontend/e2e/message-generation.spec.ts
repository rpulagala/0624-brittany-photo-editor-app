import { expect, test } from "@playwright/test";

const CUSTOMER_ID = "11111111-1111-1111-1111-111111111111";

test("Generate with AI control is visible for SMS/email but hidden for WhatsApp", async ({ page }) => {
  await page.goto(`/customers/${CUSTOMER_ID}`);
  const sendForm = page.locator("form").filter({ has: page.getByRole("button", { name: "Send Message" }) });

  await expect(sendForm.getByRole("button", { name: "✨ Generate with AI" })).toBeVisible();

  await sendForm.locator("select").first().selectOption("whatsapp");
  await expect(sendForm.getByRole("button", { name: "✨ Generate with AI" })).toHaveCount(0);
});

test("clicking Generate with AI against unconfigured backend shows a clear message", async ({
  page,
}) => {
  await page.goto(`/customers/${CUSTOMER_ID}`);
  const sendForm = page.locator("form").filter({ has: page.getByRole("button", { name: "Send Message" }) });

  await sendForm.getByRole("button", { name: "✨ Generate with AI" }).click();
  // No backend is running in this Playwright environment, so this exercises
  // the network-failure branch (not the 503 branch specifically) — both are
  // covered: the unreachable-backend case here, and the live 503 behavior
  // verified separately against a running backend with no Anthropic key.
  await expect(page.getByText(/Failed to generate draft\.|AI assistant isn't configured yet\./)).toBeVisible();
});
