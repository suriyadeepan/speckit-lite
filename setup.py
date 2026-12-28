#!/usr/bin/env python3
"""Install this repository's skills into the current user's Codex skill directory."""

import argparse
import hashlib
import json
import os
import re
import time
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
    "skl-optimize",
    "tasks",
)

def file_hashes(root):
    hashes = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            hashes[str(path.relative_to(root))] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    return hashes


def manifest_path():
    return Path.home() / ".speckit-lite" / "optimize" / "installed-hashes.json"


def load_manifest():
    path = manifest_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_manifest(manifest):
    path = manifest_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def install_command(repo):
    """Install the skl-optimize launcher next to other user commands."""
    script = Path.home() / ".agents" / "skills" / "skl-optimize" / "scripts" / "optimize.py"
    bin_dir = Path.home() / ".local" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        target = bin_dir / "skl-optimize.cmd"
        target.write_text(f'@echo off\r\npython "{script}" %*\r\n', encoding="utf-8")
    else:
        target = bin_dir / "skl-optimize"
        target.write_text(f'#!/bin/sh\nexec python3 "{script}" "$@"\n', encoding="utf-8")
        target.chmod(0o755)
    print(f"Installed command: {target}")
    path_entries = [Path(e).expanduser() for e in os.environ.get("PATH", "").split(os.pathsep) if e]
    if bin_dir not in path_entries:
        print(f"Warning: {bin_dir} is not on PATH. Add it to use `skl-optimize` (shell profiles not edited).")



def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--update",
        action="store_true",
        help="replace existing installed copies of these skills",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite locally modified installed skills after backing them up",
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
    manifest = load_manifest()
    for name in SKILLS:
        source = repo / "skills" / name
        if not source.is_dir() or not (source / "SKILL.md").is_file():
            print(f"Missing skill source: {source}", file=sys.stderr)
            return 1
        destination = destination_root / name
        if destination.exists() and not (args.update or args.force):
            skipped.append(name)
            continue
        if destination.exists():
            current = file_hashes(destination)
            baseline = manifest.get(name)
            if baseline is None:
                # No record of what we installed: preserve current files and
                # record them as the baseline, rather than overwriting work
                # we cannot prove is unchanged (e.g. adopted optimizations).
                manifest[name] = current
                save_manifest(manifest)
                print(f"Kept (no install baseline to compare): {name}")
                skipped.append(name)
                continue
            if current != baseline and not args.force:
                print(f"Kept locally modified skill (use --force to overwrite after backup): {name}")
                skipped.append(name)
                continue
            if args.force:
                backup_root = Path.home() / ".agents" / "skills-backups"
                backup_root.mkdir(parents=True, exist_ok=True)
                stamp = time.strftime("%Y%m%dT%H%M%S")
                backup = backup_root / f"{name}-{stamp}"
                counter = 2
                while backup.exists():
                    backup = backup_root / f"{name}-{stamp}-{counter}"
                    counter += 1
                shutil.copytree(destination, backup)
                print(f"Backed up: {name} -> {backup}")
            shutil.rmtree(destination)
        shutil.copytree(source, destination)
        manifest[name] = file_hashes(destination)
        save_manifest(manifest)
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
    install_command(repo)
    print(f"Skills directory: {destination_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
