import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ApiError, login } from "@/lib/api";
import { LoginForm } from "@/components/LoginForm";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return { ...actual, login: vi.fn() };
});

describe("LoginForm", () => {
  beforeEach(() => {
    vi.mocked(login).mockReset();
  });

  it("shows an error for wrong credentials and does not call onSuccess", async () => {
    vi.mocked(login).mockRejectedValue(new ApiError(401, "Invalid username or password"));
    const onSuccess = vi.fn();
    render(<LoginForm onSuccess={onSuccess} />);

    await userEvent.type(screen.getByLabelText("Username"), "user");
    await userEvent.type(screen.getByLabelText("Password"), "nope");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText("Invalid username or password.")).toBeInTheDocument();
    expect(onSuccess).not.toHaveBeenCalled();
  });

  it("calls onSuccess after the server accepts the credentials", async () => {
    vi.mocked(login).mockResolvedValue({ username: "user" });
    const onSuccess = vi.fn();
    render(<LoginForm onSuccess={onSuccess} />);

    await userEvent.type(screen.getByLabelText("Username"), "user");
    await userEvent.type(screen.getByLabelText("Password"), "password");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(login).toHaveBeenCalledWith("user", "password");
    expect(onSuccess).toHaveBeenCalledTimes(1);
  });
});
