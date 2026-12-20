"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ArrowLeftRight,
  ChartNoAxesCombined,
  FileText,
  LayoutDashboard,
  Settings,
  TrendingDown,
  TrendingUp,
  Wallet,
  type LucideIcon,
} from "lucide-react";

const navigation: Array<{
  label: string;
  href: string;
  icon: LucideIcon;
}> = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Transactions", href: "/transactions", icon: ArrowLeftRight },
  { label: "Income", href: "/income", icon: TrendingUp },
  { label: "Expenses", href: "/expenses", icon: TrendingDown },
  { label: "Budgets", href: "/budgets", icon: Wallet },
  { label: "Reports", href: "/reports", icon: ChartNoAxesCombined },
];

export default function Sidebar({
  collapsed,
  mobileOpen,
  onNavigate,
}: {
  collapsed: boolean;
  mobileOpen: boolean;
  onNavigate: () => void;
}) {
  const pathname = usePathname();

  return (
    <aside
      aria-label="Primary navigation"
      className={`sidebar${mobileOpen ? " sidebar-mobile-open" : ""}`}
      id="primary-navigation"
    >
      <Link
        aria-label={collapsed ? "FinSight dashboard" : undefined}
        className="brand-lockup"
        href="/dashboard"
        onClick={onNavigate}
      >
        <span aria-hidden="true" className="brand-mark">
          <ChartNoAxesCombined size={21} strokeWidth={2.2} />
        </span>
        {!collapsed && (
          <span className="brand-copy">
            <strong>FinSight</strong>
            <small>Personal finance</small>
          </span>
        )}
      </Link>

      <div className="sidebar-section-label">Workspace</div>
      <nav className="sidebar-nav">
        {navigation.map(({ href, label, icon: Icon }) => {
          const active =
            pathname === href || (href !== "/dashboard" && pathname.startsWith(`${href}/`));
          return (
            <Link
              aria-current={active ? "page" : undefined}
              className={`sidebar-link${active ? " sidebar-link-active" : ""}`}
              href={href}
              key={href}
              onClick={onNavigate}
              title={collapsed ? label : undefined}
            >
              <Icon aria-hidden="true" size={19} strokeWidth={1.8} />
              {!collapsed && <span>{label}</span>}
              {active && <span aria-hidden="true" className="sidebar-active-mark" />}
            </Link>
          );
        })}
      </nav>

      <div className="sidebar-bottom">
        <Link
          aria-current={pathname === "/settings" ? "page" : undefined}
          className={`sidebar-link${pathname === "/settings" ? " sidebar-link-active" : ""}`}
          href="/settings"
          onClick={onNavigate}
          title={collapsed ? "Settings" : undefined}
        >
          <Settings aria-hidden="true" size={19} strokeWidth={1.8} />
          {!collapsed && <span>Settings</span>}
        </Link>
        {!collapsed && (
          <div className="sidebar-note">
            <span className="sidebar-note-icon">
              <FileText size={17} />
            </span>
            <div>
              <strong>Private workspace</strong>
              <span>Your financial data is isolated</span>
            </div>
          </div>
        )}
      </div>
    </aside>
  );
}
