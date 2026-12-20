---
name: autopilot
description: Run a whole feature group (e.g. F07 with F07.1, F07.2, ...) end to end by driving $orchestrate feature by feature, resolving decisions with $decide, and pausing only at real gates (batched plan approval, headed-browser demo, escalations). Use when the user says autopilot, run F07, do the whole group, or gives a feature group ID.
---

# Autopilot

Input: feature group ID (e.g. `F07`) + optional `--approval=group|feature` (default `group`), `--from=F07.3`, `--only=F07.2`.

Autopilot sits above `$orchestrate`. It owns ordering, batching, gates, merging and resume. It never replaces `$orchestrate`, `$decide`, `$plan`, `$converge` or `$merge`, and never bypasses `AGENTS.md`, tests or approval gates.

## 0. Preflight (stop on failure)

1. Read `AGENTS.md`, `.current`, the group's spec docs and the master journal.
2. Resolve sub-features in dependency order from the specs (default: numeric order).
3. Detect resume state from git/PRs: skip merged features, continue open branches.
4. Verify: `main` clean and green, current Alembic head recorded, upstream features/dependencies exist.
   - Missing upstream dependency → `$decide` (Gated). Default recommendation: protocol seam + fail closed (`503`), never fake output.
5. Print a one-screen group plan: features, order, UI-heavy flag (needs demo), expected migrations.

## 1. Group approval (one gate for the whole group)

1. For each feature run `$plan` and collect its decisions (`A00x`).
2. Resolve each with `$decide`; keep `DECIDED` items, collect `ESCALATE` items.
3. Present ONE approval digest:
   - the `DECIDED` list (choice + evidence) per feature
   - all `ESCALATE` questions with recommendation
   - migration numbers reserved per feature (linear, in merge order)
   - which features need a headed demo
4. Wait for explicit approval. Silence is not approval. User overrides win and are logged.
5. With `--approval=feature`, do this gate per feature instead.

Any later change to approved requirements/plan, or a new Gated decision → pause that feature and request approval (never invent).

## 2. Per-feature loop (strictly sequential, never parallel)

For each feature, on a branch cut from up-to-date `main`:

1. `$orchestrate` for the feature: `$tasks → $analyze → $implement → $converge`.
2. Cap at 3 implement→converge cycles; then report `BLOCKED` with root cause.
3. Run the validation gates in `references/gates.md` (AGENTS.md overrides).
4. If the feature has UI: print the headed-demo script (see `references/gates.md`) and stop as `AWAITING_DEMO`. Continue only on the user's confirmation ("demo works"). Fix reported bugs with regression tests, then re-demo.
5. When `CONVERGED`, CI green, demo confirmed (if UI): run `$merge`.
6. After merge: rebase/refresh `main`, confirm Alembic head, append only crucial items to the journal, start the next feature.

Migrations are linear by merge order: first merged owns the next revision; never create competing revisions. Because features run sequentially, rebase before starting each one.

## 3. Defaults autopilot applies (via `$decide`; AGENTS.md wins)

- Data: preserve raw input, no guessing (ambiguous → `null`), 409 on conflict/duplicates, cross-tenant → 404, never imply "all clear" on incomplete coverage.
- No fake AI/crawlers/notifications; demos are labelled, deterministic, isolated from prod.
- SHA-256 for IDs/dedupe keys; stdlib/pure-Python over native deps.
- UI copy through i18n (`en` + `ta`), ≥44×44px targets, `?visual-demo=1` read-only.
- Behavior of merged features is not changed silently: journal it or escalate.

## 4. Always pause (never auto-decide)

- Scope/requirement/plan change, unspecified behavior, schema or migration not in spec.
- Destructive/irreversible actions: force push, history rewrite, rollback with data loss, deleting remote branches, data mutation outside tests.
- Security, secrets, external systems, production-like DB targets.
- Merging red CI or skipping a demo for a UI feature.
- Pre-existing failures: reproduce on a fresh and a reused environment, fix with a minimal scoped change (no unrelated code, no deleting unrelated data), record root cause; if not blocking, log a follow-up task instead.

## 5. Output

Concise status after every stop:

`AUTOPILOT <group>: <RUNNING|AWAITING_APPROVAL|AWAITING_DEMO|ESCALATE|BLOCKED|DONE>`

- Table: feature | status | PR/commit | validation | follow-ups
- Next required human action (one sentence, plain English)
- Open follow-ups (non-blocking) and journal entries added

Never hide failures, skipped checks or caveats.
