"use client";

import React from "react";
import Link from "next/link";
import { FlaskConical, ArrowRight } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";

export default function ScienceLabPage() {
  const features = [
    {
      name: "Research projects & source library",
      status: "implemented",
      desc: "Structured workspaces linking documents, papers, synthetic datasets, and provenance.",
    },
    {
      name: "Falsifiable hypothesis records",
      status: "implemented",
      desc: "Separates human-authored vs AI-assisted proposals with explicit predictions and review states.",
    },
    {
      name: "Reproducibility checklist",
      status: "implemented",
      desc: "Tracks citations, methods, licenses, parameters, limitations, and human review sign-off.",
    },
    {
      name: "Citation-backed report archive",
      status: "implemented",
      desc: "Versioned project reports linked to verified chunk citations and approval gates.",
    },
    {
      name: "External literature API connectors (arXiv / Semantic Scholar)",
      status: "planned",
      desc: "Future read-only literature search adapters requiring explicit rate limits and provenance.",
    },
    {
      name: "Automated statistical hypothesis testing suite",
      status: "planned",
      desc: "Scheduled for a later SciPy / Polars lab release.",
    },
  ];

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-semibold text-omega-text">OMNI Science Lab</h1>
              <StatusBadge status="implemented" />
            </div>
            <p className="mt-1 text-xs text-omega-muted">
              Scientific Discovery Workbench — AI-generated hypotheses are proposals, never verified discoveries without evidence and human review.
            </p>
          </div>
          <Link href="/research">
            <Button size="sm">
              Open Research Projects <ArrowRight className="h-3.5 w-3.5" />
            </Button>
          </Link>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          {features.map((f) => (
            <Card key={f.name}>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <FlaskConical className="h-4 w-4 text-omega-cyan" />
                  {f.name}
                </CardTitle>
                <StatusBadge status={f.status} />
              </CardHeader>
              <CardContent>
                <p className="text-xs text-omega-muted">{f.desc}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
