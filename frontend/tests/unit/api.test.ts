import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/lib/api";

function mockFetchOnce(body: unknown, init?: { status?: number; ok?: boolean }) {
  const status = init?.status ?? 200;
  const ok = init?.ok ?? (status >= 200 && status < 300);
  global.fetch = vi.fn().mockResolvedValue({
    ok,
    status,
    statusText: "error",
    json: async () => body,
  }) as unknown as typeof fetch;
}

describe("api client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("resolves with parsed JSON on success", async () => {
    mockFetchOnce({ ok: true });
    const result = await api.login("secret");
    expect(result).toEqual({ ok: true });
    expect(fetch).toHaveBeenCalledWith(
      "/api/auth/login",
      expect.objectContaining({ method: "POST", body: JSON.stringify({ password: "secret" }) })
    );
  });

  it("throws ApiError with the backend's detail message on failure", async () => {
    mockFetchOnce({ detail: "Invalid password" }, { status: 401, ok: false });
    await expect(api.login("wrong")).rejects.toMatchObject(
      new ApiError(401, "Invalid password")
    );
  });

  it("falls back to statusText when the error body has no detail field", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
      statusText: "Internal Server Error",
      json: async () => {
        throw new Error("not json");
      },
    }) as unknown as typeof fetch;

    await expect(api.getSettings()).rejects.toMatchObject({ status: 500, message: "Internal Server Error" });
  });

  it("returns undefined for 204 No Content responses", async () => {
    global.fetch = vi.fn().mockResolvedValue({ ok: true, status: 204 }) as unknown as typeof fetch;
    await expect(api.deleteSummary("abc")).resolves.toBeUndefined();
  });

  it("submitFile posts a multipart form to the given endpoint", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ id: "job-1", type: "upload_summary", status: "queued", progress: 0, message: null, error_message: null }),
    }) as unknown as typeof fetch;

    const file = new File(["hello"], "clip.mp4", { type: "video/mp4" });
    const job = await api.submitFile("upload", file);

    expect(job.id).toBe("job-1");
    const [url, init] = (fetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(url).toBe("/api/summaries/upload");
    expect(init.body).toBeInstanceOf(FormData);
  });

  it("builds the zip download URL with and without ids", () => {
    expect(api.downloadZipUrl()).toBe("/api/summaries/export/zip");
    expect(api.downloadZipUrl(["a", "b"])).toBe("/api/summaries/export/zip?ids=a,b");
  });
});
