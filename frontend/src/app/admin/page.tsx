"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/app-shell";
import { Card, CardContent, CardHeader, CardTitle, EmptyState } from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

interface SystemStatus {
  app: string;
  version: string;
  environment: string;
  database: { connected: boolean; dialect: string; pgvector_installed: boolean };
  storage: { backend: string; max_upload_mb: number };
  rate_limiter: { requests_per_minute: number; total_limited: number; redis_configured: boolean };
  totals: Record<string, number>;
  agent_limits: Record<string, number>;
  timestamp: string;
}

function AdminContent() {
  const { user } = useAuth();
  const statusQuery = useQuery({
    queryKey: ["admin-system-status"],
    queryFn: () => apiRequest<SystemStatus>("/admin/system-status"),
    enabled: user?.role === "admin",
  });

  if (user?.role !== "admin") {
    return (
      <EmptyState
        title="Administrator access required"
        description="Your account holds the 'researcher' role. System-wide operational metrics are restricted to administrators."
      />
    );
  }

  if (statusQuery.isLoading) {
    return <p className="text-xs text-omega-muted">Loading system status…</p>;
  }
  const s = statusQuery.data;
  if (!s) return <p className="text-xs text-rose-300">Unable to retrieve system status.</p>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-omega-text">Admin & System Health</h1>
          <p className="mt-0.5 text-xs text-omega-muted">
            {s.app} v{s.version} · env: {s.environment}
          </p>
        </div>
        <StatusBadge status={s.database.connected ? "ok" : "unavailable"} />
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Database</CardTitle>
          </CardHeader>
          <CardContent className="text-xs space-y-1 text-omega-muted">
            <div>Dialect: {s.database.dialect}</div>
            <div>Connected: {String(s.database.connected)}</div>
            <div>pgvector: {String(s.database.pgvector_installed)}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Rate Limiter & Storage</CardTitle>
          </CardHeader>
          <CardContent className="text-xs space-y-1 text-omega-muted">
            <div>Limit: {s.rate_limiter.requests_per_minute} req/min</div>
            <div>Total throttled: {s.rate_limiter.total_limited}</div>
            <div>Max upload: {s.storage.max_upload_mb} MB</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Agent Budgets</CardTitle>
          </CardHeader>
          <CardContent className="text-xs space-y-1 text-omega-muted">
            <div>Max steps: {s.agent_limits.max_steps}</div>
            <div>Max runtime: {s.agent_limits.max_runtime_seconds}s</div>
            <div>Max tokens: {s.agent_limits.max_token_budget}</div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Platform Totals (Database Counts)</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-4 text-xs">
          {Object.entries(s.totals).map(([k, v]) => (
            <div key={k} className="rounded-lg border border-omega-border bg-omega-bg/60 p-3">
              <div className="text-omega-subtle capitalize">{k.replaceAll("_", " ")}</div>
              <div className="mt-1 text-lg font-semibold text-omega-text">{v}</div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

export default function AdminPage() {
  return (
    <AppShell>
      <AdminContent />
    </AppShell>
  );
}
