---
name: spec-updater
description: Update a feature spec against a project journal or implementation history. Use when asked to reconcile an existing or initial spec with what the project has decided, built, changed, or deferred.
---

# Spec Updater

Bring an initial or existing feature spec into agreement with the project's durable history while preserving its intent and useful structure. The journal is authoritative for recorded project facts; the spec remains the source for requirements the journal does not supersede.

## Inputs

- The initial/current spec to update.
- The project journal or history source. Treat a named journal as required evidence, not an optional style reference.
- Optionally, the approved plan, canonical requirements, TODO, or related specs when needed to resolve ownership, scope, or terminology.

If a needed input is missing or ambiguous, inspect the project context for its canonical location. If the journal cannot be found, ask for it before making journal-dependent changes; if the user explicitly authorizes proceeding without it, mark affected claims as assumptions and do not present them as verified facts.

## Workflow

1. Read the journal before editing the spec. Find the relevant project conventions, architecture and data facts, feature history, amendments, verification evidence, deferred work, caveats, and dependencies. Read only sections relevant to this spec and its dependencies.
2. Read the entire initial spec and identify its requirements, dependencies, scope, interfaces, constraints, acceptance criteria, and exclusions. Preserve its feature identity and title unless authoritative history records a rename.
3. Reconcile each material claim against the journal:
   - Use recorded implementation names and decisions; do not invent modules, APIs, schemas, migrations, or evidence.
   - Change "build" to "reuse" or "extend" when the journal shows an existing capability.
   - Defer details owned by another feature to that owner rather than duplicating its design.
   - Correct claims that conflict with recorded architecture, schema, status, or decisions.
   - If the feature is already implemented, write the spec as an outcome-oriented account of the accepted behavior, not a changelog. If it is not implemented, keep it forward-looking and apply only established conventions.
   - Keep unresolved details explicit as open questions or assumptions. Never convert absence of journal evidence into a project fact.
4. Preserve every original behavioral requirement unless the journal explicitly supersedes it or the user requests a scope change. When changing or removing a requirement, make the reason reviewable in a short update summary with the relevant journal section or entry.
5. Update the spec in place by default, keeping its filename and structure unless the user requests a format migration or the current structure prevents a clear, accurate spec. Keep the spec concise and focused on externally observable behavior and implementation boundaries.
6. Review the revised spec against both inputs. Ensure dependencies and package scope match, ownership boundaries are clear, unsupported assumptions are removed or flagged, and acceptance criteria describe capabilities to prove rather than copying historical test counts or commit evidence.

## Project-specific guidance

Apply project conventions only when the journal or project instructions establish them and they are relevant to the feature. For example, where applicable, preserve tenant isolation, authentication boundaries, privacy constraints, localization and accessibility requirements, safe write/confirmation flows, and established error behavior. Do not copy conventions from an unrelated feature merely because they appear in an example.

For legacy specs, modernize filenames, headings, dependency notation, or section layout only when requested or clearly required by the target project's established format. Keep the original requirements during any such restructuring and explain journal-driven divergences.

## Deliver

Update the requested spec file, then report:

- The file updated.
- The important changes and why, citing relevant journal sections or entries where possible.
- Any unresolved questions or assumptions.

Do not modify the journal to make it agree with the spec. Do not claim tests or verification were performed unless they were.
