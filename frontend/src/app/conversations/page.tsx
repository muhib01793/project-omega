"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2, MessageSquare } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button, Card, CardContent, EmptyState } from "@/components/ui/primitives";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";
import { ConversationSummary } from "@/lib/types";
import { formatDate } from "@/lib/utils";

function ConversationsContent() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [deleteTarget, setDeleteTarget] = useState<ConversationSummary | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["conversations"],
    queryFn: () => apiRequest<ConversationSummary[]>("/conversations"),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiRequest(`/conversations/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      toast.push("Conversation deleted.", "success");
      setDeleteTarget(null);
      void queryClient.invalidateQueries({ queryKey: ["conversations"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => {
      toast.push(err instanceof ApiError ? err.message : "Delete failed.", "error");
    },
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-omega-text">Conversations</h1>
          <p className="mt-0.5 text-xs text-omega-muted">
            Persisted research chats owned exclusively by your account.
          </p>
        </div>
        <Link href="/workspace">
          <Button size="sm">New chat</Button>
        </Link>
      </div>

      <Card>
        <CardContent className="p-4">
          {isLoading ? (
            <p className="text-xs text-omega-muted">Loading conversations…</p>
          ) : (data ?? []).length === 0 ? (
            <EmptyState
              icon={<MessageSquare className="h-8 w-8" />}
              title="No conversations saved"
              description="Open the AI Workspace to start a conversation."
            />
          ) : (
            <ul className="divide-y divide-omega-border">
              {(data ?? []).map((c) => (
                <li key={c.id} className="flex items-center justify-between gap-3 py-3">
                  <Link href={`/workspace?conversation=${c.id}`} className="min-w-0 flex-1 group">
                    <div className="truncate text-sm font-medium text-omega-text group-hover:text-omega-cyan">
                      {c.title}
                    </div>
                    <div className="text-[11px] text-omega-subtle">
                      {c.message_count} message(s) · Updated {formatDate(c.updated_at)}
                    </div>
                  </Link>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => setDeleteTarget(c)}
                    aria-label={`Delete ${c.title}`}
                  >
                    <Trash2 className="h-4 w-4 text-rose-300" />
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete conversation?"
        description={`This permanently removes "${deleteTarget?.title ?? ""}" and all persisted messages/citations.`}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => deleteTarget && deleteMutation.mutate(deleteTarget.id)}
        busy={deleteMutation.isPending}
      />
    </div>
  );
}

export default function ConversationsPage() {
  return (
    <AppShell>
      <ConversationsContent />
    </AppShell>
  );
}
