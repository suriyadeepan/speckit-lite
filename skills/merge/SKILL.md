---
name: merge
description: Merge the current feature branch into main via a GitHub PR, then switch locally to main and fast-forward pull. Use only when the user invokes $merge on a pushed feature branch whose work is complete and tested.
---

# Merge a feature branch via GitHub PR

Outcome: PR created (or reused) → merged on GitHub if possible → local `main` checked out and fast-forwarded to the merged remote `main`.

## Preconditions (fail fast, report instead of guessing)

1. `git status` clean, except paths the repo rules say to ignore (e.g. `docs/user/` in legal). Never carry, stash, or discard uncommitted changes to make this work — stop and ask if dirty.
2. On a feature branch (not `main`), pushed and up to date with its remote (`git status -sb`, ahead/behind = 0/0). Push first only if the branch is merely unpushed.
3. Work is complete and tests pass per the feature TODO/journal. If a required check is red or unverified, stop and report — do not merge around it.

## Steps

1. **Create or reuse the PR**
   - Reuse an existing open PR for this branch if one exists (`gh pr view --json number,url,state`).
   - Otherwise: `gh pr create --base main --head <branch>` with a concise title and body (what changed, test evidence, caveats from the journal).
2. **Merge if possible**
   - Check `gh pr view --json mergeable,mergeStateStatus,statusCheckRollup`.
   - If checks are pending, wait for them (`gh pr checks --watch`); if any fail, or state is CONFLICTING/DIRTY/BLOCKED, stop: report the exact blocker and PR URL. Do not resolve conflicts, rebase, or force-push without explicit approval.
   - Merge preserving history: `gh pr merge --merge` (no squash/rebase unless the repo's established convention differs). Never force-push.
3. **Switch to main and pull**
   - `git switch main && git pull --ff-only origin main`
   - Verify local `main` HEAD equals the PR merge commit (`gh pr view --json mergeCommit`).
4. **Report**
   - PR URL, merge commit, CI result, and confirmation that local `main` is up to date.
   - Leave the remote feature branch in place unless the user asked to delete it; mention it can be removed on request.

## Hard stops

- No merge if checks fail, branch is unpushed/dirty, or tests are unverified.
- No conflict resolution, rebasing, force-push, or remote-branch deletion without explicit user approval.
