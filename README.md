![](images/speckit-lite-v3.png)

I built these lightweight Codex skills to bring a clear, traceable feature workflow to projects that are largely Python-based. They guide planning, implementation, analysis, and verification through requirements, plans, and task documents.

## Included skills

- **analyze** — Find material gaps and inconsistencies in requirements, architecture, plans, and TODOs.
- **autopilot** — Run a whole feature group end to end by driving `$orchestrate` feature by feature, resolving decisions with `$decide`, and pausing only at real gates (batched plan approval, headed-browser demo, escalations).
- **converge** — Verify an implementation against its requirements and record remaining work.
- **decide** — Resolve project decisions autonomously using available evidence and the owner's standing invariants; escalate only when user input or approval is required.
- **implement** — Implement approved TODO tasks with lineage, verification, and commit guidance.
- **merge** — Merge the current feature branch into `main` via a GitHub PR, then switch locally to `main` and fast-forward pull. Use only on a pushed feature branch whose work is complete and tested.
- **orchestrate** — Run the feature lifecycle from planning through convergence, continuing after plan approval.
- **plan** — Turn requirements into an approved plan and ordered TODO.
- **spec-updater** — Update a feature spec against a project journal or implementation history, reconciling what was decided, built, changed, or deferred.
- **skl-optimize** — Optimize installed skills from Codex chat history with SkillOpt-Sleep: stage a proposed `SKILL.md`, review it, then adopt it explicitly.
- **tasks** — Generate a dependency-ordered, traceable TODO from an approved plan.

`AGENTS.template.md` is the source for optional project-level `AGENTS.md` guidance. It covers Git status, staging, commit and push rules, workflow through `$orchestrate` and `$decide`, testing, debugging, and infrastructure/security safeguards. Review and adapt the copied file to the target project's workflow.

## Install

Requirements: Python 3.8 or newer. Clone the repository once, then run the installer. It installs the skills into `~/.agents/skills/` and can copy `AGENTS.template.md` into a project as `AGENTS.md`. Model routing is optional and is included only when you pass `--model-routing` with `--project`. Plain-English communication is optional and is included only when you pass `--in-english` with `--project`.

macOS or Linux:

```sh
git clone https://github.com/suriyadeepan/speckit-lite.git
python speckit-lite/setup.py --project /path/to/your/project
```

To include the optional model-routing section and/or the plain-English communication line (agent answers in simple, plain English, concisely, without unexplained jargon):

```sh
python speckit-lite/setup.py --project /path/to/your/project --model-routing
python speckit-lite/setup.py --project /path/to/your/project --in-english
```

On systems where the command is `python3`:

```sh
python3 speckit-lite/setup.py --project /path/to/your/project
```

Windows PowerShell:

```powershell
git clone https://github.com/suriyadeepan/speckit-lite.git
py .\speckit-lite\setup.py --project "C:\path\to\your\project"
```

Review the copied `AGENTS.md` and adapt it to the project as needed. On Windows, skills are installed under the current user's home directory. `--model-routing` and `--in-english` each require `--project`.

To update or replace already installed skills, run:

```sh
python speckit-lite/setup.py --update --project /path/to/your/project
```

`--update` never overwrites a skill you changed locally (for example by adopting an optimization): installed file hashes are recorded, changed skills are kept with a warning, and `--force` replaces them only after backing them up to `~/.agents/skills-backups/`.

The installer also puts a `skl-optimize` command in `~/.local/bin/` (`skl-optimize.cmd` on Windows) and warns if that folder is not on your `PATH` (it never edits shell profiles).

## Optimize your skills (`skl-optimize`)

`skl-optimize` improves installed skills using your Codex chat history, via SkillOpt-Sleep from Microsoft's [SkillOpt](https://github.com/microsoft/skillopt) project, pinned to a fixed commit (cloned on first use into `~/.speckit-lite/optimize/`; nothing is downloaded at install time). It needs Python 3.10+, `git`, and a logged-in `codex`. A real run sends chat excerpts to your model provider and uses Codex quota; a dry run uses a mock backend and changes nothing.

```sh
skl-optimize run --skill plan --dry-run   # preview: counts only, no model calls
skl-optimize run --skill plan --yes       # stage a proposed new SKILL.md for plan
skl-optimize status                       # show staged runs
skl-optimize adopt --skill plan           # apply it (SkillOpt keeps a backup)
```

### Quick tutorial

Think of it in three steps: **look, try, keep**. Nothing changes in your skills until the last step.

1. **Look first (safe preview).** This only counts your past chats. It calls no model and changes nothing:
   ```sh
   skl-optimize run --skill plan --dry-run
   ```
2. **Try it for real.** This reads up to the last 60 chats, learns lessons, and saves a *proposal*. Your live skill is still untouched. It uses some Codex quota:
   ```sh
   skl-optimize run --skill plan --yes
   ```
3. **Read the proposal before you keep it.** `status` shows your staged runs and where each proposal lives. Open the proposal file and compare it with your current skill:
   ```sh
   skl-optimize status
   diff -u ~/.agents/skills/plan/SKILL.md ~/.speckit-lite/optimize/work/<run-folder>/.skillopt-sleep/staging/*/proposed_SKILL.md
   ```
4. **Keep it only if you like it.** Adopting applies the proposal. SkillOpt saves a backup first, so you can undo by restoring that backup file:
   ```sh
   skl-optimize adopt --skill plan
   ```

Helpful variations:

- **One skill at a time:** `--skill plan` (you can repeat it: `--skill plan --skill tasks`).
- **Bigger or smaller look-back:** defaults are `--sessions 60 --tasks 10`. The session cap takes your most recent threads first, so with the default a run may only reach back a few days if you have many recent chats — older threads are skipped, not deleted. To include older history, raise the caps, for example `--sessions 100 --tasks 20`. Bigger caps cost more time and Codex quota; smaller caps are faster and cheaper.
- **No terminal?** In Codex chat, just say `$skl-optimize` or "optimize my skills" — the skill walks you through the same steps and asks before anything real runs.
- **Not sure what a run did?** Run `skl-optimize status` any time. If a run failed, the message tells you the one fix needed (for example, run `codex login`).

Safety rules: nothing is adopted automatically (no scheduling in v1); only `SKILL.md` files under `~/.agents/skills/` are edited, never `AGENTS.md`; `skl-optimize` itself is excluded from optimization; repeatable `--skill` runs one targeted pass per named skill, each in its own unique working directory; dry runs never replace a staged real run; transcript evidence logging is disabled (`evidence_log: false` is added to the SkillOpt config only if absent, and a conflicting existing value stops the run). In Codex you can also just use the `$skl-optimize` skill.

Run the tests (temp HOME, no network or model calls):

```sh
python3 -m unittest discover -s tests -v
```

Restart Codex or start a new session after installing so it discovers the skills.

## Use in Codex

Start Codex in your project, then walk a small feature through the skills. For example, to add a `/health` endpoint that returns `{"status":"ok"}`:

1. **Requirement:** Ask Codex, “Add a `/health` endpoint that returns `{"status":"ok"}`.” This is the feature request to refine.
2. `$plan {req}` : “Use the plan skill to turn this request into requirements and an implementation plan.” Review and approve the plan before proceeding.
3. `$tasks` :  “Use the tasks skill to create an ordered TODO from the approved plan.” This breaks the plan into traceable implementation tasks.
4. `$analyze` : “Use the analyze skill to check the requirements, plan, and TODO for gaps or inconsistencies.” Fix any issues before coding.
5. `$implement T00x` : “Use the implement skill to complete the TODO.” Codex works through the approved tasks and records verification.
6. `$converge` : “Use the converge skill to verify the implementation against the requirements and record any remaining gaps.”

For the complete lifecycle, use `$orchestrate`: it runs planning, waits for plan approval, then continues through tasks, analysis, implementation, and convergence. Use `$decide` to resolve routine choices from project evidence; it escalates decisions that need approval or user input. Project-specific instructions still apply, so review and adapt the copied `AGENTS.md` before using it.

To run a whole feature group (e.g. F07 with F07.1, F07.2, ...) without driving each feature yourself, use `$autopilot`: it drives `$orchestrate` feature by feature and pauses only at real gates. Once a feature is converged and tested, use `$merge` to open/merge its GitHub PR and fast-forward local `main`. Use `$spec-updater` when an initial or existing spec needs reconciling with the project journal or implementation history.

## Manual install

Copy a skill directory (including its `SKILL.md`), for example `skills/plan` into `~/.agents/skills/`. For a single project, use that project's `.agents/skills/` directory. To create project guidance manually, adapt `AGENTS.template.md` and save it as `AGENTS.md` in the project root. The template includes model routing and the plain-English communication line as optional sections; use `setup.py --project` without `--model-routing` and/or `--in-english` to omit them.

## Set auto `/compact`

While running `$orchestrate` skill you might overload the context-window and your agent might be working in dumb zone (context rot). You might wanna setup auto-compact.

Set flag in `~/.codex/config.toml`

```toml
model_post_turn_compact_threshold_percent = 50
# model_post_turn_compact_threshold_percent is a post-turn compaction setting.
# It does not necessarily interrupt an ongoing orchestration run to compact midway.
model_auto_compact_token_limit = 129000
# context window size of luna is 258,000 tokens
# 50% of that is 129,000
```
