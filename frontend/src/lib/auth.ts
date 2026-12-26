// Fake sign-in for the MVP. Replaced by a backend login in Part 6.
const USERNAME = "user";
const PASSWORD = "password";
const STORAGE_KEY = "kanban-signed-in";

const listeners = new Set<() => void>();

const notify = () => listeners.forEach((listener) => listener());

export const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
};

export const login = (username: string, password: string): boolean => {
  if (username !== USERNAME || password !== PASSWORD) {
    return false;
  }
  sessionStorage.setItem(STORAGE_KEY, "true");
  notify();
  return true;
};

export const logout = () => {
  sessionStorage.removeItem(STORAGE_KEY);
  notify();
};

export const isLoggedIn = (): boolean =>
  sessionStorage.getItem(STORAGE_KEY) === "true";
