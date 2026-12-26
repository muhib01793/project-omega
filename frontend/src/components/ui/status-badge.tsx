import React from "react";
import { cn } from "@/lib/utils";
import { CapabilityStatus } from "@/lib/types";

const LABEL_MAP: Record<CapabilityStatus, string> = {
  implemented: "Implemented",
  experimental: "Experimental",
  planned: "Planned",
  unavailable: "Unavailable",
};

const STYLE_MAP: Record<CapabilityStatus, string> = {
  implemented: "border-emerald-500/35 bg-emerald-500/10 text-emerald-300",
  experimental: "border-amber-500/35 bg-amber-500/10 text-amber-300",
  planned: "border-indigo-500/35 bg-indigo-500/10 text-indigo-300",
  unavailable: "border-slate-500/35 bg-slate-500/10 text-slate-300",
};

export function StatusBadge({
  status,
  className,
}: {
  status: CapabilityStatus | string;
  className?: string;
}) {
  const raw = status.toLowerCase();
  if (raw === "implemented" || raw === "experimental" || raw === "planned" || raw === "unavailable") {
    return (
      <span
        className={cn(
          "inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium tracking-wide",
          STYLE_MAP[raw],
          className
        )}
      >
        {LABEL_MAP[raw]}
      </span>
    );
  }
  // Workflow state badge fallback
  const workflowColor =
    raw === "completed" ||
    raw === "indexed" ||
    raw === "ok" ||
    raw === "resolved" ||
    raw === "approved"
      ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
      : raw === "waiting_for_approval" ||
          raw === "pending" ||
          raw === "processing" ||
          raw === "running"
        ? "border-cyan-500/35 bg-cyan-500/10 text-cyan-300"
        : raw === "failed" ||
            raw === "cancelled" ||
            raw === "rejected" ||
            raw === "critical" ||
            raw === "high"
          ? "border-rose-500/35 bg-rose-500/10 text-rose-300"
          : "border-omega-borderStrong bg-omega-elevated text-omega-muted";

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium capitalize",
        workflowColor,
        className
      )}
    >
      {status.replaceAll("_", " ")}
    </span>
  );
}
