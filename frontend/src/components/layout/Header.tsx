"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Bell, LogOut, Menu, Moon, PanelLeftClose, Sun } from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { useTheme } from "@/components/layout/ThemeContext";
import ApiStatusBadge from "@/components/ui/ApiStatusBadge";
import { getUserDisplayName, logout } from "@/services/auth";
import type { AuthenticatedUser } from "@/types/auth";

const pageNames: Record<string, string> = {
  "/dashboard": "Dashboard",
  "/transactions": "Transactions",
  "/income": "Income",
  "/expenses": "Expenses",
  "/budgets": "Budgets",
  "/reports": "Reports",
  "/settings": "Settings",
};

export default function Header({
  user,
  mobileOpen,
  onToggleSidebar,
  onOpenMobileNav,
}: {
  user: AuthenticatedUser;
  mobileOpen: boolean;
  onToggleSidebar: () => void;
  onOpenMobileNav: () => void;
}) {
  const pathname = usePathname();
  const pageName =
    pageNames[pathname] ??
    Object.entries(pageNames).find(([path]) => pathname.startsWith(`${path}/`))?.[1] ??
    "FinSight";
  const { theme, toggleTheme } = useTheme();
  const router = useRouter();
  const queryClient = useQueryClient();
  const logoutMutation = useMutation({
    mutationFn: logout,
    onSuccess: () => {
      queryClient.clear();
      router.replace("/login");
    },
  });
  const displayName = getUserDisplayName(user);
  const initials = displayName
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");

  return (
    <header className="topbar">
      <div className="topbar-left">
        <button
          aria-label="Open navigation menu"
          aria-controls="primary-navigation"
          aria-expanded={mobileOpen}
          className="icon-button mobile-menu-button"
          onClick={onOpenMobileNav}
          type="button"
        >
          <Menu aria-hidden="true" size={20} />
        </button>
        <button
          aria-label="Collapse or expand sidebar"
          className="icon-button desktop-sidebar-button"
          onClick={onToggleSidebar}
          type="button"
        >
          <PanelLeftClose aria-hidden="true" size={19} />
        </button>
        <div className="topbar-heading">
          <span className="breadcrumbs">Workspace /</span>
          <h1>{pageName}</h1>
        </div>
      </div>
      <div className="topbar-actions">
        <ApiStatusBadge />
        <button
          aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
          className="icon-button"
          onClick={toggleTheme}
          type="button"
        >
          {theme === "light" ? (
            <Moon aria-hidden="true" size={19} />
          ) : (
            <Sun aria-hidden="true" size={19} />
          )}
        </button>
        <button aria-label="Notifications (no new notifications)" className="icon-button notification-button" type="button">
          <Bell aria-hidden="true" size={19} />
          <span aria-hidden="true" className="notification-dot" />
        </button>
        <span aria-hidden="true" className="topbar-divider" />
        <div
          aria-label={`Signed in as ${displayName}`}
          className="profile-button"
          role="group"
        >
          <span aria-hidden="true" className="avatar">{initials}</span>
          <span className="profile-copy">
            <strong>{displayName}</strong>
            <small>{user.email}</small>
          </span>
        </div>
        <button
          aria-label="Sign out"
          className="icon-button"
          disabled={logoutMutation.isPending}
          onClick={() => logoutMutation.mutate()}
          type="button"
        >
          <LogOut aria-hidden="true" size={18} />
        </button>
      </div>
      {logoutMutation.isError && (
        <p className="header-error" role="alert">
          Sign out could not be completed. Please try again.
        </p>
      )}
    </header>
  );
}
