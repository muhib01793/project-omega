# ADR 0001 — Modular Monolith for MVP

- **Status:** Accepted
- **Date:** 2026-12-26

## Context
PROJECT Ω encompasses seven research labs, authentication, RAG document ingestion, bounded agents, experiments, knowledge graphs, and governance controls. Splitting these into distributed microservices at MVP stage would introduce operational complexity, network failure modes, distributed transaction bugs, and slow local Windows setup without demonstrated scaling demand.

## Decision
Build the initial release as a **modular monolith**:
1. One FastAPI backend with strict domain module boundaries (`backend/app/modules/<domain>/`) and shared core/provider layers.
2. One PostgreSQL 16 (+ pgvector) primary relational database managed via Alembic (with SQLite compatibility for fast tests and zero-Docker local development).
3. One Next.js App Router frontend communicating solely over versioned REST JSON (`/api/v1`).

## Consequences
- **Positive:** Simple Windows/Docker onboarding, transactional consistency across audit/approval/report flows, fast automated tests, straightforward refactoring.
- **Negative:** CPU-heavy ML or external simulations cannot scale independently until extracted.
- **Future path:** Heavy workloads (distributed training, sandboxed code execution, robotics sims, Redis/Celery workers) will be added behind clean adapter interfaces only when concrete workloads require them.
