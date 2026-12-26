"use client";

import React from "react";
import { Button } from "./primitives";

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "Confirm delete",
  onConfirm,
  onCancel,
  busy = false,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  onConfirm: () => void;
  onCancel: () => void;
  busy?: boolean;
}) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-dialog-title"
    >
      <div className="w-full max-w-md rounded-xl border border-omega-borderStrong bg-omega-surface p-5 shadow-2xl">
        <h3 id="confirm-dialog-title" className="text-base font-semibold text-omega-text">
          {title}
        </h3>
        <p className="mt-2 text-sm text-omega-muted">{description}</p>
        <div className="mt-5 flex justify-end gap-2">
          <Button variant="secondary" size="sm" onClick={onCancel} disabled={busy}>
            Cancel
          </Button>
          <Button variant="danger" size="sm" onClick={onConfirm} disabled={busy}>
            {busy ? "Processing…" : confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}
