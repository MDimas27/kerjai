import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { LoginForm } from "@/features/identity/LoginForm";
import { ApiError } from "@/lib/api-client";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

describe("LoginForm (SCR-SHELL-02)", () => {
  it("renders Indonesian labels and submits credentials", async () => {
    const submit = vi.fn().mockResolvedValue(undefined);
    render(<LoginForm submit={submit} />);
    expect(screen.getByLabelText("Email")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Email"), "admin@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "BootstrapPassw0rd!");
    await userEvent.click(screen.getByRole("button", { name: "Masuk" }));
    await waitFor(() => expect(submit).toHaveBeenCalledWith("admin@example.com", "BootstrapPassw0rd!"));
  });

  it("shows an Indonesian error message on invalid credentials", async () => {
    const submit = vi
      .fn()
      .mockRejectedValue(new ApiError(401, "INVALID_CREDENTIALS", "Email atau password salah."));
    render(<LoginForm submit={submit} />);
    await userEvent.type(screen.getByLabelText("Email"), "admin@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "wrong-password");
    await userEvent.click(screen.getByRole("button", { name: "Masuk" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Email atau password salah.");
  });
});
