---
name: skl-optimize
description: Optimize installed Codex skills from Codex chat history with SkillOpt-Sleep. Use when the user says "$skl-optimize" or "optimize my skills".
---

# skl-optimize

Optimize one installed skill at a time from past Codex chats. Nothing live changes without explicit `adopt`.

## Steps

1. Pick the skill with the user (usually the most-used one). Never optimize `skl-optimize` itself.
2. Run a dry run first (mock backend, no model calls, no writes to skills):
   `skl-optimize run --skill NAME --dry-run --sessions 30 --tasks 10`
3. Show the user: session count, mined tasks, and that a real run sends chat excerpts to your model provider and uses Codex quota.
4. Get the user's consent, then run for real:
   `skl-optimize run --skill NAME --sessions 30 --tasks 10 --yes`
5. Summarize the report: score before -> after, staging/report path, and the diff summary. Never paste raw chat excerpts.
6. Adopt only skills the user names:
   `skl-optimize adopt --skill NAME` (or `--all` for every staged skill)
7. Check the live result: `skl-optimize status`

## Rules

- Never auto-adopt. `adopt` is a separate, explicit step and SkillOpt keeps backups.
- Only `SKILL.md` files under `~/.agents/skills/` are ever edited — never `AGENTS.md` or `CLAUDE.md`.
- Never print transcript content or secrets. Staging/evidence files are sensitive: do not quote them.
- A bare `run` (no `--skill`) only prints counts. Real runs require a named skill.
- If the nested `codex` call fails (sandbox/network), stop and tell the user to run the same command in a terminal.
- Request sandbox/network approval when the environment requires it (clone, venv, model calls).
