import { describe, expect, it, vi, beforeEach } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { renderWithQueryClient } from "./test-utils";

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      getSettings: vi.fn(),
      updateSettings: vi.fn(),
      listPrompts: vi.fn().mockResolvedValue([]),
    },
  };
});

import { api } from "@/lib/api";
import SettingsPage from "@/app/settings/page";
import type { AppSettings } from "@/lib/types";

const baseSettings: AppSettings = {
  llm_base_url: "http://localhost:1234/v1",
  llm_api_key: null,
  llm_model_name: "qwen3.5-9b",
  llm_temperature: 0.3,
  llm_max_tokens: 8192,
  disable_thinking: true,
  preferred_languages: ["en"],
  chunk_size: 24000,
  chunk_overlap: 500,
  obsidian_vault_subpath: "Sources/YouTube",
  obsidian_auto_export: false,
  youtube_proxy_type: "none",
  youtube_proxy_url: null,
  webshare_proxy_username: null,
  webshare_proxy_password: null,
};

describe("Settings page — YouTube proxy tab", () => {
  beforeEach(() => {
    vi.mocked(api.getSettings).mockReset().mockResolvedValue(baseSettings);
    vi.mocked(api.updateSettings).mockReset().mockImplementation(async (s) => s);
  });

  async function openProxyTab(user: ReturnType<typeof userEvent.setup>) {
    renderWithQueryClient(<SettingsPage />);
    await user.click(await screen.findByRole("tab", { name: /youtube proxy/i }));
    // Wait for the settings query to resolve and the form to render.
    await screen.findByLabelText(/proxy type/i);
  }

  it("defaults to no proxy configured", async () => {
    const user = userEvent.setup();
    await openProxyTab(user);

    expect(screen.queryByLabelText(/webshare username/i)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/proxy url/i)).not.toBeInTheDocument();
  });

  it("shows Webshare credential fields and saves them", async () => {
    const user = userEvent.setup();
    await openProxyTab(user);

    await user.click(screen.getByRole("combobox", { name: /proxy type/i }));
    const listbox = await screen.findByRole("listbox");
    await user.click(within(listbox).getByText(/webshare/i));

    await user.type(await screen.findByLabelText(/webshare username/i), "wsuser");
    await user.type(screen.getByLabelText(/webshare password/i), "wspass");
    await user.click(screen.getByRole("button", { name: /save/i }));

    await waitFor(() =>
      expect(api.updateSettings).toHaveBeenCalledWith(
        expect.objectContaining({
          youtube_proxy_type: "webshare",
          webshare_proxy_username: "wsuser",
          webshare_proxy_password: "wspass",
        })
      )
    );
  });

  it("shows a generic proxy URL field and saves it", async () => {
    const user = userEvent.setup();
    await openProxyTab(user);

    await user.click(screen.getByRole("combobox", { name: /proxy type/i }));
    const listbox = await screen.findByRole("listbox");
    await user.click(within(listbox).getByText(/generic/i));

    await user.type(await screen.findByLabelText(/proxy url/i), "http://user:pass@proxy:8080");
    await user.click(screen.getByRole("button", { name: /save/i }));

    await waitFor(() =>
      expect(api.updateSettings).toHaveBeenCalledWith(
        expect.objectContaining({
          youtube_proxy_type: "generic",
          youtube_proxy_url: "http://user:pass@proxy:8080",
        })
      )
    );
  });
});
