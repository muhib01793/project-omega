"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Bot,
  FileText,
  MessageSquare,
  Microscope,
  Network,
  ArrowRight,
  Database,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Card, CardContent, CardHeader, CardTitle, EmptyState, Button } from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiRequest } from "@/lib/api";
import { DashboardSummary } from "@/lib/types";
import { formatDate } from "@/lib/utils";

function OverviewContent() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: () => apiRequest<DashboardSummary>("/dashboard/summary"),
  });

  if (isLoading) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[1, 2, 3, 4].map((n) => (
          <div key={n} className="h-24 animate-pulse rounded-xl border border-omega-border bg-omega-surface" />
        ))}
      </div>
    );
  }

  if (error || !data) {
    return (
      <EmptyState
        title="Could not load dashboard metrics"
        description={
          error instanceof Error ? error.message : "Ensure the FastAPI backend is running on port 8000."
        }
      />
    );
  }

  const statCards = [
    { label: "Research Projects", value: data.counts.projects, href: "/research", icon: Microscope },
    { label: "Conversations", value: data.counts.conversations, href: "/conversations", icon: MessageSquare },
    {
      label: "Documents Indexed",
      value: `${data.counts.indexed_documents} / ${data.counts.documents}`,
      href: "/documents",
      icon: FileText,
    },
    { label: "Agent Runs", value: data.counts.agent_runs, href: "/labs/agents", icon: Bot },
    { label: "Experiments", value: data.counts.experiments, href: "/experiments", icon: Activity },
    {
      label: "Knowledge Graph",
      value: `${data.counts.knowledge_nodes} nodes · ${data.counts.knowledge_edges} edges`,
      href: "/documents",
      icon: Network,
    },
  ];

  const activeChatProvider = data.providers.find((p) => p.capabilities.chat && p.active);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-omega-text">Overview</h1>
          <p className="mt-1 text-xs text-omega-muted">
            Live database-backed summary of your private PROJECT Ω research workspace.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href="/workspace">
            <Button size="sm">Open AI Workspace</Button>
          </Link>
          <Link href="/documents">
            <Button size="sm" variant="secondary">
              Upload Document
            </Button>
          </Link>
        </div>
      </div>

      {/* Stat Cards */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {statCards.map((s) => {
          const Icon = s.icon;
          return (
            <Link key={s.label} href={s.href} className="group">
              <Card className="transition hover:border-omega-indigo/50">
                <CardContent className="p-4 flex items-center justify-between gap-3">
                  <div>
                    <div className="text-[11px] uppercase tracking-wider text-omega-subtle">
                      {s.label}
                    </div>
                    <div className="mt-1.5 text-xl font-semibold text-omega-text">{s.value}</div>
                  </div>
                  <div className="rounded-lg border border-omega-borderStrong bg-omega-elevated p-2.5 text-omega-cyan group-hover:border-omega-indigo/50">
                    <Icon className="h-4 w-4" />
                  </div>
                </CardContent>
              </Card>
            </Link>
          );
        })}
      </div>

      {/* Provider & System Health Bar */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Database className="h-4 w-4 text-omega-cyan" />
            System & Provider Status
          </CardTitle>
          <StatusBadge status={data.system.database_connected ? "ok" : "unavailable"} />
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-3">
          <div className="rounded-lg border border-omega-border bg-omega-bg/60 p-3">
            <div className="text-[11px] text-omega-subtle">Database</div>
            <div className="mt-1 text-xs font-medium text-omega-text">
              {data.system.database_connected ? "Connected" : "Disconnected"} ·{" "}
              {data.system.database_dialect}
              {data.system.pgvector_installed ? " + pgvector" : " (JSON vectors)"}
            </div>
          </div>
          <div className="rounded-lg border border-omega-border bg-omega-bg/60 p-3">
            <div className="text-[11px] text-omega-subtle">Active Chat Provider</div>
            <div className="mt-1 text-xs font-medium text-omega-text">
              {activeChatProvider
                ? `${activeChatProvider.display_name}`
                : "None configured (set LLM_PROVIDER in .env)"}
            </div>
          </div>
          <div className="rounded-lg border border-omega-border bg-omega-bg/60 p-3 flex items-center justify-between">
            <div>
              <div className="text-[11px] text-omega-subtle">Capability Honesty</div>
              <div className="mt-1 text-xs font-medium text-omega-text">
                All labs labeled honestly
              </div>
            </div>
            <Link href="/settings" className="text-xs text-omega-cyan hover:underline">
              Configure
            </Link>
          </div>
        </CardContent>
      </Card>

      {/* Recent Activity Grid */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recent Research Projects</CardTitle>
            <Link href="/research" className="text-xs text-omega-cyan hover:underline inline-flex items-center gap-1">
              View all <ArrowRight className="h-3 w-3" />
            </Link>
          </CardHeader>
          <CardContent>
            {data.recent_projects.length === 0 ? (
              <EmptyState
                title="No projects yet"
                description="Create your first research project to organize sources, hypotheses, and reports."
                action={
                  <Link href="/research">
                    <Button size="sm" variant="secondary">
                      Create project
                    </Button>
                  </Link>
                }
              />
            ) : (
              <ul className="divide-y divide-omega-border">
                {data.recent_projects.map((p) => (
                  <li key={p.id} className="py-2.5 flex items-center justify-between gap-2">
                    <Link href={`/research/${p.id}`} className="text-sm text-omega-text hover:text-omega-cyan truncate">
                      {p.title}
                    </Link>
                    <div className="flex items-center gap-2 shrink-0">
                      <StatusBadge status={p.status} />
                      <span className="text-[11px] text-omega-subtle hidden sm:inline">
                        {formatDate(p.updated_at)}
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent Agent Runs</CardTitle>
            <Link href="/labs/agents" className="text-xs text-omega-cyan hover:underline inline-flex items-center gap-1">
              Agent Lab <ArrowRight className="h-3 w-3" />
            </Link>
          </CardHeader>
          <CardContent>
            {data.recent_agent_runs.length === 0 ? (
              <EmptyState
                title="No agent runs yet"
                description="Launch a bounded 4-role research workflow in Agent Lab to inspect steps and approvals."
                action={
                  <Link href="/labs/agents">
                    <Button size="sm" variant="secondary">
                      Launch agent
                    </Button>
                  </Link>
                }
              />
            ) : (
              <ul className="divide-y divide-omega-border">
                {data.recent_agent_runs.map((r) => (
                  <li key={r.id} className="py-2.5 flex items-center justify-between gap-2">
                    <Link href="/labs/agents" className="text-sm text-omega-text hover:text-omega-cyan truncate">
                      {r.goal}
                    </Link>
                    <StatusBadge status={r.status} />
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent Conversations</CardTitle>
            <Link href="/conversations" className="text-xs text-omega-cyan hover:underline inline-flex items-center gap-1">
              History <ArrowRight className="h-3 w-3" />
            </Link>
          </CardHeader>
          <CardContent>
            {data.recent_conversations.length === 0 ? (
              <EmptyState
                title="No conversations yet"
                description="Ask a question in the AI Workspace with optional RAG grounding."
              />
            ) : (
              <ul className="divide-y divide-omega-border">
                {data.recent_conversations.map((c) => (
                  <li key={c.id} className="py-2.5 flex items-center justify-between gap-2">
                    <Link href={`/workspace?conversation=${c.id}`} className="text-sm text-omega-text hover:text-omega-cyan truncate">
                      {c.title}
                    </Link>
                    <span className="text-[11px] text-omega-subtle shrink-0">
                      {formatDate(c.updated_at)}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent Experiments</CardTitle>
            <Link href="/experiments" className="text-xs text-omega-cyan hover:underline inline-flex items-center gap-1">
              Registry <ArrowRight className="h-3 w-3" />
            </Link>
          </CardHeader>
          <CardContent>
            {data.recent_experiments.length === 0 ? (
              <EmptyState
                title="No experiments recorded"
                description="Run a CPU-friendly baseline in Learning Lab or a simulation in World Lab."
              />
            ) : (
              <ul className="divide-y divide-omega-border">
                {data.recent_experiments.map((e) => (
                  <li key={e.id} className="py-2.5 flex items-center justify-between gap-2">
                    <span className="text-sm text-omega-text truncate">{e.name}</span>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className="text-[11px] text-omega-subtle capitalize">{e.lab}</span>
                      <StatusBadge status={e.status} />
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default function HomePage() {
  return (
    <AppShell>
      <OverviewContent />
    </AppShell>
  );
}
