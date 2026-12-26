"use client";

import { useCallback, useState } from "react";
import { KanbanBoard } from "@/components/KanbanBoard";
import { LoginForm } from "@/components/LoginForm";

export default function Home() {
  // The board asks the server for its data. If the server says the user is not
  // signed in, the board switches to the login form.
  const [view, setView] = useState<"board" | "login">("board");
  const showLogin = useCallback(() => setView("login"), []);
  const showBoard = useCallback(() => setView("board"), []);

  if (view === "login") {
    return <LoginForm onSuccess={showBoard} />;
  }
  return <KanbanBoard onSignedOut={showLogin} />;
}
