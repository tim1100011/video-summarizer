import { test, expect } from "@playwright/test";

// The backend is mocked entirely at the network boundary (Playwright route
// interception), so this test needs neither a real backend/DB nor a real LLM
// server — matching the CI constraint of not depending on external services.

const JOB_ID = "11111111-1111-1111-1111-111111111111";
const SUMMARY_ID = "22222222-2222-2222-2222-222222222222";

test("login, submit a YouTube URL, and see the completed summary", async ({ page }) => {
  let jobPollCount = 0;

  await page.route("**/api/auth/login", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: { "set-cookie": "vs_session=fake-session-token; Path=/; HttpOnly" },
      body: JSON.stringify({ ok: true }),
    });
  });

  await page.route("**/api/summaries/youtube", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: JOB_ID,
        type: "youtube_summary",
        status: "queued",
        progress: 0,
        message: null,
        error_message: null,
      }),
    });
  });

  await page.route(`**/api/jobs/${JOB_ID}`, async (route) => {
    jobPollCount += 1;
    const done = jobPollCount >= 2;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: JOB_ID,
        type: "youtube_summary",
        status: done ? "succeeded" : "running",
        progress: done ? 100 : 50,
        message: done ? "Done" : "Summarizing with local model...",
        error_message: null,
      }),
    });
  });

  await page.route("**/api/summaries*", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          id: SUMMARY_ID,
          source: {
            id: "33333333-3333-3333-3333-333333333333",
            title: "A Test Video",
            type: "youtube",
            url: "https://youtu.be/dQw4w9WgXcQ",
            channel: "Test Channel",
            duration_seconds: 212,
            created_at: "2026-07-18T00:00:00Z",
          },
          model_name: "qwen3.5-9b",
          created_at: "2026-07-18T00:00:00Z",
        },
      ]),
    });
  });

  await page.goto("/login");
  await page.getByLabel(/password/i).fill("changeme");
  await page.getByRole("button", { name: /log in/i }).click();

  await expect(page).toHaveURL("/");

  await page.getByPlaceholder(/youtube.com/i).fill("https://youtu.be/dQw4w9WgXcQ");
  await page.getByRole("button", { name: /summarize/i }).click();

  await expect(page.getByText("https://youtu.be/dQw4w9WgXcQ")).toBeVisible();
  await expect(page.getByText("succeeded")).toBeVisible({ timeout: 10_000 });

  await page.getByRole("link", { name: /view in summaries/i }).click();
  await expect(page).toHaveURL("/summaries");
  await expect(page.getByText("A Test Video")).toBeVisible();
});
