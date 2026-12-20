#!/bin/sh
# Sync locally authored skills from ~/.agents/skills/ into this repository's skills/ directory.
#
# Only the allowlisted skills below are copied. Downloaded skills that may also
# live in ~/.agents/skills/ (e.g. aws-*, find-skills) are intentionally skipped.

set -eu

SKILLS="analyze autopilot converge decide implement merge orchestrate plan spec-updater tasks"

SCRIPT_DIR=$(CDPATH= cd "$(dirname "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd "$SCRIPT_DIR/.." && pwd)
SOURCE="$HOME/.agents/skills"
DESTINATION="$REPO_ROOT/skills"

if [ ! -d "$SOURCE" ]; then
    printf 'Skills source directory not found: %s\n' "$SOURCE" >&2
    exit 1
fi

mkdir -p "$DESTINATION"

for name in $SKILLS; do
    if [ ! -f "$SOURCE/$name/SKILL.md" ]; then
        printf 'Skill not found: %s/%s/SKILL.md\n' "$SOURCE" "$name" >&2
        exit 1
    fi
    rm -rf "$DESTINATION/$name"
    cp -R "$SOURCE/$name" "$DESTINATION/$name"
    printf 'Synced %s\n' "$name"
done
