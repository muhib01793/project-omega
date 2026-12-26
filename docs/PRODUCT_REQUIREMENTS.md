# Product Requirements Document — PROJECT Ω

**Version:** 1.0 | **Date:** 2026-12-26 | **Tagline:** *Explore intelligence. Test hypotheses. Build with evidence.*

## Vision
Provide a unified, auditable research workbench for coordinating AI models, uploaded evidence documents, bounded research agents, datasets, computational experiments, simulations, and human-reviewed findings.

## Core Principles
1. Evidence over spectacle — sources, methods, limitations, and provenance on every claim.
2. Human oversight — explicit approval gates before report archival, external writes, or privileged actions.
3. Modularity — independently organized labs sharing core platform services.
4. Reproducibility — parameters, seeds, code version, dataset licenses, and outputs stored per run.
5. Provider independence — abstract adapters for Gemini, OpenAI-compatible APIs, and Ollama.
6. Privacy by design — owner-scoped private data, server-side secrets only.
7. Safe execution — bounded CPU-only MVP workloads; no unrestricted shell/filesystem/network access.
8. Honest capability labels — `Implemented`, `Experimental`, `Planned`, `Unavailable`.
9. Accessibility & usability — responsive dark workbench with keyboard focus rings and status feedback.
10. Incremental delivery — tested vertical slices prior to speculative integrations.

## MVP Acceptance Criteria Mapping
| Criterion | Implementation |
| --- | --- |
| Start from documented Windows steps | `README.md`, `docs/WINDOWS_SETUP.md`, `scripts/setup_windows.ps1` |
| Register & sign in | `/register`, `/login`, `/api/v1/auth/*` |
| Create research project | `/research`, `/api/v1/research/projects` |
| Configure AI provider securely | Backend `.env` + `/api/v1/models` + `/settings` |
| Ask question in chat | `/workspace`, `/api/v1/chat/completions` |
| Upload PDF or TXT | `/documents`, `POST /api/v1/documents` |
| Ingest & RAG query with citations | `POST /api/v1/documents/{id}/ingest`, `/api/v1/retrieval/query`, `/workspace` |
| Start bounded agent workflow | `/labs/agents`, `/api/v1/agents/runs` |
| View steps, approve/cancel & audit | Agent Lab UI, `/api/v1/agents/runs/{id}/*`, `/api/v1/audit` |
| Create experiment & save metrics | `/experiments`, `/labs/learning`, `/api/v1/experiments` |
| Dashboard real DB-backed metrics | `/`, `/api/v1/dashboard/summary` |

## Scope Boundaries
PROJECT Ω does **not** train frontier-scale models from scratch and does **not** claim AGI, superintelligence, consciousness, or scientifically proven discoveries without independent evidence and human review.
