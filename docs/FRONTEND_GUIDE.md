# Frontend Guide — PROJECT Ω

Built with **Next.js 15 App Router**, **React 19**, **TypeScript (`strict` + `noUncheckedIndexedAccess`)**, **Tailwind CSS**, **TanStack Query**, **React Hook Form + Zod**, **Lucide Icons**, and **Recharts**.

## Structure
- `src/app/` — App Router pages (overview, workspace, conversations, research, documents, 7 labs, experiments, models, evaluations, settings, admin, login, register)
- `src/components/layout/app-shell.tsx` — Responsive sidebar navigation, mobile drawer, top bar, auth gate
- `src/components/ui/` — Reusable accessible primitives (`StatusBadge`, `Card`, `Button`, `Input`, `Textarea`, `Select`, `EmptyState`, `ConfirmDialog`, `Toast`)
- `src/lib/api.ts` — Fetch wrapper handling Bearer auth, CSRF double-submit header, automatic refresh rotation, and safe `ApiError` parsing
- `src/lib/auth-context.tsx` — Auth state provider
- `src/lib/types.ts` — API TypeScript contracts

## Design Tokens
Defined in `tailwind.config.ts`:
- Base: `omega-bg` (`#080c16`), `omega-surface` (`#0d1323`), `omega-elevated` (`#121a2f`)
- Borders: `omega-border` (`#1e2942`), `omega-borderStrong` (`#2d3c5e`)
- Accents: `omega-indigo` (`#6366f1`), `omega-violet` (`#8b5cf6`), `omega-cyan` (`#22d3ee`)
- Status badges strictly follow `Implemented`, `Experimental`, `Planned`, `Unavailable`.

## Frontend Rules
- Never place API keys or secrets in `NEXT_PUBLIC_*` variables.
- Every data view provides loading, empty, success, and error states.
- Destructive deletions require `ConfirmDialog`.
