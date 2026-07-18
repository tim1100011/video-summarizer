import type { AppSettings, Job, Prompt, Summary, SummaryDetail } from "./types";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      // response had no JSON body
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  login: (password: string) =>
    request<{ ok: boolean }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ password }),
    }),
  logout: () => request<{ ok: boolean }>("/api/auth/logout", { method: "POST" }),

  getSettings: () => request<AppSettings>("/api/settings"),
  updateSettings: (settings: AppSettings) =>
    request<AppSettings>("/api/settings", { method: "PUT", body: JSON.stringify(settings) }),

  listPrompts: () => request<Prompt[]>("/api/prompts"),
  updatePrompt: (key: string, label: string, content: string) =>
    request<Prompt>(`/api/prompts/${key}`, {
      method: "PUT",
      body: JSON.stringify({ label, content }),
    }),
  resetPrompt: (key: string) => request<Prompt>(`/api/prompts/${key}/reset`, { method: "POST" }),

  submitYoutube: (url: string) =>
    request<Job>("/api/summaries/youtube", { method: "POST", body: JSON.stringify({ url }) }),

  submitFile: async (endpoint: "upload" | "recording", file: File | Blob, filename?: string): Promise<Job> => {
    const form = new FormData();
    form.append("file", file, filename ?? (file instanceof File ? file.name : "recording.webm"));
    const res = await fetch(`/api/summaries/${endpoint}`, { method: "POST", body: form });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new ApiError(res.status, body.detail ?? res.statusText);
    }
    return res.json();
  },

  getJob: (id: string) => request<Job>(`/api/jobs/${id}`),

  listSummaries: (search?: string) =>
    request<Summary[]>(`/api/summaries${search ? `?search=${encodeURIComponent(search)}` : ""}`),
  getSummary: (id: string) => request<SummaryDetail>(`/api/summaries/${id}`),
  deleteSummary: (id: string) => request<void>(`/api/summaries/${id}`, { method: "DELETE" }),
  exportToObsidian: (id: string) => request<void>(`/api/summaries/${id}/export/obsidian`, { method: "POST" }),
  downloadZipUrl: (ids?: string[]) =>
    `/api/summaries/export/zip${ids?.length ? `?ids=${ids.join(",")}` : ""}`,
};
