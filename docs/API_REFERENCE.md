# API Reference — PROJECT Ω (`/api/v1`)

Interactive OpenAPI documentation is automatically served by FastAPI at `http://localhost:8000/docs`.

## Error Envelope
All errors return safe JSON without internal stack traces:
```json
{
  "error": {
    "code": "unauthorized",
    "message": "Authentication required.",
    "request_id": "uuid"
  }
}
```

## Endpoints

### System & Dashboard
- `GET /api/v1/health` — Public health, DB dialect & pgvector check
- `GET /api/v1/dashboard/summary` — Auth-scoped real DB counts and recent records
- `GET /api/v1/admin/system-status` — Admin role only (`403` for researchers)

### Authentication & Users
- `POST /api/v1/auth/register` — Create researcher account (`201`)
- `POST /api/v1/auth/login` — Authenticate, issue JWT + rotating refresh token + cookies
- `POST /api/v1/auth/refresh` — Rotate opaque refresh token
- `POST /api/v1/auth/logout` — Revoke refresh token & clear cookies
- `GET /api/v1/auth/me` — Current authenticated user profile
- `GET /api/v1/users/settings`, `PUT /api/v1/users/settings` — Profile & privacy settings

### Chat & Models
- `GET /api/v1/models` — Honest runtime provider configuration statuses (no keys leaked)
- `POST /api/v1/chat/completions` — Optional RAG-grounded completion + citation persistence
- `GET /api/v1/conversations`, `POST /api/v1/conversations`
- `GET /api/v1/conversations/{id}`, `DELETE /api/v1/conversations/{id}`

### Documents & Retrieval
- `POST /api/v1/documents` — Multipart upload (PDF, TXT, MD; validated signature & size)
- `GET /api/v1/documents`, `GET /api/v1/documents/{id}`, `DELETE /api/v1/documents/{id}`
- `POST /api/v1/documents/{id}/ingest` — Extract, chunk, embed, index
- `POST /api/v1/retrieval/query` — Owner-scoped ranked chunk retrieval

### Research Projects (Science Lab)
- `GET/POST /api/v1/research/projects`
- `GET/PATCH/DELETE /api/v1/research/projects/{id}`
- `POST /api/v1/research/projects/{id}/sources`
- `POST /api/v1/research/projects/{id}/hypotheses`
- `PATCH /api/v1/research/projects/{id}/hypotheses/{hypothesis_id}`
- `POST /api/v1/research/projects/{id}/notes`
- `POST /api/v1/research/projects/{id}/reports`

### Agents (OMNI Agent Lab)
- `GET /api/v1/agents` — Role definitions, tool allowlist & state machine
- `GET/POST /api/v1/agents/runs` — List/launch bounded workflow
- `GET /api/v1/agents/runs/{id}`
- `POST /api/v1/agents/runs/{id}/approve` — Approve/reject waiting draft report gate
- `POST /api/v1/agents/runs/{id}/cancel` — Cancel run & reject pending approval

### Experiments, Datasets, Models & Evaluations
- `GET/POST /api/v1/experiments`, `GET /api/v1/experiments/{id}`
- `POST /api/v1/experiments/{id}/start` — Execute CPU synthetic sklearn baseline
- `GET/POST /api/v1/experiments/{id}/metrics`
- `GET/POST /api/v1/datasets`, `GET /api/v1/model-registry`, `GET /api/v1/evaluations`

### Knowledge Graph
- `GET/POST /api/v1/knowledge/nodes`, `DELETE /api/v1/knowledge/nodes/{id}`
- `POST /api/v1/knowledge/edges`
- `GET /api/v1/knowledge/graph` — Nodes, edges & NetworkX stats

### Labs (Cognition, Perception, World)
- `GET /api/v1/labs/catalog`
- `GET/POST /api/v1/labs/cognition/plans`, `PATCH /api/v1/labs/cognition/plans/{id}/steps/{step}`
- `POST /api/v1/labs/perception/analyze-image` — Validated image metadata + optional vision call
- `POST /api/v1/labs/world/simulate` — `logistic_map`, `lotka_volterra`, `watts_strogatz_graph`

### Safety, Governance & Audit
- `GET /api/v1/safety/policies`, `POST /api/v1/safety/scan-text`, `POST /api/v1/safety/check-citations`
- `POST /api/v1/safety/red-team/run`
- `GET /api/v1/safety/approvals`, `POST /api/v1/safety/approvals/{id}/decide`
- `GET/POST /api/v1/safety/incidents`, `PATCH /api/v1/safety/incidents/{id}` (admin)
- `GET /api/v1/audit` — Owner-scoped audit log (`scope=all` admin only)
