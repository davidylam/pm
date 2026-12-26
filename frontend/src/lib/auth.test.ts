import { isLoggedIn, login, logout } from "@/lib/auth";

describe("auth", () => {
  beforeEach(() => {
    sessionStorage.clear();
  });

  it("accepts the hardcoded credentials", () => {
    expect(login("user", "password")).toBe(true);
    expect(isLoggedIn()).toBe(true);
  });

  it("rejects wrong credentials", () => {
    expect(login("user", "wrong")).toBe(false);
    expect(login("someone", "password")).toBe(false);
    expect(isLoggedIn()).toBe(false);
  });

  it("logout clears the signed-in state", () => {
    login("user", "password");
    logout();
    expect(isLoggedIn()).toBe(false);
  });
});
