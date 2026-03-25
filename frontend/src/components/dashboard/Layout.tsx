// src/components/dashboard/Layout.tsx
"use client";
import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, Users, Radio, Bot, Calendar,
  ScrollText, Settings, LogOut, Menu, X, Zap, ChevronRight
} from "lucide-react";
import { useAppStore } from "@/store";
import clsx from "clsx";

const NAV = [
  { href: "/dashboard",           label: "Обзор",      icon: LayoutDashboard },
  { href: "/dashboard/accounts",  label: "Аккаунты",   icon: Users },
  { href: "/dashboard/channels",  label: "Каналы",     icon: Radio },
  { href: "/dashboard/automation",label: "Автоматизация", icon: Bot },
  { href: "/dashboard/scheduler", label: "Планировщик", icon: Calendar },
  { href: "/dashboard/logs",      label: "Логи",       icon: ScrollText },
  { href: "/dashboard/settings",  label: "Настройки",  icon: Settings },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const pathname = usePathname();
  const logout = useAppStore((s) => s.logout);

  return (
    <div className="flex h-screen bg-bg overflow-hidden font-sans">
      {/* ── Sidebar ── */}
      <aside className={clsx(
        "flex flex-col bg-bg-2 border-r border-border transition-all duration-300 z-20",
        sidebarOpen ? "w-60" : "w-16"
      )}>
        {/* Logo */}
        <div className="flex items-center gap-3 px-4 py-5 border-b border-border">
          <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-accent flex items-center justify-center animate-glow-pulse">
            <Zap size={16} className="text-white" />
          </div>
          {sidebarOpen && (
            <span className="font-display font-bold text-text tracking-tight text-sm">
              TG<span className="text-accent">Saas</span>
            </span>
          )}
        </div>

        {/* Nav */}
        <nav className="flex-1 py-4 space-y-0.5 px-2 overflow-y-auto">
          {NAV.map(({ href, label, icon: Icon }) => {
            const active = pathname === href || (href !== "/dashboard" && pathname.startsWith(href));
            return (
              <Link key={href} href={href}
                className={clsx(
                  "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 group",
                  active
                    ? "bg-accent/15 text-accent border border-accent/20"
                    : "text-text-muted hover:text-text hover:bg-surface-hover"
                )}
              >
                <Icon size={17} className={clsx("flex-shrink-0", active && "text-accent")} />
                {sidebarOpen && (
                  <>
                    <span className="flex-1">{label}</span>
                    {active && <ChevronRight size={14} className="text-accent" />}
                  </>
                )}
              </Link>
            );
          })}
        </nav>

        {/* Bottom */}
        <div className="px-2 py-3 border-t border-border space-y-1">
          <button
            onClick={() => setSidebarOpen(v => !v)}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-text-muted hover:text-text hover:bg-surface-hover text-sm transition-all"
          >
            {sidebarOpen ? <X size={17} /> : <Menu size={17} />}
            {sidebarOpen && <span>Свернуть</span>}
          </button>
          <button
            onClick={logout}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-text-muted hover:text-red hover:bg-red-muted text-sm transition-all"
          >
            <LogOut size={17} />
            {sidebarOpen && <span>Выйти</span>}
          </button>
        </div>
      </aside>

      {/* ── Main content ── */}
      <main className="flex-1 overflow-y-auto bg-grid-dark bg-grid-dark">
        <div className="bg-mesh min-h-full">
          {children}
        </div>
      </main>
    </div>
  );
}
