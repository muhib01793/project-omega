"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, Plus } from "lucide-react";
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
} from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";
import { ExperimentRun } from "@/lib/types";
import { formatDate } from "@/lib/utils";

function ExperimentsContent() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [labFilter, setLabFilter] = useState("");
  const [name, setName] = useState("");
  const [lab, setLab] = useState("learning");
  const [metricRunId, setMetricRunId] = useState("");
  const [metricName, setMetricName] = useState("accuracy");
  const [metricValue, setMetricValue] = useState("0.85");

  const { data, isLoading } = useQuery({
    queryKey: ["experiments", labFilter],
    queryFn: () =>
      apiRequest<ExperimentRun[]>(`/experiments${labFilter ? `?lab=${labFilter}` : ""}`),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiRequest("/experiments", {
        method: "POST",
        body: { name: name.trim(), lab, config: { manual: true } },
      }),
    onSuccess: () => {
      setName("");
      toast.push("Experiment record created.", "success");
      void queryClient.invalidateQueries({ queryKey: ["experiments"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Create failed.", "error"),
  });

  const metricMutation = useMutation({
    mutationFn: () =>
      apiRequest(`/experiments/${metricRunId}/metrics`, {
        method: "POST",
        body: { metric_name: metricName.trim(), metric_value: Number(metricValue), split: "test" },
      }),
    onSuccess: () => {
      toast.push("Metric saved.", "success");
      void queryClient.invalidateQueries({ queryKey: ["experiments"] });
    },
  });

  const runs = data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-omega-text">Experiments Registry</h1>
          <p className="mt-0.5 text-xs text-omega-muted">
            Reproducible run metadata, parameters, code versions, and persisted metrics across labs.
          </p>
        </div>
        <Select value={labFilter} onChange={(e) => setLabFilter(e.target.value)} className="w-40">
          <option value="">All labs</option>
          <option value="learning">Learning Lab</option>
          <option value="world">World Lab</option>
          <option value="science">Science Lab</option>
          <option value="safety">Safety Lab</option>
        </Select>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Create Experiment Record</CardTitle>
          </CardHeader>
          <CardContent>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (name.trim().length >= 2) createMutation.mutate();
              }}
              className="flex flex-wrap sm:flex-nowrap gap-2"
            >
              <Input
                placeholder="Experiment name"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
              <Select value={lab} onChange={(e) => setLab(e.target.value)} className="w-36">
                <option value="learning">learning</option>
                <option value="world">world</option>
                <option value="science">science</option>
                <option value="safety">safety</option>
              </Select>
              <Button size="sm" type="submit" disabled={name.trim().length < 2}>
                <Plus className="h-3.5 w-3.5" /> Create
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Log Metric to Experiment</CardTitle>
          </CardHeader>
          <CardContent>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (metricRunId && metricName.trim()) metricMutation.mutate();
              }}
              className="flex flex-wrap sm:flex-nowrap gap-2"
            >
              <Select value={metricRunId} onChange={(e) => setMetricRunId(e.target.value)}>
                <option value="">Select run…</option>
                {runs.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </Select>
              <Input
                placeholder="Metric"
                value={metricName}
                onChange={(e) => setMetricName(e.target.value)}
                className="w-28"
              />
              <Input
                type="number"
                step="any"
                value={metricValue}
                onChange={(e) => setMetricValue(e.target.value)}
                className="w-24"
              />
              <Button size="sm" type="submit" disabled={!metricRunId}>
                Save
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>

      {isLoading ? (
        <p className="text-xs text-omega-muted">Loading experiments…</p>
      ) : runs.length === 0 ? (
        <EmptyState
          icon={<Activity className="h-8 w-8" />}
          title="No experiments recorded"
          description="Create an experiment above, or run a benchmark in Learning Lab / simulation in World Lab."
        />
      ) : (
        <Card>
          <CardContent className="p-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-omega-border text-[11px] uppercase text-omega-subtle">
                <tr>
                  <th className="py-2 pr-3">Name</th>
                  <th className="py-2 px-3">Lab</th>
                  <th className="py-2 px-3">Status</th>
                  <th className="py-2 px-3">Metrics</th>
                  <th className="py-2 px-3">Version</th>
                  <th className="py-2 pl-3">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-omega-border">
                {runs.map((r) => (
                  <tr key={r.id}>
                    <td className="py-2.5 pr-3 font-medium text-omega-text">{r.name}</td>
                    <td className="py-2.5 px-3 capitalize text-omega-muted">{r.lab}</td>
                    <td className="py-2.5 px-3">
                      <StatusBadge status={r.status} />
                    </td>
                    <td className="py-2.5 px-3 font-mono text-[11px] text-omega-cyan">
                      {r.metrics.length === 0
                        ? "—"
                        : r.metrics
                            .slice(0, 4)
                            .map((m) => `${m.metric_name}(${m.split})=${m.metric_value}`)
                            .join(" · ")}
                    </td>
                    <td className="py-2.5 px-3 text-omega-subtle">{r.code_version}</td>
                    <td className="py-2.5 pl-3 text-omega-subtle whitespace-nowrap">
                      {formatDate(r.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

export default function ExperimentsPage() {
  return (
    <AppShell>
      <ExperimentsContent />
    </AppShell>
  );
}
