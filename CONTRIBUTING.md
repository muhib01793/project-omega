# Contributing to PROJECT Ω

Thank you for contributing to PROJECT Ω.

## Branching Workflow
- `main`: stable releases
- `develop`: integration branch
- `feature/<short-name>`: new features or lab modules
- `fix/<short-name>`: bug fixes
- `docs/<short-name>`: documentation updates

## Commit Style
Use coherent Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `test:`).

## Pull Request Checklist
1. Every new feature carries an honest capability status (`implemented`, `experimental`, `planned`, `unavailable`).
2. Schema changes include an Alembic migration (`upgrade` and `downgrade` tested).
3. New endpoints enforce ownership checks, input validation, and safe error responses.
4. No secrets, `.env` files, or private datasets are committed.
5. Backend (`ruff`, `mypy`, `pytest`) and frontend (`lint`, `typecheck`, `test`, `build`) pass.
6. Documentation is updated to match actual behavior.
