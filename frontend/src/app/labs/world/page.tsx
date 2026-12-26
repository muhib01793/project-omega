"use client";

import React, { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Play } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button, Card, CardContent, CardHeader, CardTitle, Input, Select } from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";

interface SimResult {
  id: string;
  name: string;
  simulation_type: string;
  description: string;
  series: Record<string, number>[];
  metrics: Record<string, number>;
}

function WorldLabContent() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [simType, setSimType] = useState("lotka_volterra");
  const [name, setName] = useState("Predator-Prey ODE Prototype");
  const [paramR, setParamR] = useState(3.7);
  const [result, setResult] = useState<SimResult | null>(null);

  const simMutation = useMutation({
    mutationFn: () =>
      apiRequest<SimResult>("/labs/world/simulate", {
        method: "POST",
        body: {
          simulation_type: simType,
          name: name.trim(),
          parameters: simType === "logistic_map" ? { r: paramR, x0: 0.2, steps: 60 } : {},
        },
      }),
    onSuccess: (res) => {
      setResult(res);
      toast.push("Simulation completed and stored in experiment registry.", "success");
      void queryClient.invalidateQueries({ queryKey: ["experiments"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Simulation failed.", "error"),
  });

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-semibold text-omega-text">OMNI World Lab</h1>
          <StatusBadge status="experimental" />
        </div>
        <p className="mt-1 text-xs text-omega-muted">
          Deterministic, CPU-only simulation prototypes stored as reproducible experiment runs. Heavy physics engines remain optional future integrations.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Run CPU Simulation</CardTitle>
          <StatusBadge status="experimental" />
        </CardHeader>
        <CardContent className="space-y-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              simMutation.mutate();
            }}
            className="grid gap-3 md:grid-cols-3 items-end"
          >
            <div>
              <label className="text-[11px] text-omega-subtle block mb-1">Simulation model</label>
              <Select value={simType} onChange={(e) => setSimType(e.target.value)}>
                <option value="lotka_volterra">Lotka-Volterra Predator-Prey ODE</option>
                <option value="logistic_map">1D Logistic Map (Chaos Dynamics)</option>
                <option value="watts_strogatz_graph">Watts-Strogatz Small-World Graph</option>
              </Select>
            </div>
            <div>
              <label className="text-[11px] text-omega-subtle block mb-1">Run name</label>
              <Input value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            {simType === "logistic_map" ? (
              <div>
                <label className="text-[11px] text-omega-subtle block mb-1">Parameter r (0–4)</label>
                <Input
                  type="number"
                  step="0.05"
                  min={0}
                  max={4}
                  value={paramR}
                  onChange={(e) => setParamR(Number(e.target.value))}
                />
              </div>
            ) : (
              <div />
            )}
            <div className="md:col-span-3">
              <Button type="submit" disabled={simMutation.isPending}>
                <Play className="h-3.5 w-3.5" />
                {simMutation.isPending ? "Simulating…" : "Run simulation"}
              </Button>
            </div>
          </form>

          {result && (
            <div className="space-y-3 pt-2 border-t border-omega-border">
              <p className="text-xs text-omega-muted">{result.description}</p>
              <div className="flex flex-wrap gap-3">
                {Object.entries(result.metrics).map(([k, v]) => (
                  <div key={k} className="rounded-lg border border-omega-border bg-omega-bg px-3 py-1.5 text-xs">
                    <span className="text-omega-subtle">{k}: </span>
                    <span className="font-mono font-semibold text-omega-cyan">{v}</span>
                  </div>
                ))}
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  {result.simulation_type === "watts_strogatz_graph" ? (
                    <BarChart data={result.series}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e2942" />
                      <XAxis dataKey="degree" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} />
                      <Tooltip contentStyle={{ backgroundColor: "#0d1323", borderColor: "#2d3c5e" }} />
                      <Bar dataKey="count" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  ) : (
                    <LineChart data={result.series}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e2942" />
                      <XAxis dataKey="step" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} />
                      <Tooltip contentStyle={{ backgroundColor: "#0d1323", borderColor: "#2d3c5e" }} />
                      <Legend />
                      {result.simulation_type === "logistic_map" ? (
                        <Line type="monotone" dataKey="x" stroke="#22d3ee" dot={false} strokeWidth={2} />
                      ) : (
                        <>
                          <Line type="monotone" dataKey="prey" stroke="#22d3ee" dot={false} strokeWidth={2} />
                          <Line type="monotone" dataKey="predator" stroke="#8b5cf6" dot={false} strokeWidth={2} />
                        </>
                      )}
                    </LineChart>
                  )}
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-3 md:grid-cols-3">
        {[
          { name: "Gymnasium / MuJoCo", status: "planned", desc: "Optional RL & physics simulation connector." },
          { name: "ROS 2 Robotics Bridge", status: "unavailable", desc: "Requires local robotics stack and hardware setup." },
          { name: "NVIDIA Isaac Sim / Unity / Unreal", status: "unavailable", desc: "Requires dedicated GPU runtime and external engine licenses." },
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

export default function WorldLabPage() {
  return (
    <AppShell>
      <WorldLabContent />
    </AppShell>
  );
}
