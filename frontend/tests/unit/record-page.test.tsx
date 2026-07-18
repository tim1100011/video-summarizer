import { describe, expect, it, vi, beforeEach } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { renderWithQueryClient } from "./test-utils";

const mockStart = vi.fn();
const mockStop = vi.fn();

vi.mock("@/hooks/use-screen-recording", () => ({
  useScreenRecording: () => ({
    state: hookState.state,
    error: hookState.error,
    elapsedSeconds: hookState.elapsedSeconds,
    previewStream: hookState.previewStream,
    start: mockStart,
    stop: mockStop,
  }),
}));

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return { ...actual, api: { ...actual.api, submitFile: vi.fn(), getJob: vi.fn() } };
});

import { api } from "@/lib/api";
import RecordPage from "@/app/record/page";

// Simple mutable object the mocked hook reads from, since vi.mock factories
// can't close over per-test `let` bindings declared after the mock call.
const hookState: {
  state: "idle" | "starting" | "recording" | "stopping" | "error";
  error: string | null;
  elapsedSeconds: number;
  previewStream: MediaStream | null;
} = { state: "idle", error: null, elapsedSeconds: 0, previewStream: null };

describe("RecordPage", () => {
  beforeEach(() => {
    mockStart.mockReset();
    mockStop.mockReset();
    vi.mocked(api.submitFile).mockReset();
    vi.mocked(api.getJob).mockReset();
    hookState.state = "idle";
    hookState.error = null;
    hookState.elapsedSeconds = 0;
    hookState.previewStream = null;
  });

  it("calls start() when clicking Start recording", async () => {
    const user = userEvent.setup();
    renderWithQueryClient(<RecordPage />);

    await user.click(screen.getByRole("button", { name: /start recording/i }));

    expect(mockStart).toHaveBeenCalled();
  });

  it("shows the Stop & Summarize control and timer while recording", () => {
    hookState.state = "recording";
    hookState.elapsedSeconds = 65;
    renderWithQueryClient(<RecordPage />);

    expect(screen.getByRole("button", { name: /stop.*summarize/i })).toBeInTheDocument();
    expect(screen.getByText("01:05")).toBeInTheDocument();
  });

  it("uploads the recorded blob and tracks the resulting job", async () => {
    hookState.state = "recording";
    mockStop.mockResolvedValue(new Blob(["data"], { type: "video/webm" }));
    vi.mocked(api.submitFile).mockResolvedValue({
      id: "job-rec-1",
      type: "recording_summary",
      status: "queued",
      progress: 0,
      message: null,
      error_message: null,
    });
    vi.mocked(api.getJob).mockResolvedValue({
      id: "job-rec-1",
      type: "recording_summary",
      status: "running",
      progress: 30,
      message: "Transcribing audio locally...",
      error_message: null,
    });

    const user = userEvent.setup();
    renderWithQueryClient(<RecordPage />);

    await user.click(screen.getByRole("button", { name: /stop.*summarize/i }));

    await waitFor(() => expect(api.submitFile).toHaveBeenCalledWith("recording", expect.any(Blob), expect.stringContaining(".webm")));
    expect(await screen.findByText("running")).toBeInTheDocument();
  });

  it("generates a filesystem-safe default filename (regression: browser toLocaleString() embeds '/' and ':')", async () => {
    hookState.state = "recording";
    mockStop.mockResolvedValue(new Blob(["data"], { type: "video/webm" }));
    vi.mocked(api.submitFile).mockResolvedValue({
      id: "job-rec-2",
      type: "recording_summary",
      status: "queued",
      progress: 0,
      message: null,
      error_message: null,
    });
    vi.mocked(api.getJob).mockResolvedValue({
      id: "job-rec-2",
      type: "recording_summary",
      status: "queued",
      progress: 0,
      message: null,
      error_message: null,
    });

    const user = userEvent.setup();
    renderWithQueryClient(<RecordPage />);

    await user.click(screen.getByRole("button", { name: /stop.*summarize/i }));

    await waitFor(() => expect(api.submitFile).toHaveBeenCalled());
    const name = vi.mocked(api.submitFile).mock.calls[0][2];
    expect(name).not.toMatch(/[\\/:*?"<>|]/);
  });

  it("shows an error message when recording isn't supported", () => {
    hookState.state = "error";
    hookState.error = "Screen recording isn't supported in this browser.";
    renderWithQueryClient(<RecordPage />);

    expect(screen.getByText(/isn't supported/i)).toBeInTheDocument();
  });
});
