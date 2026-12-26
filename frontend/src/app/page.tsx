"use client";

import { useSyncExternalStore } from "react";
import { KanbanBoard } from "@/components/KanbanBoard";
import { LoginForm } from "@/components/LoginForm";
import { isLoggedIn, logout, subscribe } from "@/lib/auth";

export default function Home() {
  // The server render and the first client render have no session yet (null),
  // so the board never shows for signed-out users.
  const signedIn = useSyncExternalStore(subscribe, isLoggedIn, () => null);

  if (signedIn === null) {
    return null;
  }

  if (!signedIn) {
    return <LoginForm />;
  }

  return <KanbanBoard onLogout={logout} />;
}
