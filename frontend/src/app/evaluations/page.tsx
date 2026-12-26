"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Gauge } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button, Card, CardContent, CardHeader, CardTitle, EmptyState } from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiRequest } from "@/lib/api";
import { formatDate } from "@/lib/utils";

interface EvalItem {
  id: string;
  model_identifier: string;
  suite_name: string;
  status: string;
  summary: { passed?: number; total?: number; pass_rate?: number; note?: string };
  created_at: string;
}

function EvaluationsContent() {
  const { data, isLoading } = useQuery({
    queryKey: ["evaluations"],
    queryFn: () => apiRequest<EvalItem[]>("/evaluations"),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-omega-text">Evaluations</h1>
          <p className="mt-0.5 text-xs text-omega-muted">
            Recorded evaluation suites and static safety policy checks.
          </p>
        </div>
        <Link href="/labs/safety">
          <Button size="sm" variant="secondary">
            Run Policy Suite in Safety Lab
          </Button>
        </Link>
      </div>

      {isLoading ? (
        <p className="text-xs text-omega-muted">Loading evaluations…</p>
      ) : (data ?? []).length === 0 ? (
        <EmptyState
          icon={<Gauge className="h-8 w-8" />}
          title="No evaluations recorded"
          description="Trigger the static safety policy suite in Safety Lab to persist your first evaluation run."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {(data ?? []).map((e) => (
            <Card key={e.id}>
              <CardHeader>
                <div>
                  <CardTitle>{e.suite_name}</CardTitle>
                  <p className="text-[11px] font-mono text-omega-subtle">{e.model_identifier}</p>
                </div>
                <StatusBadge status={e.status} />
              </CardHeader>
              <CardContent className="space-y-1.5 text-xs">
                <div className="text-omega-text">
                  Passed:{" "}
                  <span className="font-mono text-emerald-300">
                    {e.summary.passed ?? 0} / {e.summary.total ?? 0}
                  </span>{" "}
                  ({Math.round((e.summary.pass_rate ?? 0) * 100)}%)
                </div>
                {e.summary.note && <p className="text-omega-muted">{e.summary.note}</p>}
                <p className="text-[10px] text-omega-subtle">{formatDate(e.created_at)}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

export default function EvaluationsPage() {
  return (
    <AppShell>
      <EvaluationsContent />
    </AppShell>
  );
}
