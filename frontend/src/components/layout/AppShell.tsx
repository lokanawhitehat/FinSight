"use client";

import { useEffect, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { usePathname, useRouter } from "next/navigation";
import Header from "@/components/layout/Header";
import Sidebar from "@/components/layout/Sidebar";
import Footer from "@/components/layout/Footer";
import { ThemeProvider } from "@/components/layout/ThemeContext";
import { useCurrentSession } from "@/hooks/use-auth";
import { SESSION_EXPIRED_EVENT, setCsrfToken } from "@/services/api";
import { AUTH_SESSION_CHANNEL, getAuthTabId } from "@/services/auth";

export default function AppShell({ children }: { children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const pathname = usePathname();
  const router = useRouter();
  const queryClient = useQueryClient();
  const sessionQuery = useCurrentSession();
  const isPublicAuthPage = [
    "/login",
    "/register",
    "/verify-email",
    "/forgot-password",
    "/reset-password",
  ].includes(pathname);
  const redirectAuthenticatedUser =
    pathname === "/login" || pathname === "/register";
  const session = sessionQuery.data;

  useEffect(() => {
    if (redirectAuthenticatedUser) {
      if (session) router.replace("/dashboard");
      return;
    }
    if (isPublicAuthPage) return;
    if (
      !sessionQuery.isPending &&
      !sessionQuery.isError &&
      session === null
    ) {
      queryClient.removeQueries({ queryKey: ["api-resource"] });
      router.replace("/login");
    }
  }, [
    isPublicAuthPage,
    redirectAuthenticatedUser,
    router,
    session,
    sessionQuery.isError,
    sessionQuery.isPending,
    queryClient,
  ]);

  useEffect(() => {
    function handleSessionExpired() {
      setCsrfToken(null);
      queryClient.clear();
      router.replace("/login?session=expired");
    }
    window.addEventListener(SESSION_EXPIRED_EVENT, handleSessionExpired);
    return () =>
      window.removeEventListener(SESSION_EXPIRED_EVENT, handleSessionExpired);
  }, [queryClient, router]);

  useEffect(() => {
    if (typeof BroadcastChannel === "undefined") return;
    const channel = new BroadcastChannel(AUTH_SESSION_CHANNEL);
    channel.onmessage = (
      event: MessageEvent<{ type?: string; source?: string }>,
    ) => {
      if (
        event.data?.type !== "session-changed" ||
        event.data.source === getAuthTabId()
      ) {
        return;
      }
      setCsrfToken(null);
      queryClient.clear();
      window.location.reload();
    };
    return () => channel.close();
  }, [queryClient]);

  useEffect(() => {
    if (!mobileOpen) return;
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") setMobileOpen(false);
    }
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [mobileOpen]);

  if (isPublicAuthPage) {
    return <ThemeProvider>{children}</ThemeProvider>;
  }

  if (sessionQuery.isPending) {
    return (
      <main className="auth-loading" role="status">
        Checking your secure session…
      </main>
    );
  }

  if (sessionQuery.isError) {
    return (
      <main className="auth-loading">
        <section className="auth-loading-card" role="alert">
          <h1>We could not verify your session</h1>
          <p>Check that the local FinSight API is available, then try again.</p>
          <button
            className="button button-primary"
            onClick={() => void sessionQuery.refetch()}
            type="button"
          >
            Try again
          </button>
        </section>
      </main>
    );
  }

  if (!session) {
    return (
      <main className="auth-loading" role="status">
        Redirecting to sign in…
      </main>
    );
  }

  return (
    <ThemeProvider>
      <div className={`app-shell${collapsed ? " sidebar-collapsed" : ""}`}>
        <Sidebar
          collapsed={collapsed}
          mobileOpen={mobileOpen}
          onNavigate={() => setMobileOpen(false)}
        />
        {mobileOpen && (
          <button
            aria-label="Close navigation menu"
            className="mobile-backdrop"
            onClick={() => setMobileOpen(false)}
            type="button"
          />
        )}
        <div className="app-main">
          <Header
            user={session.user}
            mobileOpen={mobileOpen}
            onToggleSidebar={() => setCollapsed((value) => !value)}
            onOpenMobileNav={() => {
              setCollapsed(false);
              setMobileOpen(true);
            }}
          />
          <main className="page-content" id="main-content">
            {children}
          </main>
          <Footer />
        </div>
      </div>
    </ThemeProvider>
  );
}
