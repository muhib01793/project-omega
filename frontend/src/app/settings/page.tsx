"use client";

import React, { useEffect, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/app-shell";
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { apiRequest } from "@/lib/api";
import { ProviderStatus } from "@/lib/types";

interface SettingsData {
  display_name: string;
  email: string;
  role: string;
  privacy_settings: {
    allow_model_training_on_data: boolean;
    retain_conversations_days: number;
    redact_prompts_in_audit: boolean;
  };
}

function SettingsContent() {
  const toast = useToast();
  const [displayName, setDisplayName] = useState("");
  const [redactAudit, setRedactAudit] = useState(true);
  const [retentionDays, setRetentionDays] = useState(365);

  const settingsQuery = useQuery({
    queryKey: ["user-settings"],
    queryFn: () => apiRequest<SettingsData>("/users/settings"),
  });

  const modelsQuery = useQuery({
    queryKey: ["models"],
    queryFn: () => apiRequest<ProviderStatus[]>("/models"),
  });

  useEffect(() => {
    if (settingsQuery.data) {
      setDisplayName(settingsQuery.data.display_name);
      setRedactAudit(Boolean(settingsQuery.data.privacy_settings?.redact_prompts_in_audit ?? true));
      setRetentionDays(Number(settingsQuery.data.privacy_settings?.retain_conversations_days ?? 365));
    }
  }, [settingsQuery.data]);

  const saveMutation = useMutation({
    mutationFn: () =>
      apiRequest("/users/settings", {
        method: "PUT",
        body: {
          display_name: displayName.trim(),
          privacy_settings: {
            allow_model_training_on_data: false,
            retain_conversations_days: retentionDays,
            redact_prompts_in_audit: redactAudit,
          },
        },
      }),
    onSuccess: () => toast.push("Settings updated.", "success"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-omega-text">Settings</h1>
        <p className="mt-0.5 text-xs text-omega-muted">
          Account profile, privacy & retention controls, and server-side AI provider diagnostics.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Profile & Data Privacy</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4 max-w-xl text-xs">
          <div>
            <label className="block text-omega-subtle mb-1">Display name</label>
            <Input value={displayName} onChange={(e) => setDisplayName(e.target.value)} />
          </div>
          <div>
            <label className="block text-omega-subtle mb-1">Conversation retention (days)</label>
            <Input
              type="number"
              min={7}
              max={3650}
              value={retentionDays}
              onChange={(e) => setRetentionDays(Number(e.target.value))}
            />
          </div>
          <label className="flex items-center gap-2 text-omega-muted cursor-pointer">
            <input
              type="checkbox"
              checked={redactAudit}
              onChange={(e) => setRedactAudit(e.target.checked)}
            />
            Redact prompts and secrets in audit records
          </label>
          <div className="rounded-lg border border-omega-border bg-omega-bg/60 p-3 text-omega-subtle">
            User documents are <strong>never</strong> used to train models by default. Secrets and
            provider API keys live strictly in the backend <code>.env</code> file.
          </div>
          <Button size="sm" onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending}>
            Save preferences
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Provider Status (Server-Side)</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-xs">
          {(modelsQuery.data ?? []).map((p) => (
            <div
              key={p.provider}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-omega-border bg-omega-bg/60 p-3"
            >
              <div>
                <div className="font-medium text-omega-text">{p.display_name}</div>
                <div className="text-[11px] text-omega-subtle">{p.setup_hint}</div>
              </div>
              <StatusBadge status={p.capability_status} />
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

export default function SettingsPage() {
  return (
    <AppShell>
      <SettingsContent />
    </AppShell>
  );
}
