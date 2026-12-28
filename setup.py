#!/usr/bin/env python3
"""Install this repository's skills into the current user's Codex skill directory."""

import argparse
import re
import shutil
import sys
from pathlib import Path

SKILLS = (
    "analyze",
    "autopilot",
    "converge",
    "decide",
    "implement",
    "merge",
    "orchestrate",
    "plan",
    "spec-updater",
    "tasks",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--update",
        action="store_true",
        help="replace existing installed copies of these skills",
    )
    parser.add_argument(
        "--project",
        type=Path,
        help="copy AGENTS.template.md into this project as AGENTS.md",
    )
    parser.add_argument(
        "--model-routing",
        action="store_true",
        help="include the optional model-routing section in the project AGENTS.md",
    )
    parser.add_argument(
        "--in-english",
        action="store_true",
        help="include the optional plain-English communication line in the project AGENTS.md",
    )
    args = parser.parse_args()

    if args.model_routing and not args.project:
        parser.error("--model-routing requires --project")
    if args.in_english and not args.project:
        parser.error("--in-english requires --project")

    repo = Path(__file__).resolve().parent
    project = args.project.expanduser().resolve() if args.project else None
    template = repo / "AGENTS.template.md"
    if project and not project.is_dir():
        print(f"Project directory does not exist: {project}", file=sys.stderr)
        return 1
    if project and not template.is_file():
        print(f"Missing agent instructions template: {template}", file=sys.stderr)
        return 1

    destination_root = Path.home() / ".agents" / "skills"
    destination_root.mkdir(parents=True, exist_ok=True)

    copied = []
    skipped = []
    for name in SKILLS:
        source = repo / "skills" / name
        if not source.is_dir() or not (source / "SKILL.md").is_file():
            print(f"Missing skill source: {source}", file=sys.stderr)
            return 1
        destination = destination_root / name
        if destination.exists():
            if not args.update:
                skipped.append(name)
                continue
            shutil.rmtree(destination)
        shutil.copytree(source, destination)
        copied.append(name)

    if project:
        destination = project / "AGENTS.md"
        if destination.exists() and not args.update:
            print(f"AGENTS.md already exists (unchanged): {destination}")
            print("Use --update to replace it.")
        else:
            content = template.read_text(encoding="utf-8")
            if not args.model_routing:
                content = re.sub(
                    r"\n?<!-- Optional section: include with setup\.py --model-routing -->\n## Model routing\n.*?(?=\n?<!-- Optional section: include with setup\.py --in-english -->|\Z)",
                    "\n",
                    content,
                    flags=re.DOTALL,
                )
            if not args.in_english:
                content = re.sub(
                    r"\n?<!-- Optional section: include with setup\.py --in-english -->\n- \*\*Communication:\*\*.*?(?=\Z)",
                    "\n",
                    content,
                    flags=re.DOTALL,
                )
            destination.write_text(content, encoding="utf-8")
            print(f"Installed project instructions: {destination}")

    if copied:
        print(f"Installed: {', '.join(copied)}")
    if skipped:
        print(f"Already present (unchanged): {', '.join(skipped)}")
        print("Use --update to replace these installed copies.")
    print(f"Skills directory: {destination_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
