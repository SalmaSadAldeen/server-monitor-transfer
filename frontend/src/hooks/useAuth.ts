"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";

/** Client-side guard for display only; the backend enforces the real protection. */
export function useAuth() {
  const router = useRouter();
  const [status, setStatus] = useState<"checking" | "ready" | "offline">("checking");

  const toLogin = useCallback(() => router.replace("/login/"), [router]);

  const check = useCallback(() => {
    setStatus("checking");
    api.me().then(
      () => setStatus("ready"),
      (error: ApiError) => (error.status === 401 ? toLogin() : setStatus("offline")),
    );
  }, [toLogin]);

  useEffect(check, [check]);

  const logout = useCallback(async () => {
    await api.logout().catch(() => undefined);
    toLogin();
  }, [toLogin]);

  return { status, retry: check, logout, onExpired: toLogin };
}
