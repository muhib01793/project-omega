"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BrainCircuit, CheckCircle2, Circle } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button, Card, CardContent, CardHeader, CardTitle, EmptyState, Textarea } from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";
import { formatDate } from "@/lib/utils";

interface CognitionPlan {
  id: string;
  problem_statement: string;
  status: string;
  notes: string;
  created_at: string;
  plan_steps: {
    step: number;
    phase: string;
    action: string;
    evidence_required: string;
    status: string;
  }[];
  observable_trace: { timestamp: string; event: string; actor: string; summary: string }[];
}

function CognitionLabContent() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [problem, setProblem] = useState("");

  const plansQuery = useQuery({
    queryKey: ["cognition-plans"],
    queryFn: () => apiRequest<CognitionPlan[]>("/labs/cognition/plans"),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiRequest<CognitionPlan>("/labs/cognition/plans", {
        method: "POST",
        body: { problem_statement: problem.trim() },
      }),
    onSuccess: () => {
      setProblem("");
      toast.push("Structured decomposition plan created.", "success");
      void queryClient.invalidateQueries({ queryKey: ["cognition-plans"] });
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Failed to create plan.", "error"),
  });

  const toggleMutation = useMutation({
    mutationFn: ({ planId, step, next }: { planId: string; step: number; next: string }) =>
      apiRequest(`/labs/cognition/plans/${planId}/steps/${step}?status_value=${next}`, {
        method: "PATCH",
      }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["cognition-plans"] }),
  });

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-semibold text-omega-text">OMNI Cognition Lab</h1>
          <StatusBadge status="experimental" />
        </div>
        <p className="mt-1 text-xs text-omega-muted">
          Structured task decomposition planner with transparent, auditable observable traces. Hidden chain-of-thought is never stored or displayed.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Generate Structured Research Plan</CardTitle>
          <StatusBadge status="implemented" />
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (problem.trim().length >= 5) createMutation.mutate();
            }}
            className="space-y-3"
          >
            <Textarea
              rows={2}
              placeholder="State a research problem to decompose into 5 auditable phases…"
              value={problem}
              onChange={(e) => setProblem(e.target.value)}
            />
            <Button size="sm" type="submit" disabled={problem.trim().length < 5 || createMutation.isPending}>
              <BrainCircuit className="h-3.5 w-3.5" /> Create decomposition plan
            </Button>
          </form>
        </CardContent>
      </Card>

      {(plansQuery.data ?? []).length === 0 ? (
        <EmptyState
          title="No decomposition plans yet"
          description="Submit a problem statement above to track phases, required evidence, and observable actions."
        />
      ) : (
        <div className="space-y-4">
          {(plansQuery.data ?? []).map((plan) => (
            <Card key={plan.id}>
              <CardHeader>
                <div>
                  <CardTitle>{plan.problem_statement}</CardTitle>
                  <p className="mt-0.5 text-[11px] text-omega-subtle">
                    Created {formatDate(plan.created_at)}
                  </p>
                </div>
                <StatusBadge status={plan.status} />
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid gap-2 md:grid-cols-5">
                  {plan.plan_steps.map((s) => {
                    const done = s.status === "completed";
                    return (
                      <button
                        key={s.step}
                        type="button"
                        onClick={() =>
                          toggleMutation.mutate({
                            planId: plan.id,
                            step: s.step,
                            next: done ? "pending" : "completed",
                          })
                        }
                        className="text-left rounded-lg border border-omega-border bg-omega-bg/70 p-2.5 text-xs hover:border-omega-indigo/50"
                      >
                        <div className="flex items-center gap-1.5 font-medium text-omega-cyan">
                          {done ? (
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                          ) : (
                            <Circle className="h-3.5 w-3.5 text-omega-subtle shrink-0" />
                          )}
                          <span>{s.phase}</span>
                        </div>
                        <p className="mt-1 text-[11px] text-omega-muted">{s.action}</p>
                        <p className="mt-1 text-[10px] text-omega-subtle">
                          Evidence: {s.evidence_required}
                        </p>
                      </button>
                    );
                  })}
                </div>
                <div className="rounded-lg border border-omega-border bg-omega-bg/40 p-2.5 text-[11px] text-omega-subtle space-y-1">
                  <div className="font-semibold text-omega-muted">Observable Execution Trace</div>
                  {plan.observable_trace.slice(-4).map((t, i) => (
                    <div key={i}>
                      <span className="font-mono text-omega-subtle">{t.actor}</span> — {t.summary}
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

export default function CognitionLabPage() {
  return (
    <AppShell>
      <CognitionLabContent />
    </AppShell>
  );
}
