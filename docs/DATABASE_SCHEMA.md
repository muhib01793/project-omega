# Database Schema — PROJECT Ω

All tables use UUIDv4 string primary keys (`String(36)`), timezone-aware UTC timestamps, foreign keys with explicit `ON DELETE` rules, and Alembic migrations (`backend/alembic/versions/`).

Embeddings use `PortableEmbedding(384)`: native `pgvector` `vector(384)` on PostgreSQL when `pgvector` is installed, and JSON float array fallback on SQLite.

```mermaid
erDiagram
    users ||--|| user_settings : has
    users ||--o{ refresh_tokens : owns
    users ||--o{ conversations : owns
    conversations ||--o{ messages : contains
    messages ||--o{ message_sources : cites
    users ||--o{ documents : owns
    documents ||--o{ document_chunks : splits_into
    documents ||--o{ ingestion_jobs : tracks
    document_chunks ||--o{ message_sources : referenced_by
    users ||--o{ research_projects : owns
    research_projects ||--o{ research_sources : collects
    research_projects ||--o{ hypotheses : tracks
    research_projects ||--o{ research_notes : logs
    research_projects ||--o{ research_reports : archives
    users ||--o{ agent_runs : launches
    agent_runs ||--o{ agent_steps : records
    agent_runs ||--o{ tool_invocations : audits
    users ||--o{ experiment_runs : runs
    experiment_runs ||--o{ experiment_metrics : measures
    users ||--o{ knowledge_nodes : owns
    knowledge_nodes ||--o{ knowledge_edges : connects
    users ||--o{ cognition_plans : owns
    users ||--o{ audit_events : generates
    users ||--o{ approval_requests : requests
    users ||--o{ safety_incidents : reports
```

## Table Groups (28 Tables)
- **Identity:** `users`, `refresh_tokens`, `user_settings`
- **Conversations:** `conversations`, `messages`, `message_sources`
- **Documents & RAG:** `documents`, `document_chunks`, `ingestion_jobs`
- **Research Workbench:** `research_projects`, `research_sources`, `hypotheses`, `research_notes`, `research_reports`
- **Agents:** `agent_definitions`, `agent_runs`, `agent_steps`, `tool_invocations`
- **Experiments & Evaluation:** `datasets`, `experiment_runs`, `experiment_metrics`, `model_registry`, `evaluation_runs`
- **Knowledge Graph:** `knowledge_nodes`, `knowledge_edges`
- **Cognition:** `cognition_plans`
- **Governance:** `audit_events`, `approval_requests`, `safety_incidents`
