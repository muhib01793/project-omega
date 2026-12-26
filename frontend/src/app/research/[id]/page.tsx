"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckSquare, Square } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import {
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Select,
  Textarea,
} from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";
import { ResearchProjectDetail } from "@/lib/types";
import { formatDate } from "@/lib/utils";

const CHECKLIST_LABELS: Record<string, string> = {
  sources_cited: "Primary sources cited with provenance",
  methods_documented: "Methodology & splits documented",
  dataset_licensed: "Dataset licenses recorded",
  parameters_recorded: "Model & experiment parameters recorded",
  limitations_stated: "Limitations & uncertainty explicitly stated",
  human_reviewed: "Human peer review completed",
};

function ProjectDetailContent() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const toast = useToast();

  const [sourceTitle, setSourceTitle] = useState("");
  const [sourceType, setSourceType] = useState("paper");
  const [sourceAuthors, setSourceAuthors] = useState("");
  const [hypStatement, setHypStatement] = useState("");
  const [hypPredictions, setHypPredictions] = useState("");
  const [hypOrigin, setHypOrigin] = useState("human");
  const [noteText, setNoteText] = useState("");

  const { data: project, isLoading } = useQuery({
    queryKey: ["research-project", id],
    queryFn: () => apiRequest<ResearchProjectDetail>(`/research/projects/${id}`),
    enabled: Boolean(id),
  });

  const invalidate = () => void queryClient.invalidateQueries({ queryKey: ["research-project", id] });

  const toggleChecklist = useMutation({
    mutationFn: (key: string) =>
      apiRequest(`/research/projects/${id}`, {
        method: "PATCH",
        body: {
          reproducibility_checklist: {
            [key]: !(project?.reproducibility_checklist?.[key] ?? false),
          },
        },
      }),
    onSuccess: invalidate,
  });

  const addSource = useMutation({
    mutationFn: () =>
      apiRequest(`/research/projects/${id}/sources`, {
        method: "POST",
        body: { title: sourceTitle.trim(), source_type: sourceType, authors: sourceAuthors.trim() },
      }),
    onSuccess: () => {
      setSourceTitle("");
      setSourceAuthors("");
      toast.push("Source added.", "success");
      invalidate();
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Error adding source.", "error"),
  });

  const addHyp = useMutation({
    mutationFn: () =>
      apiRequest(`/research/projects/${id}/hypotheses`, {
        method: "POST",
        body: {
          statement: hypStatement.trim(),
          predictions: hypPredictions.trim(),
          origin: hypOrigin,
        },
      }),
    onSuccess: () => {
      setHypStatement("");
      setHypPredictions("");
      toast.push("Hypothesis recorded (unreviewed proposal).", "success");
      invalidate();
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Error adding hypothesis.", "error"),
  });

  const addNote = useMutation({
    mutationFn: () =>
      apiRequest(`/research/projects/${id}/notes`, {
        method: "POST",
        body: { content: noteText.trim() },
      }),
    onSuccess: () => {
      setNoteText("");
      toast.push("Research note saved.", "success");
      invalidate();
    },
  });

  if (isLoading) return <p className="text-xs text-omega-muted">Loading project…</p>;
  if (!project) return <p className="text-xs text-rose-300">Project not found.</p>;

  return (
    <div className="space-y-6">
      <div>
        <Link
          href="/research"
          className="inline-flex items-center gap-1.5 text-xs text-omega-cyan hover:underline mb-2"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Research Projects
        </Link>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-xl font-semibold text-omega-text">{project.title}</h1>
          <StatusBadge status={project.status} />
        </div>
        {project.research_question && (
          <p className="mt-1 text-sm text-omega-muted">
            Research question: {project.research_question}
          </p>
        )}
      </div>

      {/* Reproducibility checklist */}
      <Card>
        <CardHeader>
          <CardTitle>Reproducibility Checklist</CardTitle>
          <StatusBadge status="implemented" />
        </CardHeader>
        <CardContent className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(CHECKLIST_LABELS).map(([key, label]) => {
            const checked = Boolean(project.reproducibility_checklist?.[key]);
            return (
              <button
                key={key}
                type="button"
                onClick={() => toggleChecklist.mutate(key)}
                className="flex items-start gap-2 rounded-lg border border-omega-border bg-omega-bg/60 p-2.5 text-left text-xs hover:border-omega-indigo/40"
              >
                {checked ? (
                  <CheckSquare className="h-4 w-4 shrink-0 text-emerald-400" />
                ) : (
                  <Square className="h-4 w-4 shrink-0 text-omega-subtle" />
                )}
                <span className={checked ? "text-omega-text" : "text-omega-muted"}>{label}</span>
              </button>
            );
          })}
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Sources */}
        <Card>
          <CardHeader>
            <CardTitle>Sources & Library ({project.sources.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (sourceTitle.trim()) addSource.mutate();
              }}
              className="space-y-2"
            >
              <Input
                placeholder="Source title"
                value={sourceTitle}
                onChange={(e) => setSourceTitle(e.target.value)}
              />
              <div className="flex gap-2">
                <Input
                  placeholder="Authors"
                  value={sourceAuthors}
                  onChange={(e) => setSourceAuthors(e.target.value)}
                />
                <Select value={sourceType} onChange={(e) => setSourceType(e.target.value)} className="w-36">
                  <option value="paper">Paper</option>
                  <option value="document">Document</option>
                  <option value="dataset">Dataset</option>
                  <option value="synthetic">Synthetic</option>
                  <option value="web">Web</option>
                </Select>
                <Button size="sm" type="submit" disabled={!sourceTitle.trim()}>
                  Add
                </Button>
              </div>
            </form>
            <ul className="divide-y divide-omega-border text-xs">
              {project.sources.map((s) => (
                <li key={s.id} className="py-2 flex items-center justify-between gap-2">
                  <div>
                    <div className="font-medium text-omega-text">{s.title}</div>
                    <div className="text-[11px] text-omega-subtle">
                      {s.authors || "No authors listed"} · {s.source_type}
                    </div>
                  </div>
                  <StatusBadge status={s.source_type} />
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>

        {/* Hypotheses */}
        <Card>
          <CardHeader>
            <CardTitle>Hypotheses ({project.hypotheses.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (hypStatement.trim().length >= 5) addHyp.mutate();
              }}
              className="space-y-2"
            >
              <Textarea
                rows={2}
                placeholder="Falsifiable hypothesis statement…"
                value={hypStatement}
                onChange={(e) => setHypStatement(e.target.value)}
              />
              <Input
                placeholder="Testable predictions / disconfirming evidence"
                value={hypPredictions}
                onChange={(e) => setHypPredictions(e.target.value)}
              />
              <div className="flex items-center justify-between gap-2">
                <Select value={hypOrigin} onChange={(e) => setHypOrigin(e.target.value)} className="w-52">
                  <option value="human">Human-authored</option>
                  <option value="ai_assisted_proposal">AI-assisted proposal</option>
                </Select>
                <Button size="sm" type="submit" disabled={hypStatement.trim().length < 5}>
                  Record hypothesis
                </Button>
              </div>
            </form>
            <ul className="space-y-2 text-xs">
              {project.hypotheses.map((h) => (
                <li key={h.id} className="rounded-lg border border-omega-border bg-omega-bg/60 p-2.5">
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <StatusBadge status={h.status} />
                    <span className="text-[10px] text-omega-subtle">
                      {h.origin} · {h.review_status}
                    </span>
                  </div>
                  <div className="text-omega-text">{h.statement}</div>
                  {h.predictions && (
                    <div className="mt-1 text-[11px] text-omega-muted">
                      Predictions: {h.predictions}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>

      {/* Reports & Notes */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Reports ({project.reports.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2.5 text-xs">
            {project.reports.length === 0 ? (
              <p className="text-omega-subtle">
                No reports archived yet. Approve a draft report from Agent Lab linked to this project.
              </p>
            ) : (
              project.reports.map((r) => (
                <div key={r.id} className="rounded-lg border border-omega-border bg-omega-bg/60 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-omega-text">
                      {r.title} (v{r.version})
                    </span>
                    <StatusBadge status={r.status} />
                  </div>
                  <p className="mt-1.5 whitespace-pre-wrap text-[11px] text-omega-muted max-h-36 overflow-y-auto">
                    {r.content}
                  </p>
                  <div className="mt-1.5 text-[10px] text-omega-subtle">
                    {r.citations.length} citation(s) · {formatDate(r.created_at)}
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Research Notes ({project.notes.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (noteText.trim()) addNote.mutate();
              }}
              className="space-y-2"
            >
              <Textarea
                rows={2}
                placeholder="Log observation, limitation, or experiment note…"
                value={noteText}
                onChange={(e) => setNoteText(e.target.value)}
              />
              <Button size="sm" type="submit" disabled={!noteText.trim()}>
                Save note
              </Button>
            </form>
            <ul className="space-y-2 text-xs">
              {project.notes.map((n) => (
                <li key={n.id} className="rounded-lg border border-omega-border bg-omega-bg/60 p-2.5">
                  <p className="text-omega-text whitespace-pre-wrap">{n.content}</p>
                  <div className="mt-1 text-[10px] text-omega-subtle">{formatDate(n.created_at)}</div>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default function ProjectDetailPage() {
  return (
    <AppShell>
      <ProjectDetailContent />
    </AppShell>
  );
}
