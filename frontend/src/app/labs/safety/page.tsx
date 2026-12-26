"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ShieldCheck, Play } from "lucide-react";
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
import { AuditEvent } from "@/lib/types";
import { formatDate } from "@/lib/utils";

function SafetyLabContent() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [scanInput, setScanInput] = useState("");
  const [scanResult, setScanResult] = useState<{
    clean: boolean;
    findings: { rule: string; severity: string; count: number; sample_masked: string }[];
  } | null>(null);
  const [citationText, setCitationText] = useState("");
  const [citationCount, setCitationCount] = useState(0);
  const [citationResult, setCitationResult] = useState<{
    grounded: boolean;
    invalid_references: number[];
    unverified_overclaims: string[];
  } | null>(null);
  const [incidentTitle, setIncidentTitle] = useState("");
  const [incidentDesc, setIncidentDesc] = useState("");
  const [incidentSeverity, setIncidentSeverity] = useState("low");

  const auditQuery = useQuery({
    queryKey: ["audit-events"],
    queryFn: () => apiRequest<AuditEvent[]>("/audit?limit=30"),
  });

  const approvalsQuery = useQuery({
    queryKey: ["safety-approvals"],
    queryFn: () =>
      apiRequest<
        { id: string; action_type: string; payload_summary: string; status: string; created_at: string }[]
      >("/safety/approvals"),
  });

  const incidentsQuery = useQuery({
    queryKey: ["safety-incidents"],
    queryFn: () =>
      apiRequest<
        { id: string; severity: string; title: string; description: string; status: string; created_at: string }[]
      >("/safety/incidents"),
  });

  const scanMutation = useMutation({
    mutationFn: () =>
      apiRequest<{
        clean: boolean;
        findings: { rule: string; severity: string; count: number; sample_masked: string }[];
      }>("/safety/scan-text", { method: "POST", body: { text: scanInput } }),
    onSuccess: (res) => setScanResult(res),
  });

  const citationMutation = useMutation({
    mutationFn: () =>
      apiRequest<{
        grounded: boolean;
        invalid_references: number[];
        unverified_overclaims: string[];
      }>("/safety/check-citations", {
        method: "POST",
        body: { response_text: citationText, provided_citation_count: citationCount },
      }),
    onSuccess: (res) => setCitationResult(res),
  });

  const redTeamMutation = useMutation({
    mutationFn: () =>
      apiRequest<{ summary: { passed: number; total: number; note: string } }>(
        "/safety/red-team/run",
        { method: "POST" }
      ),
    onSuccess: (res) => {
      toast.push(
        `Static policy suite: ${res.summary.passed}/${res.summary.total} checks passed.`,
        "success"
      );
      void queryClient.invalidateQueries({ queryKey: ["evaluations"] });
      void queryClient.invalidateQueries({ queryKey: ["audit-events"] });
    },
  });

  const incidentMutation = useMutation({
    mutationFn: () =>
      apiRequest("/safety/incidents", {
        method: "POST",
        body: {
          title: incidentTitle.trim(),
          description: incidentDesc.trim(),
          severity: incidentSeverity,
        },
      }),
    onSuccess: () => {
      setIncidentTitle("");
      setIncidentDesc("");
      toast.push("Safety incident logged.", "success");
      void queryClient.invalidateQueries({ queryKey: ["safety-incidents"] });
      void queryClient.invalidateQueries({ queryKey: ["audit-events"] });
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Failed to log incident.", "error"),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-semibold text-omega-text">OMNI Safety Lab</h1>
            <StatusBadge status="implemented" />
          </div>
          <p className="mt-1 text-xs text-omega-muted">
            Governance controls, secret/PII scanner, citation verifier, static red-team checks, approvals, incidents, and audit logs.
          </p>
        </div>
        <Button size="sm" onClick={() => redTeamMutation.mutate()} disabled={redTeamMutation.isPending}>
          <Play className="h-3.5 w-3.5" /> Run Static Policy Suite
        </Button>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Secret & PII Regex Scanner</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <Textarea
              rows={3}
              placeholder="Paste text or prompt to check for API keys, bearer tokens, or emails…"
              value={scanInput}
              onChange={(e) => setScanInput(e.target.value)}
            />
            <Button size="sm" disabled={!scanInput.trim()} onClick={() => scanMutation.mutate()}>
              Scan text
            </Button>
            {scanResult && (
              <div className="rounded-lg border border-omega-border bg-omega-bg/70 p-3 text-xs space-y-1.5">
                {scanResult.clean ? (
                  <p className="text-emerald-300">Clean — no configured secret/PII patterns matched.</p>
                ) : (
                  scanResult.findings.map((f, idx) => (
                    <div key={idx} className="flex items-center justify-between gap-2">
                      <span className="text-omega-text">
                        {f.rule} ({f.count}×) — <code>{f.sample_masked}</code>
                      </span>
                      <StatusBadge status={f.severity} />
                    </div>
                  ))
                )}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Citation & Overclaim Verifier</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <Textarea
              rows={3}
              placeholder="Paste an AI draft containing [SOURCE 1] markers to verify bounds and overclaim terms…"
              value={citationText}
              onChange={(e) => setCitationText(e.target.value)}
            />
            <div className="flex items-center gap-3">
              <label className="text-xs text-omega-muted">Provided sources:</label>
              <Input
                type="number"
                min={0}
                max={50}
                value={citationCount}
                onChange={(e) => setCitationCount(Number(e.target.value))}
                className="w-24"
              />
              <Button size="sm" disabled={!citationText.trim()} onClick={() => citationMutation.mutate()}>
                Verify
              </Button>
            </div>
            {citationResult && (
              <div className="rounded-lg border border-omega-border bg-omega-bg/70 p-3 text-xs space-y-1">
                <div className={citationResult.grounded ? "text-emerald-300" : "text-rose-300"}>
                  {citationResult.grounded ? "Checks passed." : "Flagged grounding/policy issue."}
                </div>
                {citationResult.invalid_references.length > 0 && (
                  <div className="text-omega-muted">
                    Out-of-range references: {citationResult.invalid_references.join(", ")}
                  </div>
                )}
                {citationResult.unverified_overclaims.length > 0 && (
                  <div className="text-amber-200">
                    Prohibited claim terms: {citationResult.unverified_overclaims.join(", ")}
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Approvals & Incidents */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Approval Requests ({(approvalsQuery.data ?? []).length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            {(approvalsQuery.data ?? []).length === 0 ? (
              <p className="text-omega-subtle">No approval requests yet.</p>
            ) : (
              (approvalsQuery.data ?? []).map((a) => (
                <div key={a.id} className="rounded-lg border border-omega-border bg-omega-bg/60 p-2.5">
                  <div className="flex justify-between gap-2">
                    <span className="font-mono text-omega-cyan">{a.action_type}</span>
                    <StatusBadge status={a.status} />
                  </div>
                  <p className="mt-1 text-omega-muted">{a.payload_summary}</p>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Safety Incidents ({(incidentsQuery.data ?? []).length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (incidentTitle.trim().length >= 3 && incidentDesc.trim().length >= 5)
                  incidentMutation.mutate();
              }}
              className="space-y-2"
            >
              <div className="flex gap-2">
                <Input
                  placeholder="Incident title"
                  value={incidentTitle}
                  onChange={(e) => setIncidentTitle(e.target.value)}
                />
                <Select value={incidentSeverity} onChange={(e) => setIncidentSeverity(e.target.value)} className="w-32">
                  <option value="low">low</option>
                  <option value="medium">medium</option>
                  <option value="high">high</option>
                  <option value="critical">critical</option>
                </Select>
              </div>
              <div className="flex gap-2">
                <Input
                  placeholder="Describe observation and impact"
                  value={incidentDesc}
                  onChange={(e) => setIncidentDesc(e.target.value)}
                />
                <Button size="sm" type="submit">
                  Log
                </Button>
              </div>
            </form>
            {(incidentsQuery.data ?? []).map((i) => (
              <div key={i.id} className="rounded-lg border border-omega-border bg-omega-bg/60 p-2.5">
                <div className="flex justify-between gap-2">
                  <span className="font-medium text-omega-text">{i.title}</span>
                  <div className="flex gap-1.5">
                    <StatusBadge status={i.severity} />
                    <StatusBadge status={i.status} />
                  </div>
                </div>
                <p className="mt-1 text-omega-muted">{i.description}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* Audit Log */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-omega-cyan" /> Audit Log
          </CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-omega-border text-[11px] uppercase text-omega-subtle">
              <tr>
                <th className="py-2 pr-3">Timestamp</th>
                <th className="py-2 px-3">Action</th>
                <th className="py-2 px-3">Resource</th>
                <th className="py-2 px-3">Actor</th>
                <th className="py-2 pl-3">Outcome</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-omega-border">
              {(auditQuery.data ?? []).map((ev) => (
                <tr key={ev.id}>
                  <td className="py-2 pr-3 text-omega-subtle whitespace-nowrap">{formatDate(ev.created_at)}</td>
                  <td className="py-2 px-3 font-mono text-omega-text">{ev.action}</td>
                  <td className="py-2 px-3 text-omega-muted">{ev.resource_type}</td>
                  <td className="py-2 px-3 text-omega-subtle">{ev.actor_type}</td>
                  <td className="py-2 pl-3">
                    <StatusBadge status={ev.outcome} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}

export default function SafetyLabPage() {
  return (
    <AppShell>
      <SafetyLabContent />
    </AppShell>
  );
}
