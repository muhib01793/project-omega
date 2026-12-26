export type CapabilityStatus = "implemented" | "experimental" | "planned" | "unavailable";

export interface User {
  id: string;
  email: string;
  display_name: string;
  role: "researcher" | "admin" | string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_at: string;
  csrf_token: string;
  user: User;
}

export interface ProviderStatus {
  provider: string;
  display_name: string;
  configured: boolean;
  active: boolean;
  model: string;
  capabilities: {
    chat: boolean;
    vision: boolean;
    embeddings: boolean;
    speech: boolean;
  };
  capability_status: CapabilityStatus;
  setup_hint: string;
}

export interface Citation {
  chunk_id: string | null;
  document_id: string | null;
  filename: string;
  page_number: number | null;
  chunk_index: number | null;
  score: number | null;
  excerpt: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  provider: string | null;
  model: string | null;
  token_usage: Record<string, number>;
  created_at: string;
  citations: Citation[];
}

export interface ConversationSummary {
  id: string;
  title: string;
  project_id: string | null;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ConversationDetail extends ConversationSummary {
  messages: ChatMessage[];
}

export interface DocumentItem {
  id: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  checksum: string;
  status: string;
  page_count: number;
  chunk_count: number;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  latest_job?: {
    id: string;
    status: string;
    embedding_provider: string | null;
    embedding_model: string | null;
    chunks_created: number;
    error: string | null;
    completed_at: string | null;
  } | null;
}

export interface RetrievalChunk {
  chunk_id: string;
  document_id: string;
  filename: string;
  page_number: number | null;
  chunk_index: number;
  score: number;
  text: string;
  embedding_model: string | null;
}

export interface ResearchSource {
  id: string;
  document_id: string | null;
  external_url: string | null;
  title: string;
  authors: string;
  publication_date: string | null;
  source_type: string;
  created_at: string;
}

export interface Hypothesis {
  id: string;
  statement: string;
  rationale: string;
  predictions: string;
  limitations: string;
  status: string;
  origin: string;
  review_status: string;
  created_at: string;
}

export interface ResearchReport {
  id: string;
  title: string;
  content: string;
  citations: Citation[];
  status: string;
  version: number;
  created_at: string;
}

export interface ResearchProjectSummary {
  id: string;
  title: string;
  description: string;
  research_question: string;
  status: string;
  reproducibility_checklist: Record<string, boolean>;
  counts: {
    sources: number;
    hypotheses: number;
    notes: number;
    reports: number;
  };
  created_at: string;
  updated_at: string;
}

export interface ResearchProjectDetail extends ResearchProjectSummary {
  sources: ResearchSource[];
  hypotheses: Hypothesis[];
  notes: { id: string; content: string; author_id: string; created_at: string }[];
  reports: ResearchReport[];
}

export interface AgentRun {
  id: string;
  owner_id: string;
  project_id: string | null;
  workflow_name: string;
  status: "queued" | "running" | "waiting_for_approval" | "completed" | "failed" | "cancelled";
  goal: string;
  budget: Record<string, number>;
  usage: Record<string, number>;
  allowed_tools: string[];
  result_summary: string | null;
  draft_report: {
    title: string;
    content: string;
    citations: Citation[];
    generated_by: string;
    requires_human_review: boolean;
  } | null;
  error_message: string | null;
  cancel_requested: boolean;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  steps: {
    id: string;
    sequence: number;
    agent_name: string;
    action: string;
    input_summary: string;
    output_summary: string;
    status: string;
    duration_ms: number;
    created_at: string;
  }[];
  tool_invocations: {
    id: string;
    step_id: string | null;
    tool_name: string;
    arguments_redacted: Record<string, unknown>;
    result_summary: string;
    approval_status: string;
    created_at: string;
  }[];
}

export interface ExperimentMetric {
  id: string;
  metric_name: string;
  metric_value: number;
  split: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface ExperimentRun {
  id: string;
  project_id: string | null;
  lab: string;
  name: string;
  description: string;
  status: string;
  config: Record<string, unknown>;
  artifacts: Record<string, unknown>;
  code_version: string;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  metrics: ExperimentMetric[];
}

export interface KnowledgeGraphData {
  nodes: {
    id: string;
    project_id: string | null;
    node_type: string;
    label: string;
    description: string;
    source_reference: string;
    degree: number;
  }[];
  edges: {
    id: string;
    source_node_id: string;
    target_node_id: string;
    relation_type: string;
    confidence: number;
    source_reference: string;
  }[];
  stats: {
    node_count: number;
    edge_count: number;
    density: number;
    connected_components: number;
  };
}

export interface AuditEvent {
  id: string;
  user_id: string | null;
  actor_type: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  outcome: string;
  metadata_redacted: Record<string, unknown>;
  created_at: string;
}

export interface DashboardSummary {
  counts: {
    projects: number;
    conversations: number;
    documents: number;
    indexed_documents: number;
    agent_runs: number;
    experiments: number;
    knowledge_nodes: number;
    knowledge_edges: number;
  };
  recent_projects: { id: string; title: string; status: string; updated_at: string }[];
  recent_conversations: { id: string; title: string; updated_at: string }[];
  recent_agent_runs: { id: string; goal: string; status: string; created_at: string }[];
  recent_experiments: {
    id: string;
    name: string;
    lab: string;
    status: string;
    created_at: string;
  }[];
  providers: ProviderStatus[];
  system: {
    database_connected: boolean;
    database_dialect: string;
    pgvector_installed: boolean;
  };
}
