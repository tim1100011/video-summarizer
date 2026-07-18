import { describe, expect, it, vi, beforeEach } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { renderWithQueryClient } from "./test-utils";

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      submitYoutube: vi.fn(),
      getJob: vi.fn(),
    },
  };
});

import { api } from "@/lib/api";
import DashboardPage from "@/app/page";

describe("DashboardPage", () => {
  beforeEach(() => {
    vi.mocked(api.submitYoutube).mockReset();
    vi.mocked(api.getJob).mockReset();
  });

  it("submits a YouTube URL and shows a job status card", async () => {
    vi.mocked(api.submitYoutube).mockResolvedValue({
      id: "job-1",
      type: "youtube_summary",
      status: "queued",
      progress: 0,
      message: null,
      error_message: null,
    });
    vi.mocked(api.getJob).mockResolvedValue({
      id: "job-1",
      type: "youtube_summary",
      status: "running",
      progress: 40,
      message: "Summarizing...",
      error_message: null,
    });

    const user = userEvent.setup();
    renderWithQueryClient(<DashboardPage />);

    await user.type(screen.getByPlaceholderText(/youtube.com/i), "https://youtu.be/abc123");
    await user.click(screen.getByRole("button", { name: /summarize/i }));

    await waitFor(() => expect(api.submitYoutube).toHaveBeenCalledWith("https://youtu.be/abc123"));
    expect(await screen.findByText("https://youtu.be/abc123")).toBeInTheDocument();
    expect(await screen.findByText("running")).toBeInTheDocument();
  });

  it("clears the input field after a successful submission", async () => {
    vi.mocked(api.submitYoutube).mockResolvedValue({
      id: "job-2",
      type: "youtube_summary",
      status: "queued",
      progress: 0,
      message: null,
      error_message: null,
    });
    vi.mocked(api.getJob).mockResolvedValue({
      id: "job-2",
      type: "youtube_summary",
      status: "queued",
      progress: 0,
      message: null,
      error_message: null,
    });

    const user = userEvent.setup();
    renderWithQueryClient(<DashboardPage />);

    const input = screen.getByPlaceholderText(/youtube.com/i) as HTMLInputElement;
    await user.type(input, "https://youtu.be/xyz789");
    await user.click(screen.getByRole("button", { name: /summarize/i }));

    await waitFor(() => expect(input.value).toBe(""));
  });
});
