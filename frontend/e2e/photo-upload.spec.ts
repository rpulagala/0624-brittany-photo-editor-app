import { expect, test } from "@playwright/test";

const CUSTOMER_ID = "11111111-1111-1111-1111-111111111111";
const API_BASE = "http://localhost:8000/api/v1";

// Auth and real cloud storage aren't wired up yet (see project-plan.md
// section 13), so this test mocks the backend/storage responses to verify
// the client only verifies the three-request sequence (presign -> PUT to
// storage -> confirm) is wired correctly, independent of those blockers.
// Real RBAC/validation/persistence behavior is covered by the backend's
// pytest suite (tests/test_photos.py) against a real Postgres database.
test("upload form runs presign -> PUT -> confirm in order and reports success", async ({ page }) => {
  const requestsSeen: string[] = [];

  await page.route(`${API_BASE}/customers/${CUSTOMER_ID}/photos/presign`, async (route) => {
    requestsSeen.push("presign");
    const body = route.request().postDataJSON();
    expect(body).toMatchObject({ category: "before", subtype: "front" });
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        upload_url: "http://localhost:8000/fake-storage-upload",
        storage_key: `customers/${CUSTOMER_ID}/before/fake.jpg`,
        expires_in: 300,
      }),
    });
  });

  await page.route("http://localhost:8000/fake-storage-upload", async (route) => {
    requestsSeen.push("storage-put");
    expect(route.request().method()).toBe("PUT");
    await route.fulfill({ status: 200, body: "" });
  });

  await page.route(`${API_BASE}/customers/${CUSTOMER_ID}/photos`, async (route) => {
    if (route.request().method() !== "POST") return route.fallback();
    requestsSeen.push("confirm");
    const body = route.request().postDataJSON();
    expect(body.storage_key).toBe(`customers/${CUSTOMER_ID}/before/fake.jpg`);
    await route.fulfill({
      status: 201,
      contentType: "application/json",
      body: JSON.stringify({
        id: "22222222-2222-2222-2222-222222222222",
        customer_id: CUSTOMER_ID,
        category: "before",
        subtype: "front",
        uploaded_by: "33333333-3333-3333-3333-333333333333",
        upload_date: new Date().toISOString(),
        notes: null,
        view_url: null,
      }),
    });
  });

  await page.goto(`/customers/${CUSTOMER_ID}`);

  await page.setInputFiles('input[type="file"]', {
    name: "front.jpg",
    mimeType: "image/jpeg",
    buffer: Buffer.from("fake-image-bytes"),
  });
  await page.getByRole("button", { name: "Upload Photo" }).click();

  await expect(page.getByText("Photo uploaded.")).toBeVisible();
  expect(requestsSeen).toEqual(["presign", "storage-put", "confirm"]);
});
