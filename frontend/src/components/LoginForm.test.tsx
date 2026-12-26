import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { LoginForm } from "@/components/LoginForm";
import { isLoggedIn } from "@/lib/auth";

describe("LoginForm", () => {
  beforeEach(() => {
    sessionStorage.clear();
  });

  it("shows an error for wrong credentials and stays signed out", async () => {
    render(<LoginForm />);

    await userEvent.type(screen.getByLabelText("Username"), "user");
    await userEvent.type(screen.getByLabelText("Password"), "nope");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(screen.getByRole("alert")).toHaveTextContent("Invalid username or password.");
    expect(isLoggedIn()).toBe(false);
  });

  it("signs in with the correct credentials", async () => {
    render(<LoginForm />);

    await userEvent.type(screen.getByLabelText("Username"), "user");
    await userEvent.type(screen.getByLabelText("Password"), "password");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(isLoggedIn()).toBe(true);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });
});
