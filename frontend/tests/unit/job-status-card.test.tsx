import { describe, expect, it, vi, beforeEach } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import { renderWithQueryClient } from "./test-utils";

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return { ...actual, api: { ...actual.api, getJob: vi.fn() } };
});

import { api } from "@/lib/api";
import { JobStatusCard } from "@/components/job-status-card";

describe("JobStatusCard", () => {
  beforeEach(() => {
    vi.mocked(api.getJob).mockReset();
  });

  it("renders the job's status badge and progress message", async () => {
    vi.mocked(api.getJob).mockResolvedValue({
      id: "job-1",
      type: "youtube_summary",
      status: "running",
      progress: 55,
      message: "Summarizing with local model...",
      error_message: null,
    });

    renderWithQueryClient(<JobStatusCard jobId="job-1" title="My Video" />);

    expect(await screen.findByText("My Video")).toBeInTheDocument();
    expect(await screen.findByText("running")).toBeInTheDocument();
    expect(await screen.findByText("Summarizing with local model...")).toBeInTheDocument();
  });

  it("shows the error message when the job fails", async () => {
    vi.mocked(api.getJob).mockResolvedValue({
      id: "job-2",
      type: "youtube_summary",
      status: "failed",
      progress: 10,
      message: null,
      error_message: "Transcript was empty",
    });

    renderWithQueryClient(<JobStatusCard jobId="job-2" title="Broken Video" />);

    expect(await screen.findByText("failed")).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText("Transcript was empty")).toBeInTheDocument());
  });
});
