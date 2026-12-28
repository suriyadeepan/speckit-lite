- Always read `.current` to establish the active feature and its authoritative requirements, plan, TODO, and journal; Keep `.current` local
- Do not read from or write to these directories: ./docs/user/
- **Architecture:** Respect established architecture and compatibility constraints. Record new decisions and deviations in the approved plan.
- **Branch/docs:** One feature branch at a time. Keep all feature documents in `docs/`:
  - `docs/00x-<feature>-requirements.md` — Canonical feature requirements.
  - `docs/00x-<feature>-plan.md` — Approved implementation plan.
  - `docs/00x-<feature>-todo.md` — Canonical task/status source.
  - `docs/00x-<feature>.md` — Durable implementation journal: decisions, facts, changes, failures, configuration and evidence.
  - `docs/tutorial-00x-<feature>.md` — User-facing tutorial; create on request or completion. Append, never overwrite.
- **Project state:** Never duplicate task status across documents. Keep plan/TODO aligned. Journal implementation history, not task status.
- **Testing:** Maintain unit, integration and deployment smoke tests. Track implementation, automated testing and real-world verification separately. Use prescribed environments (`uv` for Python). Convert repeatable manual checks/fixes into regression tests. Record commands, results and evidence in the journal. Never claim unverified success.
- **Git status:** Check `git status` before each top-level TODO. If dirty, inspect and ask how to proceed. Never silently carry, overwrite or discard changes.
- **Git:** Stage only task-related files; review staged diffs and run `git diff --cached --check`. Commit completed TODOs only after all relevant tests and verification pass. Push each commit to the feature branch's remote. Never force-push without approval.
- **Infrastructure/security:** Terraform/Pulumi plan allowed. Human approval REQUIRED for apply, destroy, IAM/security changes and destructive operations. Document affected resources and exact IAM actions. Never expose, modify or transmit secrets, credentials, tokens or personal data without permission.
- **Debugging:** State failure, hypothesis, evidence, smallest experiment and expected result before troubleshooting. One hypothesis per experiment. Preserve useful logs/reproductions; avoid speculative fixes.
- **Efficiency:** Minimize tokens/tool calls. Read only relevant files. Keep responses concise.

## Workflow
- Use `$orchestrate` for feature development.
- After plan approval, execute automatically through convergence.
- Invoke `$decide` before asking the user about decisions.
- Respect all project rules and approval gates.

<!-- Optional section: include with setup.py --model-routing -->
## Model routing
- Keep the parent Codex session as SDD orchestrator; preserve its configured model.
- `scout`: exploration, file discovery, boilerplate, docstrings, commit messages, and Markdown work summaries.
- `coder`: scoped features, refactoring, and tests; implement directly or delegate for parallel work.
- `architect`: requirements, planning, architecture, multi-file root-cause debugging, and final review. Have `scout` narrow relevant files first.
- Escalate to `architect` for consequential decisions, bugs surviving two fix attempts, changes involving auth/payments/data migrations/concurrency, or diffs exceeding five files.
- Give agents exact file paths and minimal context for prompt caching. Never send `architect` a full repository dump.
- Keep approval gates and `$orchestrate` / `$decide` authoritative. Parent owns validation, tests, Git operations, and TODO/status updates.
- Start fresh sessions for unrelated tickets. If an agent/model is unavailable, fall back to the parent when practical and report it.

<!-- Optional section: include with setup.py --in-english -->
- **Communication:** Always answer in simple, plain English and keep it concise — short sentences, everyday words, no jargon without a quick explanation. If a technical term is needed, explain it briefly in plain words.
