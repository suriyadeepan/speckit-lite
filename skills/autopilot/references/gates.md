# Autopilot gates (defaults; AGENTS.md overrides)

## Validation gates (run before demo/merge)

Backend and tooling (adapt to the repo's real commands):

```bash
# Lint and types
ruff check . && mypy .
# DB suite against a real Postgres 16 (not SQLite or mocks)
pytest services/api -q
# Contracts must be clean
# (use the repo's contracts check command)
# Migration round-trip: CI runs downgrade AFTER integration tests, so rollback must be safe
alembic upgrade head && alembic downgrade -1 && alembic upgrade head
```

Client:

```bash
# Use the Node version CI uses (Node 22). Local newer Node broke jsdom localStorage.
pnpm --filter client test
pnpm --filter client lint
# The production build is the authoritative TypeScript gate.
# `typecheck` alone missed strict errors that `tsc -b` caught.
pnpm --filter client build
```

Rules:
- Tests must be real: no fake green. Report counts honestly (e.g. "92 passed").
- Shared-DB suites: cleanup scoped to suite-owned markers, never blanket deletes.
- New endpoint with custom request headers → add a CORS preflight test
  (ASGI tests and curl do not send preflights; the browser does).
- Every mutation that changes visible data → verify related query-cache keys are invalidated.
- Migration guards must not break CI rollback (delete derived rows on downgrade, do not raise).

## Headed-browser demo gate (UI features)

Why: demos caught real bugs automated tests missed (CORS preflight 400, stale cause-list cache,
empty seed data).

Autopilot must provide, in plain simple English the user can copy-paste:

1. Fresh DB setup, in ONE terminal (state this explicitly):
   ```bash
   # Export first, or alembic and seed hit different DBs
   export DATABASE_URL=<throwaway, non-prod>
   alembic upgrade head
   # Seed scripts must require all three guards
   export APP_ENV=dev            # dev|test|local only
   export ALLOW_DEMO_SEED=1      # explicit opt-in
   python <seed_script>.py       # also verifies the DB target is non-prod
   ```
2. Start API and client commands.
3. Numbered click-by-click steps with the expected result after each step.
4. What "pass" looks like, and what to report if it fails (exact message, screen, step).
5. Seed data must cover every state the feature shows (today and tomorrow for date-driven UI),
   so no empty or "incomplete" banners appear by accident.
6. Demos with AI paused are labelled deterministic sample output ("not real AI"),
   isolated from production, and prove the diary changes only after explicit Confirm.

Do not run `$merge` until the user confirms. Features with no UI skip this gate.

## Merge preconditions

- `CONVERGED`, all CI checks green, approved plan unchanged.
- Demo confirmed for UI features.
- Migration number still correct after rebase.
- Journal updated only with crucial, high-signal items.
- Remote feature branch cleanup is a separate, approval-gated step.
