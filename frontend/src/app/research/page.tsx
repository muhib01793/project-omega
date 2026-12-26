"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Microscope, Plus, Trash2 } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import {
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  Textarea,
} from "@/components/ui/primitives";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";
import { ResearchProjectSummary } from "@/lib/types";
import { formatDate } from "@/lib/utils";

function ResearchListContent() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [title, setTitle] = useState("");
  const [question, setQuestion] = useState("");
  const [description, setDescription] = useState("");
  const [deleteTarget, setDeleteTarget] = useState<ResearchProjectSummary | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["research-projects"],
    queryFn: () => apiRequest<ResearchProjectSummary[]>("/research/projects"),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiRequest("/research/projects", {
        method: "POST",
        body: { title: title.trim(), research_question: question.trim(), description: description.trim() },
      }),
    onSuccess: () => {
      setTitle("");
      setQuestion("");
      setDescription("");
      toast.push("Research project created.", "success");
      void queryClient.invalidateQueries({ queryKey: ["research-projects"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Create failed.", "error"),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiRequest(`/research/projects/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      setDeleteTarget(null);
      toast.push("Project deleted.", "success");
      void queryClient.invalidateQueries({ queryKey: ["research-projects"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Delete failed.", "error"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-omega-text">Research Projects</h1>
        <p className="mt-0.5 text-xs text-omega-muted">
          Organize sources, falsifiable hypotheses, notes, reproducibility checklists, and reviewed reports.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Create Research Project</CardTitle>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (title.trim().length >= 2) createMutation.mutate();
            }}
            className="grid gap-3 md:grid-cols-2"
          >
            <Input
              placeholder="Project title (e.g., Chunk Size Sensitivity in Sparse RAG)"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
            />
            <Input
              placeholder="Core research question"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <div className="md:col-span-2 flex flex-col sm:flex-row gap-3">
              <Textarea
                rows={2}
                placeholder="Brief scope, methodology, and known limitations…"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
              <Button
                type="submit"
                disabled={title.trim().length < 2 || createMutation.isPending}
                className="sm:self-end shrink-0"
              >
                <Plus className="h-4 w-4" /> Create project
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {isLoading ? (
        <p className="text-xs text-omega-muted">Loading projects…</p>
      ) : (data ?? []).length === 0 ? (
        <EmptyState
          icon={<Microscope className="h-8 w-8" />}
          title="No research projects yet"
          description="Use the form above to initialize your first evidence-tracked research project."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {(data ?? []).map((p) => (
            <Card key={p.id} className="flex flex-col justify-between">
              <CardHeader>
                <div className="min-w-0">
                  <Link
                    href={`/research/${p.id}`}
                    className="text-sm font-semibold text-omega-text hover:text-omega-cyan"
                  >
                    {p.title}
                  </Link>
                  {p.research_question && (
                    <p className="mt-1 text-xs text-omega-muted line-clamp-2">
                      Q: {p.research_question}
                    </p>
                  )}
                </div>
                <StatusBadge status={p.status} />
              </CardHeader>
              <CardContent className="space-y-3">
                {p.description && (
                  <p className="text-xs text-omega-subtle line-clamp-2">{p.description}</p>
                )}
                <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-omega-muted border-t border-omega-border pt-2.5">
                  <span>
                    {p.counts.sources} sources · {p.counts.hypotheses} hypotheses ·{" "}
                    {p.counts.reports} reports
                  </span>
                  <div className="flex items-center gap-2">
                    <span className="text-omega-subtle">{formatDate(p.updated_at)}</span>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(p)}
                      aria-label={`Delete project ${p.title}`}
                      className="text-omega-subtle hover:text-rose-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete research project?"
        description={`This deletes "${deleteTarget?.title ?? ""}" along with linked sources, hypotheses, notes, and reports.`}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => deleteTarget && deleteMutation.mutate(deleteTarget.id)}
        busy={deleteMutation.isPending}
      />
    </div>
  );
}

export default function ResearchPage() {
  return (
    <AppShell>
      <ResearchListContent />
    </AppShell>
  );
}
