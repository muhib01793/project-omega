"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/app-shell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiRequest } from "@/lib/api";
import { ProviderStatus } from "@/lib/types";

interface RegistryItem {
  id: string;
  name: string;
  provider: string;
  model_identifier: string;
  version: string;
  capability_status: string;
  capabilities: Record<string, boolean>;
}

function ModelsContent() {
  const providersQuery = useQuery({
    queryKey: ["models"],
    queryFn: () => apiRequest<ProviderStatus[]>("/models"),
  });

  const registryQuery = useQuery({
    queryKey: ["model-registry"],
    queryFn: () => apiRequest<RegistryItem[]>("/model-registry"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-omega-text">Model Registry</h1>
        <p className="mt-0.5 text-xs text-omega-muted">
          Live server-side provider adapter configuration and registered model metadata. API keys are never exposed to the browser.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {(providersQuery.data ?? []).map((p) => (
          <Card key={p.provider}>
            <CardHeader>
              <div>
                <CardTitle>{p.display_name}</CardTitle>
                <p className="mt-0.5 text-[11px] font-mono text-omega-subtle">{p.model}</p>
              </div>
              <StatusBadge status={p.capability_status} />
            </CardHeader>
            <CardContent className="space-y-2 text-xs">
              <div className="flex flex-wrap gap-2">
                {Object.entries(p.capabilities).map(([cap, ok]) => (
                  <span
                    key={cap}
                    className={`rounded-md border px-2 py-0.5 text-[11px] ${
                      ok
                        ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                        : "border-omega-border bg-omega-bg text-omega-subtle"
                    }`}
                  >
                    {cap}: {ok ? "yes" : "no"}
                  </span>
                ))}
              </div>
              <p className="text-omega-muted">{p.setup_hint}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Registered Models & Baselines</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-omega-border text-[11px] uppercase text-omega-subtle">
              <tr>
                <th className="py-2 pr-3">Name</th>
                <th className="py-2 px-3">Provider</th>
                <th className="py-2 px-3">Identifier</th>
                <th className="py-2 px-3">Version</th>
                <th className="py-2 pl-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-omega-border">
              {(registryQuery.data ?? []).map((m) => (
                <tr key={m.id}>
                  <td className="py-2.5 pr-3 font-medium text-omega-text">{m.name}</td>
                  <td className="py-2.5 px-3 text-omega-muted">{m.provider}</td>
                  <td className="py-2.5 px-3 font-mono text-omega-subtle">{m.model_identifier}</td>
                  <td className="py-2.5 px-3 text-omega-subtle">{m.version}</td>
                  <td className="py-2.5 pl-3">
                    <StatusBadge status={m.capability_status} />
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

export default function ModelsPage() {
  return (
    <AppShell>
      <ModelsContent />
    </AppShell>
  );
}
