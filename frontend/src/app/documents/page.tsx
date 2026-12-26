"use client";

import React, { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText, Network, RefreshCw, Search, Trash2, Upload } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import {
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  Select,
} from "@/components/ui/primitives";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { StatusBadge } from "@/components/ui/status-badge";
import { useToast } from "@/components/ui/toast";
import { ApiError, apiRequest } from "@/lib/api";
import { DocumentItem, KnowledgeGraphData, RetrievalChunk } from "@/lib/types";
import { formatBytes, formatDate } from "@/lib/utils";

function KnowledgeGraphSvg({ graph }: { graph: KnowledgeGraphData }) {
  const positioned = useMemo(() => {
    const cx = 290;
    const cy = 155;
    const r = Math.min(125, Math.max(70, graph.nodes.length * 14));
    const map = new Map<string, { x: number; y: number; label: string; type: string }>();
    graph.nodes.forEach((n, idx) => {
      const angle = (2 * Math.PI * idx) / Math.max(1, graph.nodes.length) - Math.PI / 2;
      map.set(n.id, {
        x: cx + r * Math.cos(angle),
        y: cy + r * Math.sin(angle),
        label: n.label,
        type: n.node_type,
      });
    });
    return map;
  }, [graph.nodes]);

  if (graph.nodes.length === 0) {
    return (
      <EmptyState
        icon={<Network className="h-8 w-8" />}
        title="Knowledge graph is empty"
        description="Add concept, method, or source nodes and connect them with directed relations."
      />
    );
  }

  return (
    <svg
      viewBox="0 0 580 310"
      className="w-full h-[310px] rounded-xl border border-omega-border bg-omega-bg/80"
      role="img"
      aria-label="Knowledge graph visualization"
    >
      <defs>
        <marker
          id="omega-arrow"
          viewBox="0 0 10 10"
          refX="22"
          refY="5"
          markerWidth="6"
          markerHeight="6"
          orient="auto-start-reverse"
        >
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#6366f1" />
        </marker>
      </defs>
      {graph.edges.map((e) => {
        const s = positioned.get(e.source_node_id);
        const t = positioned.get(e.target_node_id);
        if (!s || !t) return null;
        const mx = (s.x + t.x) / 2;
        const my = (s.y + t.y) / 2;
        return (
          <g key={e.id}>
            <line
              x1={s.x}
              y1={s.y}
              x2={t.x}
              y2={t.y}
              stroke="#4f46e5"
              strokeWidth="1.5"
              strokeOpacity="0.8"
              markerEnd="url(#omega-arrow)"
            />
            <text x={mx} y={my - 4} fill="#94a3b8" fontSize="9" textAnchor="middle">
              {e.relation_type}
            </text>
          </g>
        );
      })}
      {graph.nodes.map((n) => {
        const pos = positioned.get(n.id);
        if (!pos) return null;
        return (
          <g key={n.id}>
            <circle
              cx={pos.x}
              cy={pos.y}
              r={18}
              fill="#121a2f"
              stroke="#22d3ee"
              strokeWidth="1.5"
            />
            <text
              x={pos.x}
              y={pos.y + 32}
              fill="#f1f5f9"
              fontSize="10"
              textAnchor="middle"
              fontWeight="500"
            >
              {pos.label.slice(0, 22)}
            </text>
            <text x={pos.x} y={pos.y + 3} fill="#22d3ee" fontSize="8" textAnchor="middle">
              {pos.type.slice(0, 6)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function DocumentsAndKnowledgeContent() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<DocumentItem | null>(null);
  const [retrievalQuery, setRetrievalQuery] = useState("");
  const [retrievalResults, setRetrievalResults] = useState<RetrievalChunk[] | null>(null);

  // Graph creation forms
  const [nodeLabel, setNodeLabel] = useState("");
  const [nodeType, setNodeType] = useState("concept");
  const [sourceNode, setSourceNode] = useState("");
  const [targetNode, setTargetNode] = useState("");
  const [relationType, setRelationType] = useState("supports");

  const docsQuery = useQuery({
    queryKey: ["documents"],
    queryFn: () => apiRequest<DocumentItem[]>("/documents"),
  });

  const graphQuery = useQuery({
    queryKey: ["knowledge-graph"],
    queryFn: () => apiRequest<KnowledgeGraphData>("/knowledge/graph"),
  });

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return apiRequest<DocumentItem>("/documents", {
        method: "POST",
        body: form,
        isFormData: true,
      });
    },
    onSuccess: (doc) => {
      setSelectedFile(null);
      toast.push(`Uploaded ${doc.filename}. Click Ingest to index chunks.`, "success");
      void queryClient.invalidateQueries({ queryKey: ["documents"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Upload failed.", "error"),
  });

  const ingestMutation = useMutation({
    mutationFn: (id: string) => apiRequest<DocumentItem>(`/documents/${id}/ingest`, { method: "POST" }),
    onSuccess: (doc) => {
      toast.push(
        doc.status === "indexed"
          ? `Indexed ${doc.chunk_count} chunk(s) from ${doc.filename}.`
          : `Ingestion failed: ${doc.error_message ?? "Unknown error"}`,
        doc.status === "indexed" ? "success" : "error"
      );
      void queryClient.invalidateQueries({ queryKey: ["documents"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiRequest(`/documents/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      setDeleteTarget(null);
      toast.push("Document and derived chunks deleted.", "success");
      void queryClient.invalidateQueries({ queryKey: ["documents"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const searchMutation = useMutation({
    mutationFn: () =>
      apiRequest<{ found: boolean; results: RetrievalChunk[]; note: string }>("/retrieval/query", {
        method: "POST",
        body: { query: retrievalQuery.trim(), top_k: 5 },
      }),
    onSuccess: (res) => {
      setRetrievalResults(res.results);
      if (!res.found) toast.push(res.note, "info");
    },
  });

  const addNodeMutation = useMutation({
    mutationFn: () =>
      apiRequest("/knowledge/nodes", {
        method: "POST",
        body: { label: nodeLabel.trim(), node_type: nodeType },
      }),
    onSuccess: () => {
      setNodeLabel("");
      toast.push("Node added to knowledge graph.", "success");
      void queryClient.invalidateQueries({ queryKey: ["knowledge-graph"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const addEdgeMutation = useMutation({
    mutationFn: () =>
      apiRequest("/knowledge/edges", {
        method: "POST",
        body: {
          source_node_id: sourceNode,
          target_node_id: targetNode,
          relation_type: relationType.trim(),
          confidence: 0.8,
        },
      }),
    onSuccess: () => {
      toast.push("Relation edge added.", "success");
      void queryClient.invalidateQueries({ queryKey: ["knowledge-graph"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => toast.push(err instanceof ApiError ? err.message : "Failed to add edge.", "error"),
  });

  const nodes = graphQuery.data?.nodes ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-omega-text">
          Documents & Knowledge
        </h1>
        <p className="mt-0.5 text-xs text-omega-muted">
          Upload PDF/TXT/MD files, run chunking & embeddings, test grounded retrieval, and map entities.
        </p>
      </div>

      {/* Upload & Documents Table */}
      <Card>
        <CardHeader>
          <CardTitle>Document Repository & RAG Ingestion</CardTitle>
          <StatusBadge status="implemented" />
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap items-center gap-3 rounded-lg border border-dashed border-omega-borderStrong bg-omega-bg/60 p-3.5">
            <input
              type="file"
              accept=".pdf,.txt,.md"
              onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
              className="text-xs text-omega-muted file:mr-3 file:rounded-lg file:border-0 file:bg-omega-elevated file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-omega-text hover:file:bg-slate-700"
            />
            <Button
              size="sm"
              disabled={!selectedFile || uploadMutation.isPending}
              onClick={() => selectedFile && uploadMutation.mutate(selectedFile)}
            >
              <Upload className="h-3.5 w-3.5" />
              {uploadMutation.isPending ? "Uploading…" : "Upload"}
            </Button>
            <span className="text-[11px] text-omega-subtle">
              PDF, TXT, or Markdown (magic-byte validated, never executed).
            </span>
          </div>

          {(docsQuery.data ?? []).length === 0 ? (
            <EmptyState
              icon={<FileText className="h-8 w-8" />}
              title="No documents uploaded"
              description="Upload a PDF, TXT, or Markdown research note to index it for RAG citations."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-omega-border text-[11px] uppercase text-omega-subtle">
                  <tr>
                    <th className="py-2 pr-3">Filename</th>
                    <th className="py-2 px-3">Size</th>
                    <th className="py-2 px-3">Status</th>
                    <th className="py-2 px-3">Chunks</th>
                    <th className="py-2 px-3">Updated</th>
                    <th className="py-2 pl-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-omega-border">
                  {(docsQuery.data ?? []).map((d) => (
                    <tr key={d.id}>
                      <td className="py-2.5 pr-3 font-medium text-omega-text">{d.filename}</td>
                      <td className="py-2.5 px-3 text-omega-muted">{formatBytes(d.size_bytes)}</td>
                      <td className="py-2.5 px-3">
                        <StatusBadge status={d.status} />
                      </td>
                      <td className="py-2.5 px-3 text-omega-muted">{d.chunk_count}</td>
                      <td className="py-2.5 px-3 text-omega-subtle">{formatDate(d.updated_at)}</td>
                      <td className="py-2.5 pl-3 text-right space-x-2">
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => ingestMutation.mutate(d.id)}
                          disabled={ingestMutation.isPending}
                        >
                          <RefreshCw className="h-3 w-3" /> Ingest
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          aria-label={`Delete ${d.filename}`}
                          onClick={() => setDeleteTarget(d)}
                        >
                          <Trash2 className="h-3.5 w-3.5 text-rose-300" />
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Retrieval Tester */}
      <Card>
        <CardHeader>
          <CardTitle>Retrieval Search Tester</CardTitle>
          <StatusBadge status="experimental" />
        </CardHeader>
        <CardContent className="space-y-3">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (retrievalQuery.trim().length >= 2) searchMutation.mutate();
            }}
            className="flex gap-2"
          >
            <Input
              placeholder="Test a semantic/lexical query across your indexed documents…"
              value={retrievalQuery}
              onChange={(e) => setRetrievalQuery(e.target.value)}
            />
            <Button type="submit" size="sm" disabled={retrievalQuery.trim().length < 2}>
              <Search className="h-3.5 w-3.5" /> Query
            </Button>
          </form>
          {retrievalResults !== null && (
            <div className="space-y-2">
              {retrievalResults.length === 0 ? (
                <p className="text-xs text-omega-subtle">No matching chunks found.</p>
              ) : (
                retrievalResults.map((r) => (
                  <div key={r.chunk_id} className="rounded-lg border border-omega-border bg-omega-bg/70 p-3 text-xs">
                    <div className="flex justify-between gap-2 text-omega-cyan font-medium">
                      <span>
                        {r.filename} · p.{r.page_number ?? 1} · chunk {r.chunk_index}
                      </span>
                      <span>score {r.score.toFixed(3)}</span>
                    </div>
                    <p className="mt-1 text-omega-muted">{r.text}</p>
                  </div>
                ))
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Knowledge Graph Explorer */}
      <Card>
        <CardHeader>
          <div>
            <CardTitle>Knowledge Graph Explorer</CardTitle>
            {graphQuery.data && (
              <p className="mt-0.5 text-[11px] text-omega-subtle">
                {graphQuery.data.stats.node_count} nodes · {graphQuery.data.stats.edge_count} edges ·
                density {graphQuery.data.stats.density} · {graphQuery.data.stats.connected_components}{" "}
                component(s)
              </p>
            )}
          </div>
          <StatusBadge status="implemented" />
        </CardHeader>
        <CardContent className="space-y-4">
          {graphQuery.data && <KnowledgeGraphSvg graph={graphQuery.data} />}
          <div className="grid gap-3 md:grid-cols-2">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (nodeLabel.trim()) addNodeMutation.mutate();
              }}
              className="flex gap-2"
            >
              <Input
                placeholder="New node label"
                value={nodeLabel}
                onChange={(e) => setNodeLabel(e.target.value)}
              />
              <Select value={nodeType} onChange={(e) => setNodeType(e.target.value)} className="w-32">
                <option value="concept">concept</option>
                <option value="method">method</option>
                <option value="dataset">dataset</option>
                <option value="paper">paper</option>
                <option value="metric">metric</option>
              </Select>
              <Button size="sm" type="submit" disabled={!nodeLabel.trim()}>
                Add node
              </Button>
            </form>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (sourceNode && targetNode && relationType.trim()) addEdgeMutation.mutate();
              }}
              className="flex flex-wrap sm:flex-nowrap gap-2"
            >
              <Select value={sourceNode} onChange={(e) => setSourceNode(e.target.value)}>
                <option value="">Source…</option>
                {nodes.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.label}
                  </option>
                ))}
              </Select>
              <Input
                placeholder="relation"
                value={relationType}
                onChange={(e) => setRelationType(e.target.value)}
                className="w-28"
              />
              <Select value={targetNode} onChange={(e) => setTargetNode(e.target.value)}>
                <option value="">Target…</option>
                {nodes.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.label}
                  </option>
                ))}
              </Select>
              <Button
                size="sm"
                type="submit"
                disabled={!sourceNode || !targetNode || !relationType.trim()}
              >
                Link
              </Button>
            </form>
          </div>
        </CardContent>
      </Card>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete document?"
        description={`This deletes "${deleteTarget?.filename ?? ""}" and all derived chunks/embeddings from storage.`}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => deleteTarget && deleteMutation.mutate(deleteTarget.id)}
        busy={deleteMutation.isPending}
      />
    </div>
  );
}

export default function DocumentsPage() {
  return (
    <AppShell>
      <DocumentsAndKnowledgeContent />
    </AppShell>
  );
}
