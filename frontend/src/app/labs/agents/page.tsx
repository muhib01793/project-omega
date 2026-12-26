"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, CheckCircle2, Play, ShieldAlert, XCircle } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import {
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  Select,
  Textarea,
} from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";
import { AgentRun, ResearchProjectSummary } from "@/lib/types";
import { formatDate } from "@/lib/utils";

function AgentLabContent() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [goal, setGoal] = useState("");
  const [projectId, setProjectId] = useState("");
  const [maxSteps, setMaxSteps] = useState(6);
  const [requireApproval, setRequireApproval] = useState(true);
  const [allowRetrieve, setAllowRetrieve] = useState(true);

  const catalogQuery = useQuery({
    queryKey: ["agent-catalog"],
    queryFn: () =>
      apiRequest<{
        agents: { name: string; role: string; description: string; allowed_tools: string[] }[];
        approved_tools: Record<string, { description: string; requires_approval: boolean }>;
      }>("/agents"),
  });

  const runsQuery = useQuery({
    queryKey: ["agent-runs"],
    queryFn: () => apiRequest<AgentRun[]>("/agents/runs"),
  });

  const projectsQuery = useQuery({
    queryKey: ["research-projects"],
    queryFn: () => apiRequest<ResearchProjectSummary[]>("/research/projects"),
  });

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["agent-runs"] });
    void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
  };

  const startMutation = useMutation({
    mutationFn: () => {
      const tools = ["check_citation_coverage", "publish_project_report"];
      if (allowRetrieve) tools.unshift("retrieve_documents");
      return apiRequest<AgentRun>("/agents/runs", {
        method: "POST",
        body: {
          goal: goal.trim(),
          project_id: projectId || null,
          allowed_tools: tools,
          max_steps: maxSteps,
          require_approval_for_report: requireApproval,
        },
      });
    },
    onSuccess: (run) => {
      setGoal("");
      toast.push(`Agent run finished step execution (status: ${run.status}).`, "success");
      invalidate();
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Run failed.", "error"),
  });

  const approveMutation = useMutation({
    mutationFn: ({ id, approved }: { id: string; approved: boolean }) =>
      apiRequest(`/agents/runs/${id}/approve`, {
        method: "POST",
        body: { approved, note: approved ? "Approved via Agent Lab UI" : "Rejected via Agent Lab UI" },
      }),
    onSuccess: () => {
      toast.push("Approval decision recorded.", "success");
      invalidate();
      void queryClient.invalidateQueries({ queryKey: ["research-projects"] });
    },
  });

  const cancelMutation = useMutation({
    mutationFn: (id: string) => apiRequest(`/agents/runs/${id}/cancel`, { method: "POST" }),
    onSuccess: () => {
      toast.push("Agent run cancelled.", "info");
      invalidate();
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-semibold text-omega-text">OMNI Agent Lab</h1>
            <StatusBadge status="implemented" />
          </div>
          <p className="mt-1 text-xs text-omega-muted">
            Bounded 4-role research workflow with default-deny tool allowlists, budgets, human approval gates, and audit logs.
          </p>
        </div>
      </div>

      {/* Role Cards */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {(catalogQuery.data?.agents ?? []).map((a) => (
          <Card key={a.name}>
            <CardContent className="p-3.5">
              <div className="flex items-center gap-2 text-xs font-semibold text-omega-cyan">
                <Bot className="h-4 w-4" />
                {a.role}
              </div>
              <p className="mt-1.5 text-[11px] text-omega-muted leading-snug">{a.description}</p>
              <div className="mt-2 text-[10px] text-omega-subtle font-mono">
                tools: {a.allowed_tools.length > 0 ? a.allowed_tools.join(", ") : "none"}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Launch Form */}
      <Card>
        <CardHeader>
          <CardTitle>Launch Bounded Research Workflow</CardTitle>
          <span className="text-[11px] text-omega-subtle">No shell or external network access</span>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (goal.trim().length >= 5) startMutation.mutate();
            }}
            className="space-y-3"
          >
            <Textarea
              rows={2}
              placeholder="Define an explicit research goal (e.g., Summarize evidence and limitations on sparse hash embeddings in my documents)…"
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
            />
            <div className="grid gap-3 sm:grid-cols-3">
              <Select value={projectId} onChange={(e) => setProjectId(e.target.value)}>
                <option value="">No linked project (optional)</option>
                {(projectsQuery.data ?? []).map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
              </Select>
              <div className="flex items-center gap-2 text-xs text-omega-muted">
                <label htmlFor="max-steps" className="shrink-0">
                  Max steps:
                </label>
                <Input
                  id="max-steps"
                  type="number"
                  min={1}
                  max={12}
                  value={maxSteps}
                  onChange={(e) => setMaxSteps(Number(e.target.value))}
                />
              </div>
              <div className="flex flex-col justify-center gap-1 text-xs text-omega-muted">
                <label className="inline-flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={allowRetrieve}
                    onChange={(e) => setAllowRetrieve(e.target.checked)}
                  />
                  Allow <code>retrieve_documents</code>
                </label>
                <label className="inline-flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={requireApproval}
                    onChange={(e) => setRequireApproval(e.target.checked)}
                  />
                  Require approval gate before saving report
                </label>
              </div>
            </div>
            <Button type="submit" disabled={goal.trim().length < 5 || startMutation.isPending}>
              <Play className="h-3.5 w-3.5" />
              {startMutation.isPending ? "Executing bounded steps…" : "Start workflow"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Runs List */}
      <div className="space-y-3">
        {(runsQuery.data ?? []).length === 0 ? (
          <EmptyState
            icon={<ShieldAlert className="h-8 w-8" />}
            title="No agent runs recorded"
            description="Launch a workflow above to inspect each step, tool invocation, and approval gate."
          />
        ) : (
          (runsQuery.data ?? []).map((run) => (
            <Card key={run.id}>
              <CardHeader>
                <div className="min-w-0">
                  <CardTitle className="truncate">{run.goal}</CardTitle>
                  <p className="mt-0.5 text-[11px] text-omega-subtle">
                    Created {formatDate(run.created_at)} · Steps: {run.usage?.steps_used ?? run.steps.length}/
                    {run.budget?.max_steps ?? 6} · Tokens: {run.usage?.tokens_used ?? 0}
                  </p>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <StatusBadge status={run.status} />
                  {run.status === "waiting_for_approval" && (
                    <>
                      <Button
                        size="sm"
                        onClick={() => approveMutation.mutate({ id: run.id, approved: true })}
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => approveMutation.mutate({ id: run.id, approved: false })}
                      >
                        Reject
                      </Button>
                      <Button
                        size="sm"
                        variant="danger"
                        onClick={() => cancelMutation.mutate(run.id)}
                      >
                        <XCircle className="h-3.5 w-3.5" /> Cancel
                      </Button>
                    </>
                  )}
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-4">
                  {run.steps.map((s) => (
                    <div
                      key={s.id}
                      className="rounded-lg border border-omega-border bg-omega-bg/70 p-2.5 text-xs"
                    >
                      <div className="flex items-center justify-between gap-1 font-medium text-omega-cyan">
                        <span>
                          {s.sequence}. {s.agent_name}
                        </span>
                        <span className="text-[10px] text-omega-subtle">{s.duration_ms}ms</span>
                      </div>
                      <div className="mt-0.5 text-[10px] font-mono text-omega-subtle">{s.action}</div>
                      <p className="mt-1.5 text-[11px] text-omega-muted">{s.output_summary}</p>
                    </div>
                  ))}
                </div>
                {run.draft_report && (
                  <div className="rounded-lg border border-omega-indigo/30 bg-omega-bg/80 p-3 text-xs">
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span className="font-semibold text-omega-text">{run.draft_report.title}</span>
                      <span className="text-[10px] text-omega-subtle">
                        {run.draft_report.citations.length} citation(s) · {run.draft_report.generated_by}
                      </span>
                    </div>
                    <pre className="whitespace-pre-wrap font-sans text-[11px] text-omega-muted max-h-40 overflow-y-auto">
                      {run.draft_report.content}
                    </pre>
                  </div>
                )}
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}

export default function AgentLabPage() {
  return (
    <AppShell>
      <AgentLabContent />
    </AppShell>
  );
}
