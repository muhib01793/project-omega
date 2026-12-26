# Agent Safety & Tool Governance — PROJECT Ω

## Explicit State Machine
```text
queued -> running -> waiting_for_approval -> completed | failed | cancelled
```

## Tool Policy (Default Deny)
Only explicitly named internal tools in `APPROVED_TOOLS` are permitted:
1. `retrieve_documents` — Read-only search over the caller's own indexed documents (`auto_allowed`).
2. `check_citation_coverage` — Checks chunk counts and flags unsupported draft claims (`auto_allowed`).
3. `publish_project_report` — Archives a drafted report into a user's project (`requires_approval = True`).

Any unapproved tool (such as `execute_shell`, arbitrary filesystem access, or external HTTP writes) is immediately rejected with HTTP `403` and logged as `agent.tool_policy_denied`.

## Hard Budgets & Oversight
- `max_steps` (capped by `AGENT_MAX_STEPS=12`)
- `max_runtime_seconds` (capped by `AGENT_MAX_RUNTIME_SECONDS=300`)
- `max_token_budget` (capped by `AGENT_MAX_TOKEN_BUDGET=16000`)
- Cooperative cancellation via `POST /api/v1/agents/runs/{id}/cancel`
- Redacted tool arguments persisted in `tool_invocations`
- Every lifecycle transition recorded in `audit_events`

## Future Sandboxed Code Execution
No code execution tool is enabled in the API process. If added later, it must run in disposable, network-disabled containers with read-only base images and strict CPU/memory/time limits.
