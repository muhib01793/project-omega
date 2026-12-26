# System Architecture — PROJECT Ω

PROJECT Ω uses a **modular monolith** architecture for the MVP: a single Next.js frontend communicating over REST JSON (`/api/v1`) with a single FastAPI backend cleanly partitioned into domain modules.

```mermaid
flowchart TD
    UI["Next.js 15 Frontend (App Router, TS, Tailwind)"]
    API["FastAPI API Layer (/api/v1)"]
    MW["Middleware: Request-ID, Security Headers, CORS, Rate Limit"]
    AUTH["Auth / RBAC / CSRF"]
    CHAT["Chat & Conversations"]
    DOCS["Documents & RAG Pipeline"]
    RES["Research Workbench (Science Lab)"]
    AGT["Bounded Agent Orchestrator"]
    EXP["Experiments, ML & Simulations"]
    KG["Knowledge Graph (NetworkX)"]
    SAFE["Safety, Approvals & Audit"]
    PROV["Provider Adapters (Gemini / OpenAI / Ollama / Local Hash)"]
    DB[("PostgreSQL 16 + pgvector (or SQLite dev fallback)")]
    STORE[("Local Safe Object Store (UUID keys)")]

    UI --> MW --> API
    API --> AUTH
    API --> CHAT
    API --> DOCS
    API --> RES
    API --> AGT
    API --> EXP
    API --> KG
    API --> SAFE
    CHAT --> PROV
    CHAT --> DOCS
    AGT --> DOCS
    AGT --> PROV
    DOCS --> PROV
    DOCS --> STORE
    AUTH --> DB
    CHAT --> DB
    DOCS --> DB
    RES --> DB
    AGT --> DB
    EXP --> DB
    KG --> DB
    SAFE --> DB
```

## Bounded Agent Sequence Flow

```mermaid
sequenceDiagram
    actor U as Researcher
    participant FE as Agent Lab UI
    participant API as FastAPI Agent Service
    participant RAG as Retrieval Service
    participant DB as Database

    U->>FE: Submit goal + allowlist + budget
    FE->>API: POST /api/v1/agents/runs
    API->>DB: Verify allowlist (default-deny), persist queued run
    API->>API: Step 1 — Research Planner (decompose)
    API->>RAG: Step 2 — Evidence Extractor (retrieve_documents)
    RAG-->>API: Owner-scoped document chunks
    API->>API: Step 3 — Critic / Verifier (coverage & limitations)
    API->>API: Step 4 — Report Writer (draft brief)
    API->>DB: Persist waiting_for_approval + ApprovalRequest + AuditEvent
    API-->>FE: Run detail (waiting_for_approval)
    U->>FE: Click Approve or Reject / Cancel
    FE->>API: POST /api/v1/agents/runs/{id}/approve
    API->>DB: Save ResearchReport (if approved), mark completed, log audit
    API-->>FE: Updated run state
```

## Key Internal Boundaries
- Shared config, security, logging redaction, rate limiting, and error envelopes live under `backend/app/core/`.
- Vendor-specific HTTP calls are isolated in `backend/app/providers/`.
- Domain modules live under `backend/app/modules/<domain>/`.
- No microservice overhead is introduced until measured scaling needs justify it (see [ADR 0001](ADR/0001-modular-monolith.md)).
