import { test, expect } from "@playwright/test";

const JOB_ID = "44444444-4444-4444-4444-444444444444";

test("login and upload a file for summarization from the Upload tab", async ({ page }) => {
  await page.route("**/api/auth/login", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: { "set-cookie": "vs_session=fake-session-token; Path=/; HttpOnly" },
      body: JSON.stringify({ ok: true }),
    });
  });

  await page.route("**/api/summaries/upload", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: JOB_ID,
        type: "upload_summary",
        status: "queued",
        progress: 0,
        message: null,
        error_message: null,
      }),
    });
  });

  await page.route(`**/api/jobs/${JOB_ID}`, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: JOB_ID,
        type: "upload_summary",
        status: "running",
        progress: 15,
        message: "Transcribing audio locally...",
        error_message: null,
      }),
    });
  });

  await page.goto("/login");
  await page.getByLabel(/password/i).fill("changeme");
  await page.getByRole("button", { name: /log in/i }).click();
  await expect(page).toHaveURL("/");

  await page.getByRole("tab", { name: /upload file/i }).click();
  await page.locator("#upload-file").setInputFiles({
    name: "clip.mp4",
    mimeType: "video/mp4",
    buffer: Buffer.from("fake video bytes"),
  });
  await page.getByRole("button", { name: /summarize/i }).click();

  await expect(page.getByText("clip.mp4")).toBeVisible();
  await expect(page.getByText("Transcribing audio locally...")).toBeVisible({ timeout: 10_000 });
});
