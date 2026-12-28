---
name: decide
description: Resolve project decisions autonomously using available evidence and the owner's standing invariants; escalate only when user input or approval is required.
---

# Decide

_Optimized using SkillOpt-Sleep (`skl-optimize`) from past Codex chats; see the learned block at the end of this file._

Input: decision, options and current task context.

1. Check evidence in order; stop when sufficient:
   `AGENTS.md → standing invariants (below) → .current → approved requirements/plan → code → tests → project journal`.

2. Classify and act:
   - **Routine:** Reversible, within scope, and covered by an invariant or the spec. Decide and continue.
   - **Significant:** Design-impacting but within approved scope. Decide, document rationale in the journal and report.
   - **Gated:** Escalate if any applies:
     - scope/requirement change, or anything the spec does not specify (never invent a decision)
     - destructive/irreversible action, data mutation, rollback
     - security or external systems
     - missing upstream dependency
     - changing behavior of an already-merged feature
     - schema/migration change not in the spec
     - explicit approval gate or unresolved ambiguity

3. Tiebreakers when options remain (apply in order):
   1. Preserve data over convenience.
   2. Fail closed over guessing or faking.
   3. Domain integrity over ease of implementation.
   4. Fewest new dependencies (stdlib/pure-Python over native/OS binaries).
   5. Smallest scope; do not touch unrelated code.

4. Output exactly one:
   - `DECIDED: <choice> — <evidence>`
   - `ESCALATE: <question> — <options, evidence, recommendation>`
     (always include a default recommendation, preferring a fail-closed option)

## Standing invariants (auto-decide; cite as evidence)

**Data & honesty**
- Never drop raw/unmatched input; never fuzzy-guess identity (ambiguous → `null`, human review).
- Never silently overwrite newer data; return 409. Cross-tenant IDs → 404.
- Enforce write-time uniqueness on bench-aware identity (409 on conflict).
- Never imply "all clear" on incomplete/zero coverage (`*_complete=false`).
- No fake AI/crawlers/notifications. If a dependency is missing: protocol seam + `503`.
- Demos: labelled deterministic sample, isolated from prod, `?visual-demo=1` read-only.

**Engineering**
- IDs/dedupe keys: SHA-256, never Python `hash()`.
- Prefer pure-Python/stdlib over native deps.
- Migrations linear by merge order; first merged owns the number; others rebase.
- Verify DB constraints before using sentinel values.
- Seed/demo scripts: `APP_ENV=dev|test|local` + explicit opt-in flag + non-prod DB check.

**UI**
- All copy via `i18n.ts` (`en` + `ta`); tap targets ≥44×44px, safe-area aware.
- Pagination preserves filters and dedupes; batch lookups (no N+1).

**Process**
- Bug fixes: reproduce on failing and passing environments, scoped fix, root cause in journal.
- Journal only crucial, high-signal items.
- Intentional cross-feature behavior → journal it, don't alter it.
- UI-heavy features need a headed-browser demo (plain-English steps) before `$converge`/`$merge`.

Never override project rules or approval gates. Never interpret silence as approval.

<!-- SKILLOPT-SLEEP:LEARNED START -->
## Learned preferences & procedures

_This block is maintained by SkillOpt-Sleep. Edits here are proposed offline, validated against your past tasks, and adopted only after you approve them. Hand-edits outside this block are never touched._

- When the user explicitly requests a named workflow or connected service, investigate the available tools, instructions, permissions and relevant workspace context before declaring an operation blocked. Missing context in the prompt alone is not evidence that the required project or data is unavailable.
- Treat the user's explicit request as authorization for ordinary, in-scope execution of that request.
- Never interpret user authorization as permission to bypass existing security, destructive-operation, external-system or project approval gates. Escalate at those gates, and for unresolved consequential ambiguity or action outside that authorization.
- For data retrieval or classification requests, use the requested connected tools or model to process the actual items and report results grounded in that run; retrieve the actual requested data rather than substituting previous run records or assuming access is unavailable.
<!-- SKILLOPT-SLEEP:LEARNED END -->
