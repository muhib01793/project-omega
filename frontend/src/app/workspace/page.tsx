
"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, Plus, Send, AlertTriangle, Sparkles } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import {
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  Textarea,
} from "@/components/ui/primitives";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";
import {
  ChatMessage,
  Citation,
  ConversationDetail,
  ConversationSummary,
  DocumentItem,
  ProviderStatus,
} from "@/lib/types";
import { cn, formatDate } from "@/lib/utils";

function WorkspaceInner() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const queryClient = useQueryClient();
  const toast = useToast();

  const initialConv = searchParams.get("conversation");

  const [selectedConvId, setSelectedConvId] = useState<string | null>(initialConv);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [prompt, setPrompt] = useState("");
  const [useRag, setUseRag] = useState(true);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [activeCitations, setActiveCitations] = useState<Citation[]>([]);
  const [lastWarnings, setLastWarnings] = useState<string[]>([]);

  useEffect(() => {
    setSelectedConvId(initialConv);
    setMessages([]);
    setActiveCitations([]);
    setLastWarnings([]);
  }, [initialConv]);

  const modelsQuery = useQuery({
    queryKey: ["models"],
    queryFn: () => apiRequest<ProviderStatus[]>("/models"),
  });

  const convsQuery = useQuery({
    queryKey: ["conversations"],
    queryFn: () => apiRequest<ConversationSummary[]>("/conversations"),
  });

  const docsQuery = useQuery({
    queryKey: ["documents"],
    queryFn: () => apiRequest<DocumentItem[]>("/documents"),
  });

  const detailQuery = useQuery({
    queryKey: ["conversation", selectedConvId],
    queryFn: () =>
      apiRequest<ConversationDetail>(`/conversations/${selectedConvId}`),
    enabled: Boolean(selectedConvId),
  });

  useEffect(() => {
    if (detailQuery.data && detailQuery.data.id === selectedConvId) {
      setMessages(detailQuery.data.messages);

      const lastWithCitations = [...detailQuery.data.messages]
        .reverse()
        .find((m) => m.citations && m.citations.length > 0);

      setActiveCitations(lastWithCitations?.citations ?? []);
    }
  }, [detailQuery.data, selectedConvId]);

  const sendMutation = useMutation({
    mutationFn: () =>
      apiRequest<{
        conversation_id: string;
        user_message: ChatMessage;
        assistant_message: ChatMessage;
        rag_used: boolean;
        supporting_sources_found: boolean;
        is_offline_test: boolean;
        warnings: string[];
      }>("/chat/completions", {
        method: "POST",
        body: {
          conversation_id: selectedConvId,
          message: prompt.trim(),
          use_rag: useRag,
          document_ids: selectedDocIds.length > 0 ? selectedDocIds : null,
        },
      }),

    onSuccess: (res) => {
      setPrompt("");
      setSelectedConvId(res.conversation_id);

      router.replace(`/workspace?conversation=${res.conversation_id}`);

      setMessages((prev) => [
        ...prev,
        res.user_message,
        res.assistant_message,
      ]);

      setActiveCitations(res.assistant_message.citations);
      setLastWarnings(res.warnings);

      void queryClient.invalidateQueries({ queryKey: ["conversations"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },

    onError: (err) => {
      toast.push(
        err instanceof ApiError ? err.message : "Failed to send message.",
        "error"
      );
    },
  });

  const indexedDocs = (docsQuery.data ?? []).filter(
    (d) => d.status === "indexed"
  );

  const activeChatProvider = (modelsQuery.data ?? []).find(
    (p) => p.capabilities.chat && p.active
  );

  const toggleDoc = (id: string) => {
    setSelectedDocIds((prev) =>
      prev.includes(id)
        ? prev.filter((item) => item !== id)
        : [...prev, id]
    );
  };

  const startNewChat = () => {
    if (sendMutation.isPending) {
      toast.push("Please wait for the current message to finish.", "info");
      return;
    }

    setSelectedConvId(null);
    setMessages([]);
    setPrompt("");
    setActiveCitations([]);
    setLastWarnings([]);
    setSelectedDocIds([]);

    router.replace("/workspace");
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    if (!prompt.trim() || sendMutation.isPending) return;

    sendMutation.mutate();
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-omega-text">
            AI Workspace
          </h1>
          <p className="mt-0.5 text-xs text-omega-muted">
            Provider-abstracted research chat with optional citation-grounded RAG retrieval.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {activeChatProvider ? (
            <div className="inline-flex items-center gap-2 rounded-full border border-omega-borderStrong bg-omega-surface px-3 py-1 text-xs">
              <span className="text-omega-muted">
                {activeChatProvider.display_name}
              </span>
              <StatusBadge status={activeChatProvider.capability_status} />
            </div>
          ) : (
            <StatusBadge status="unavailable" />
          )}

          <Button
            size="sm"
            variant="secondary"
            onClick={startNewChat}
            disabled={sendMutation.isPending}
          >
            <Plus className="h-3.5 w-3.5" />
            New chat
          </Button>
        </div>
      </div>

      {!activeChatProvider && (
        <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/35 bg-amber-500/10 p-3 text-xs text-amber-200">
          <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
          <div>
            <strong>No LLM provider is active.</strong> Configure{" "}
            <code>LLM_PROVIDER</code> (<code>gemini</code>, <code>openai</code>,
            or <code>ollama</code>) and credentials in backend{" "}
            <code>.env</code>, or set <code>ALLOW_DEMO_PROVIDER=true</code> for
            deterministic offline RAG citation testing.
          </div>
        </div>
      )}

      {activeChatProvider?.provider === "offline-test" && (
        <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/35 bg-amber-500/10 p-3 text-xs text-amber-200">
          <Sparkles className="h-4 w-4 shrink-0 mt-0.5" />
          <div>
            <strong>Deterministic Offline Test Mode active (Not an LLM).</strong>{" "}
            Responses echo verbatim retrieved chunks to verify RAG citations
            and persistence without external API keys.
          </div>
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-[240px_1fr_290px] items-start">
        <Card className="hidden lg:block">
          <CardHeader>
            <CardTitle>History</CardTitle>
          </CardHeader>

          <CardContent className="space-y-1 max-h-[540px] overflow-y-auto">
            {(convsQuery.data ?? []).length === 0 ? (
              <p className="text-xs text-omega-subtle py-2">
                No saved conversations yet.
              </p>
            ) : (
              (convsQuery.data ?? []).map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => {
                    setSelectedConvId(c.id);
                    setPrompt("");
                    setMessages([]);
                    setActiveCitations([]);
                    setLastWarnings([]);
                    router.replace(`/workspace?conversation=${c.id}`);
                  }}
                  className={cn(
                    "w-full text-left rounded-lg px-2.5 py-2 text-xs transition border",
                    selectedConvId === c.id
                      ? "bg-omega-indigo/20 border-omega-indigo/35 text-omega-text"
                      : "border-transparent text-omega-muted hover:bg-omega-elevated hover:text-omega-text"
                  )}
                >
                  <div className="truncate font-medium">{c.title}</div>
                  <div className="text-[10px] text-omega-subtle mt-0.5">
                    {c.message_count} msgs · {formatDate(c.updated_at)}
                  </div>
                </button>
              ))
            )}
          </CardContent>
        </Card>

        <Card className="flex flex-col min-h-[560px]">
          <CardContent className="flex-1 overflow-y-auto p-4 space-y-4 max-h-[500px]">
            {messages.length === 0 ? (
              <EmptyState
                title="Start a grounded research conversation"
                description="Ask a question below. Toggle RAG grounding on to search your indexed documents and surface page/chunk citations."
              />
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className={cn(
                    "rounded-xl p-3.5 text-sm leading-relaxed border",
                    m.role === "user"
                      ? "ml-6 bg-omega-indigo/15 border-omega-indigo/30 text-omega-text"
                      : "mr-6 bg-omega-bg/80 border-omega-border text-omega-text"
                  )}
                >
                  <div className="mb-1.5 flex items-center justify-between gap-2 text-[11px] text-omega-subtle">
                    <span className="font-semibold uppercase tracking-wide">
                      {m.role === "user" ? "You" : m.provider || "Assistant"}
                    </span>

                    <div className="flex items-center gap-2">
                      {m.model && (
                        <span className="font-mono">{m.model}</span>
                      )}
                      {m.token_usage?.total_tokens ? (
                        <span>{m.token_usage.total_tokens} tok</span>
                      ) : null}
                    </div>
                  </div>

                  <div className="whitespace-pre-wrap break-words text-[13px]">
                    {m.content}
                  </div>

                  {m.citations && m.citations.length > 0 && (
                    <button
                      type="button"
                      onClick={() => setActiveCitations(m.citations)}
                      className="mt-2.5 inline-flex items-center gap-1.5 rounded-full border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-0.5 text-[11px] text-cyan-200 hover:bg-cyan-500/20"
                    >
                      <BookOpen className="h-3 w-3" />
                      {m.citations.length} source citation(s)
                    </button>
                  )}
                </div>
              ))
            )}

            {lastWarnings.length > 0 && (
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-[11px] text-amber-200">
                {lastWarnings.map((w, idx) => (
                  <div key={idx}>{w}</div>
                ))}
              </div>
            )}
          </CardContent>

          <form
            onSubmit={handleSubmit}
            className="border-t border-omega-border p-3 space-y-2.5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <label className="inline-flex items-center gap-2 text-omega-muted cursor-pointer">
                <input
                  type="checkbox"
                  checked={useRag}
                  onChange={(e) => setUseRag(e.target.checked)}
                  className="rounded border-omega-borderStrong bg-omega-bg text-omega-indigo"
                />
                Ground answer in indexed documents (RAG)
              </label>

              <span className="text-[11px] text-omega-subtle">
                {indexedDocs.length} indexed doc(s) available
              </span>
            </div>

            <div className="flex gap-2">
              <Textarea
                rows={2}
                placeholder="Ask a research question or query your uploaded documents..."
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                onKeyDown={(e) => {
                  if (
                    e.key === "Enter" &&
                    (e.ctrlKey || e.metaKey) &&
                    prompt.trim() &&
                    !sendMutation.isPending
                  ) {
                    e.preventDefault();
                    sendMutation.mutate();
                  }
                }}
              />

              <Button
                type="submit"
                disabled={!prompt.trim() || sendMutation.isPending}
                className="self-end h-10"
                aria-label="Send message"
              >
                <Send className="h-4 w-4" />
              </Button>
            </div>

            <p className="text-[10px] text-omega-subtle">
              Tip: Press Ctrl+Enter to send. Verify generated claims against cited source excerpts.
            </p>
          </form>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Document Filter</CardTitle>
            </CardHeader>

            <CardContent className="space-y-1.5 max-h-44 overflow-y-auto">
              {indexedDocs.length === 0 ? (
                <p className="text-xs text-omega-subtle">
                  No indexed documents yet. Upload PDF/TXT/MD under Documents & Knowledge.
                </p>
              ) : (
                indexedDocs.map((d) => (
                  <label
                    key={d.id}
                    className="flex items-center gap-2 text-xs text-omega-muted cursor-pointer hover:text-omega-text"
                  >
                    <input
                      type="checkbox"
                      checked={selectedDocIds.includes(d.id)}
                      onChange={() => toggleDoc(d.id)}
                    />
                    <span className="truncate">{d.filename}</span>
                  </label>
                ))
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Citations</CardTitle>
              <span className="text-[11px] text-omega-subtle">
                {activeCitations.length}
              </span>
            </CardHeader>

            <CardContent className="space-y-2.5 max-h-[360px] overflow-y-auto">
              {activeCitations.length === 0 ? (
                <p className="text-xs text-omega-subtle">
                  Citations for the selected assistant response will appear here with document name,
                  page, chunk index, and similarity score.
                </p>
              ) : (
                activeCitations.map((c, idx) => (
                  <div
                    key={`${c.chunk_id ?? idx}`}
                    className="rounded-lg border border-omega-border bg-omega-bg/70 p-2.5 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2 font-medium text-omega-cyan">
                      <span className="truncate">
                        [SOURCE {idx + 1}] {c.filename}
                      </span>
                    </div>

                    <div className="mt-0.5 text-[10px] text-omega-subtle">
                      p.{c.page_number ?? 1} · chunk {c.chunk_index ?? 0} · score{" "}
                      {c.score?.toFixed(3) ?? "—"}
                    </div>

                    <p className="mt-1.5 text-[11px] leading-relaxed text-omega-muted">
                      {c.excerpt}
                    </p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default function WorkspacePage() {
  return (
    <AppShell>
      <Suspense
        fallback={
          <div className="text-xs text-omega-muted">Loading workspace...</div>
        }
      >
        <WorkspaceInner />
      </Suspense>
    </AppShell>
  );
}
