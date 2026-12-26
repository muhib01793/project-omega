"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  Bot,
  BrainCircuit,
  Cpu,
  Database,
  Eye,
  FileText,
  FlaskConical,
  Gauge,
  Globe2,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  MessagesSquare,
  Microscope,
  Settings,
  ShieldCheck,
  X,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/primitives";

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  adminOnly?: boolean;
}

const NAV_GROUPS: { title: string; items: NavItem[] }[] = [
  {
    title: "Core Platform",
    items: [
      { label: "Overview", href: "/", icon: LayoutDashboard },
      { label: "AI Workspace", href: "/workspace", icon: MessageSquare },
      { label: "Conversations", href: "/conversations", icon: MessagesSquare },
      { label: "Research Projects", href: "/research", icon: Microscope },
      { label: "Documents & Knowledge", href: "/documents", icon: FileText },
    ],
  },
  {
    title: "Research Labs",
    items: [
      { label: "Agent Lab", href: "/labs/agents", icon: Bot },
      { label: "Science Lab", href: "/labs/science", icon: FlaskConical },
      { label: "Learning Lab", href: "/labs/learning", icon: Cpu },
      { label: "World Lab", href: "/labs/world", icon: Globe2 },
      { label: "Perception Lab", href: "/labs/perception", icon: Eye },
      { label: "Cognition Lab", href: "/labs/cognition", icon: BrainCircuit },
      { label: "Safety Lab", href: "/labs/safety", icon: ShieldCheck },
    ],
  },
  {
    title: "Registry & Ops",
    items: [
      { label: "Experiments", href: "/experiments", icon: Activity },
      { label: "Model Registry", href: "/models", icon: Database },
      { label: "Evaluations", href: "/evaluations", icon: Gauge },
      { label: "Settings", href: "/settings", icon: Settings },
      { label: "Admin", href: "/admin", icon: ShieldCheck, adminOnly: true },
    ],
  },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-omega-bg text-omega-muted text-sm">
        Loading PROJECT Ω workspace…
      </div>
    );
  }

  if (!user) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-omega-bg px-6 text-center">
        <div className="max-w-lg rounded-2xl border border-omega-border bg-omega-surface p-8 shadow-2xl">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl border border-omega-indigo/40 bg-omega-indigo/15 text-xl font-bold text-omega-cyan">
            Ω
          </div>
          <h1 className="text-2xl font-semibold tracking-tight text-omega-text">PROJECT Ω</h1>
          <p className="mt-1 text-xs uppercase tracking-widest text-omega-cyan/90">
            Universal Intelligence & Reality Research Initiative
          </p>
          <p className="mt-4 text-sm leading-relaxed text-omega-muted">
            Explore intelligence. Test hypotheses. Build with evidence. Sign in to access your
            private research projects, document RAG workbench, bounded agent workflows, and
            reproducible experiments.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link href="/login">
              <Button>Sign in</Button>
            </Link>
            <Link href="/register">
              <Button variant="secondary">Create account</Button>
            </Link>
          </div>
          <p className="mt-6 text-[11px] text-omega-subtle">
            Research prototype platform — does not claim AGI, superintelligence, or consciousness.
          </p>
        </div>
      </div>
    );
  }

  const handleLogout = async () => {
    await logout();
    router.push("/login");
  };

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-omega-border px-4 py-3.5">
        <Link href="/" className="flex items-center gap-2.5" onClick={() => setMobileOpen(false)}>
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-omega-indigo/40 bg-omega-indigo/15 text-sm font-bold text-omega-cyan">
            Ω
          </div>
          <div>
            <div className="text-sm font-semibold tracking-tight text-omega-text leading-none">
              PROJECT Ω
            </div>
            <div className="mt-1 text-[10px] text-omega-subtle leading-none">
              Research Workbench
            </div>
          </div>
        </Link>
        <button
          type="button"
          className="lg:hidden text-omega-muted hover:text-omega-text"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation menu"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav aria-label="Main navigation" className="flex-1 overflow-y-auto px-3 py-3 space-y-5">
        {NAV_GROUPS.map((group) => (
          <div key={group.title}>
            <div className="px-2.5 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-omega-subtle">
              {group.title}
            </div>
            <ul className="space-y-0.5">
              {group.items
                .filter((item) => !item.adminOnly || user.role === "admin")
                .map((item) => {
                  const active =
                    item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                  const Icon = item.icon;
                  return (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        onClick={() => setMobileOpen(false)}
                        className={cn(
                          "flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-xs font-medium transition",
                          active
                            ? "bg-omega-indigo/20 text-omega-text border border-omega-indigo/35"
                            : "text-omega-muted hover:text-omega-text hover:bg-omega-elevated border border-transparent"
                        )}
                      >
                        <Icon
                          className={cn(
                            "h-4 w-4 shrink-0",
                            active ? "text-omega-cyan" : "text-omega-subtle"
                          )}
                        />
                        <span>{item.label}</span>
                      </Link>
                    </li>
                  );
                })}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-omega-border p-3">
        <div className="flex items-center justify-between gap-2 rounded-lg bg-omega-bg/70 px-3 py-2 border border-omega-border">
          <div className="min-w-0">
            <div className="truncate text-xs font-medium text-omega-text">{user.display_name}</div>
            <div className="truncate text-[10px] text-omega-subtle">
              {user.email} · {user.role}
            </div>
          </div>
          <button
            type="button"
            onClick={() => void handleLogout()}
            aria-label="Sign out"
            title="Sign out"
            className="rounded-md p-1.5 text-omega-muted hover:bg-omega-elevated hover:text-rose-300"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-omega-bg text-omega-text">
      {/* Desktop sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 border-r border-omega-border bg-omega-surface sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-50 w-64 bg-omega-surface border-r border-omega-border h-full">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-omega-border bg-omega-surface/85 px-4 py-2.5 backdrop-blur">
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              className="lg:hidden rounded-md p-1.5 text-omega-muted hover:bg-omega-elevated hover:text-omega-text"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-xs text-omega-muted hidden sm:inline">
              Explore intelligence. Test hypotheses. Build with evidence.
            </span>
          </div>
          <div className="flex items-center gap-2 text-[11px] text-omega-subtle">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-omega-borderStrong bg-omega-bg px-2.5 py-0.5">
              <span className="h-1.5 w-1.5 rounded-full bg-omega-cyan" />
              MVP v0.1.0
            </span>
          </div>
        </header>
        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
