"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Play } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import {
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Select,
} from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";
import { ExperimentRun } from "@/lib/types";

function LearningLabContent() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [name, setName] = useState("Synthetic Logistic Regression Baseline");
  const [algorithm, setAlgorithm] = useState("logistic_regression");
  const [nSamples, setNSamples] = useState(400);
  const [seed, setSeed] = useState(42);

  const runsQuery = useQuery({
    queryKey: ["experiments", "learning"],
    queryFn: () => apiRequest<ExperimentRun[]>("/experiments?lab=learning"),
  });

  const runMutation = useMutation({
    mutationFn: async () => {
      const created = await apiRequest<ExperimentRun>("/experiments", {
        method: "POST",
        body: {
          name: name.trim(),
          description: "CPU-friendly scikit-learn evaluation on clearly labeled synthetic data.",
          lab: "learning",
          config: { algorithm, n_samples: nSamples, random_seed: seed, n_features: 10 },
        },
      });
      return apiRequest<ExperimentRun>(`/experiments/${created.id}/start`, { method: "POST" });
    },
    onSuccess: () => {
      toast.push("Synthetic benchmark completed and metrics recorded.", "success");
      void queryClient.invalidateQueries({ queryKey: ["experiments"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Run failed.", "error"),
  });

  const chartData = (runsQuery.data ?? [])
    .filter((r) => r.status === "completed")
    .slice(0, 6)
    .reverse()
    .map((r) => {
      const testAcc = r.metrics.find((m) => m.metric_name === "accuracy" && m.split === "test");
      const testF1 = r.metrics.find((m) => m.metric_name === "f1" && m.split === "test");
      return {
        name: r.name.slice(0, 18),
        accuracy: testAcc?.metric_value ?? 0,
        f1: testF1?.metric_value ?? 0,
      };
    });

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-semibold text-omega-text">OMNI Learning Lab</h1>
          <StatusBadge status="implemented" />
        </div>
        <p className="mt-1 text-xs text-omega-muted">
          Reproducible, CPU-friendly tabular ML experiments using synthetic datasets. Large foundation-model training is intentionally excluded from MVP.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Run CPU Tabular Benchmark (Synthetic Dataset)</CardTitle>
          <StatusBadge status="implemented" />
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (name.trim()) runMutation.mutate();
            }}
            className="grid gap-3 md:grid-cols-4 items-end"
          >
            <div className="md:col-span-2">
              <label className="text-[11px] text-omega-subtle block mb-1">Run name</label>
              <Input value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div>
              <label className="text-[11px] text-omega-subtle block mb-1">Algorithm</label>
              <Select value={algorithm} onChange={(e) => setAlgorithm(e.target.value)}>
                <option value="logistic_regression">Logistic Regression</option>
                <option value="knn">k-Nearest Neighbors</option>
              </Select>
            </div>
            <div className="flex gap-2">
              <div>
                <label className="text-[11px] text-omega-subtle block mb-1">Samples</label>
                <Input
                  type="number"
                  min={120}
                  max={2000}
                  value={nSamples}
                  onChange={(e) => setNSamples(Number(e.target.value))}
                />
              </div>
              <div>
                <label className="text-[11px] text-omega-subtle block mb-1">Seed</label>
                <Input
                  type="number"
                  value={seed}
                  onChange={(e) => setSeed(Number(e.target.value))}
                />
              </div>
            </div>
            <div className="md:col-span-4">
              <Button type="submit" disabled={runMutation.isPending}>
                <Play className="h-3.5 w-3.5" />
                {runMutation.isPending ? "Running benchmark…" : "Run benchmark"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {chartData.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Test Metrics Comparison (Real Persisted Runs)</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2942" />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis domain={[0, 1]} stroke="#94a3b8" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0d1323",
                    borderColor: "#2d3c5e",
                    fontSize: 12,
                  }}
                />
                <Legend />
                <Bar dataKey="accuracy" fill="#6366f1" radius={[4, 4, 0, 0]} />
                <Bar dataKey="f1" fill="#22d3ee" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      {/* Roadmap Integrations */}
      <div className="grid gap-3 md:grid-cols-3">
        {[
          { name: "PyTorch / Hugging Face Training", status: "planned", desc: "GPU job queue for fine-tuning experiments." },
          { name: "MLflow Experiment Server", status: "planned", desc: "Optional external artifact tracking backend." },
          { name: "Quantum Simulators (Qiskit / PennyLane)", status: "planned", desc: "Educational statevector examples (classical CPU simulation)." },
        ].map((item) => (
          <Card key={item.name}>
            <CardHeader>
              <CardTitle>{item.name}</CardTitle>
              <StatusBadge status={item.status} />
            </CardHeader>
            <CardContent className="text-xs text-omega-muted">{item.desc}</CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}

export default function LearningLabPage() {
  return (
    <AppShell>
      <LearningLabContent />
    </AppShell>
  );
}
