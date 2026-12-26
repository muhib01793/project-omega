"use client";

import React, { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Eye, Upload } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";

interface ImageInspectionResult {
  status: string;
  capability_status: string;
  image_metadata: {
    filename: string;
    format: string;
    mime_type: string;
    width: number;
    height: number;
    color_mode: string;
    size_bytes: number;
  };
  analysis: string | null;
  note?: string;
  provider?: string;
  model?: string;
}

function PerceptionLabContent() {
  const toast = useToast();
  const [file, setFile] = useState<File | null>(null);
  const [prompt, setPrompt] = useState("Describe the observable visual contents objectively.");
  const [result, setResult] = useState<ImageInspectionResult | null>(null);

  const inspectMutation = useMutation({
    mutationFn: async () => {
      if (!file) throw new Error("Choose an image first.");
      const form = new FormData();
      form.append("file", file);
      form.append("prompt", prompt);
      return apiRequest<ImageInspectionResult>("/labs/perception/analyze-image", {
        method: "POST",
        body: form,
        isFormData: true,
      });
    },
    onSuccess: (res) => {
      setResult(res);
      toast.push(
        res.analysis ? "Image analyzed via vision provider." : "Image metadata validated (no vision key configured).",
        "info"
      );
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Image check failed.", "error"),
  });

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-semibold text-omega-text">OMNI Perception Lab</h1>
          <StatusBadge status="experimental" />
        </div>
        <p className="mt-1 text-xs text-omega-muted">
          Validates PNG/JPEG/WEBP files safely and runs multimodal analysis only when a vision-capable provider (Gemini or OpenAI) is configured server-side.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Eye className="h-4 w-4 text-omega-cyan" /> Image Validation & Optional Vision Analysis
          </CardTitle>
          <StatusBadge status="experimental" />
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 md:grid-cols-2">
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="text-xs text-omega-muted file:mr-3 file:rounded-lg file:border-0 file:bg-omega-elevated file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-omega-text"
            />
            <Input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Vision prompt" />
          </div>
          <Button size="sm" disabled={!file || inspectMutation.isPending} onClick={() => inspectMutation.mutate()}>
            <Upload className="h-3.5 w-3.5" />
            {inspectMutation.isPending ? "Inspecting…" : "Validate & Analyze"}
          </Button>

          {result && (
            <div className="rounded-lg border border-omega-border bg-omega-bg/70 p-4 space-y-2 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-omega-text">{result.image_metadata.filename}</span>
                <StatusBadge status={result.capability_status} />
              </div>
              <div className="text-omega-subtle font-mono">
                {result.image_metadata.format} · {result.image_metadata.width}×{result.image_metadata.height} · mode{" "}
                {result.image_metadata.color_mode} · {result.image_metadata.size_bytes} bytes
              </div>
              {result.analysis ? (
                <p className="pt-2 text-omega-text whitespace-pre-wrap">{result.analysis}</p>
              ) : (
                <p className="pt-2 text-amber-200">{result.note}</p>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-3 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Speech-to-Text & Audio Transcription</CardTitle>
            <StatusBadge status="planned" />
          </CardHeader>
          <CardContent className="text-xs text-omega-muted">
            Audio adapter interface exists in the backend (`SpeechProvider`); provider integration is planned for a later milestone.
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Video Frame Analysis</CardTitle>
            <StatusBadge status="planned" />
          </CardHeader>
          <CardContent className="text-xs text-omega-muted">
            Deferred until dedicated video processing limits and storage backends are deployed.
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default function PerceptionLabPage() {
  return (
    <AppShell>
      <PerceptionLabContent />
    </AppShell>
  );
}
