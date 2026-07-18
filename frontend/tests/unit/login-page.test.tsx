import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

const push = vi.fn();
const refresh = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push, refresh }),
  useSearchParams: () => new URLSearchParams("next=/summaries"),
}));

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return { ...actual, api: { ...actual.api, login: vi.fn() } };
});

import { api } from "@/lib/api";
import LoginPage from "@/app/login/page";

describe("LoginPage", () => {
  beforeEach(() => {
    push.mockClear();
    refresh.mockClear();
    vi.mocked(api.login).mockReset();
  });

  it("logs in and redirects to the `next` query param on success", async () => {
    vi.mocked(api.login).mockResolvedValue({ ok: true });
    const user = userEvent.setup();
    render(<LoginPage />);

    await user.type(screen.getByLabelText(/password/i), "correct-password");
    await user.click(screen.getByRole("button", { name: /log in/i }));

    await waitFor(() => expect(api.login).toHaveBeenCalledWith("correct-password"));
    expect(push).toHaveBeenCalledWith("/summaries");
  });

  it("shows an error message and does not redirect on failure", async () => {
    const { ApiError } = await import("@/lib/api");
    vi.mocked(api.login).mockRejectedValue(new ApiError(401, "Invalid password"));
    const user = userEvent.setup();
    render(<LoginPage />);

    await user.type(screen.getByLabelText(/password/i), "wrong");
    await user.click(screen.getByRole("button", { name: /log in/i }));

    expect(await screen.findByText("Invalid password")).toBeInTheDocument();
    expect(push).not.toHaveBeenCalled();
  });
});
