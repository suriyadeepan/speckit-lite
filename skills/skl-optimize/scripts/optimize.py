#!/usr/bin/env python3
"""Optimize installed Codex skills from Codex chat history via SkillOpt-Sleep.

Stdlib only. Never edits a live skill: `run` only stages a proposal;
`adopt` applies it (SkillOpt keeps backups).
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

SKILLOPT_REPO = "https://github.com/microsoft/SkillOpt"
SKILLOPT_SHA = "a3c4ed593070f9d6c8378ce4c2af16ec42b321b7"
SELF_NAME = "skl-optimize"


def home() -> Path:
    return Path.home()


def optimize_root() -> Path:
    return home() / ".speckit-lite" / "optimize"


def skills_root() -> Path:
    return home() / ".agents" / "skills"


def codex_home() -> Path:
    env = os.environ.get("CODEX_HOME")
    return Path(env).expanduser() if env else home() / ".codex"


def config_path() -> Path:
    return home() / ".skillopt-sleep" / "config.json"


def runs_path() -> Path:
    return optimize_root() / "runs.json"


def load_runs():
    path = runs_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_runs(runs):
    runs_path().parent.mkdir(parents=True, exist_ok=True)
    runs_path().write_text(json.dumps(runs, indent=2) + "\n", encoding="utf-8")


def find_python310():
    """Return a Python >= 3.10 executable, or None."""
    candidates = []
    if sys.version_info >= (3, 10):
        candidates.append(sys.executable)
    for name in ("python3.13", "python3.12", "python3.11", "python3.10", "python3", "python"):
        found = shutil.which(name)
        if found and found not in candidates:
            candidates.append(found)
    for candidate in candidates:
        try:
            out = subprocess.run(
                [candidate, "-c", "import sys; print(sys.version_info[:2])"],
                capture_output=True, text=True, timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if out.returncode != 0:
            continue
        try:
            major, minor = eval(out.stdout.strip(), {}, {})
        except Exception:
            continue
        if (major, minor) >= (3, 10):
            return candidate
    return None


def preflight(backend):
    """Fail with a one-line fix. Returns (python, git, codex) paths or None."""
    python = find_python310()
    if not python:
        print("Need Python >= 3.10. Fix: install Python 3.10+ and put it on PATH.")
        return None
    git = shutil.which("git")
    if not git:
        print("Need git on PATH. Fix: install git (https://git-scm.com).")
        return None
    codex = shutil.which("codex")
    if not codex:
        print("Need `codex` on PATH. Fix: install Codex CLI and run `codex login`.")
        return None
    if backend != "mock":
        try:
            check = subprocess.run(
                [codex, "login", "status"], capture_output=True, text=True, timeout=30
            )
        except (OSError, subprocess.SubprocessError):
            check = None
        if check is None or check.returncode != 0:
            print("Codex is not logged in. Fix: run `codex login` in a terminal.")
            return None
    return python, git, codex


def snapshot_sessions(src_home, tmp_home):
    """Copy sessions + archived_sessions jsonl flat into tmp_home/archived_sessions.

    SkillOpt's Codex reader only scans <codex-home>/archived_sessions/*.jsonl
    (flat), while live Codex stores sessions nested by date. Copying both,
    flattened, is what makes active sessions harvestable. Originals are only
    read, never modified. Returns the number of snapshot files.
    """
    dest_dir = tmp_home / "archived_sessions"
    dest_dir.mkdir(parents=True, exist_ok=True)
    taken = {}
    count = 0
    sources = []
    for sub in ("sessions", "archived_sessions"):
        base = src_home / sub
        if base.is_dir():
            sources.extend(sorted(base.rglob("*.jsonl")))
    for src in sources:
        digest = hashlib.sha256(src.read_bytes()).hexdigest()[:12]
        name = src.name
        dest = dest_dir / name
        if dest.exists():
            if taken.get(name) == digest:
                continue  # identical copy already there
            stem, suffix = src.stem, src.suffix
            name = f"{stem}-{digest}{suffix}"
            dest = dest_dir / name
            counter = 2
            while dest.exists() and taken.get(name) != digest:
                name = f"{stem}-{digest}-{counter}{suffix}"
                dest = dest_dir / name
                counter += 1
            if dest.exists():
                continue
        shutil.copyfile(src, dest)
        taken[name] = digest
        count += 1
    return count


def ensure_config():
    """Add required keys only if absent. Returns True if config is usable."""
    path = config_path()
    data = {}
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            print(f"Invalid config file: {path}. Fix it or move it aside, then retry.")
            return False
        if not isinstance(data, dict):
            print(f"Invalid config file: {path} (expected a JSON object). Fix it or move it aside, then retry.")
            return False
    conflicts = []
    if "multi_skill_fanout" in data and data["multi_skill_fanout"] is not True:
        conflicts.append("multi_skill_fanout")
    if "evolve_memory" in data and data["evolve_memory"] is not False:
        conflicts.append("evolve_memory")
    if "evidence_log" in data and data["evidence_log"] is not False:
        conflicts.append("evidence_log")
    if conflicts:
        print(
            "Config conflict: " + ", ".join(conflicts) + " in "
            + str(path) + " is set differently. This tool never changes existing "
            "values. Fix: set multi_skill_fanout=true, evolve_memory=false and evidence_log=false, or remove them."
        )
        return False
    changed = False
    if "multi_skill_fanout" not in data:
        data["multi_skill_fanout"] = True
        changed = True
    if "evolve_memory" not in data:
        data["evolve_memory"] = False
        changed = True
    if "evidence_log" not in data:
        data["evidence_log"] = False
        changed = True
    if changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return True


def clone_dir():
    return optimize_root() / "SkillOpt"


def venv_python():
    return optimize_root() / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def ensure_skillopt(python, git):
    """Clone SkillOpt at the pinned SHA + venv on first use. Returns venv python or None."""
    dest = clone_dir()
    if (dest / ".git").is_dir():
        try:
            out = subprocess.run(
                [git, "-C", str(dest), "rev-parse", "HEAD"],
                capture_output=True, text=True, timeout=30,
            )
            head = out.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            head = ""
        if head != SKILLOPT_SHA:
            print(
                f"SkillOpt checkout at {dest} is not the pinned version ({SKILLOPT_SHA[:12]}...). "
                "Fix: remove that folder to re-clone the pinned version."
            )
            return None
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        print(f"First use: cloning SkillOpt (pinned {SKILLOPT_SHA[:12]}...) into {dest}")
        steps = [
            [git, "clone", SKILLOPT_REPO, str(dest)],
            [git, "-C", str(dest), "checkout", SKILLOPT_SHA],
        ]
        for step in steps:
            try:
                done = subprocess.run(step, capture_output=True, text=True, timeout=600)
            except (OSError, subprocess.SubprocessError) as exc:
                print(f"Clone failed: {exc}. Fix: check network/git, then retry.")
                return None
            if done.returncode != 0:
                print("Clone failed. Fix: check network access and git, then retry.")
                return None
    venv_py = venv_python()
    if not venv_py.is_file():
        print("First use: creating venv and installing SkillOpt (no network needed later)...")
        try:
            done = subprocess.run([python, "-m", "venv", str(venv_py.parent.parent)],
                                  capture_output=True, text=True, timeout=600)
            if done.returncode != 0:
                print("Venv creation failed. Fix: install python3-venv / ensure venv works, then retry.")
                return None
            done = subprocess.run(
                [str(venv_py), "-m", "pip", "install", "-e", str(dest)],
                capture_output=True, text=True, timeout=900,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"Install failed: {exc}. Fix: check network, then retry.")
            return None
        if done.returncode != 0:
            print("pip install failed. Fix: check network access, then retry.")
            return None
    return venv_py


def fresh_project():
    stamp = time.strftime("%Y%m%dT%H%M%S")
    path = optimize_root() / "work" / f"{stamp}-{uuid.uuid4().hex}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def run_upstream(venv_py, verb, extra, project):
    cmd = [str(venv_py), "-m", "skillopt_sleep", verb,
           "--project", str(project), "--json"] + extra
    env = dict(os.environ)
    env["PYTHONPATH"] = str(clone_dir()) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    done = subprocess.run(cmd, capture_output=True, text=True, timeout=7200, env=env,
                          cwd=str(clone_dir()) if clone_dir().is_dir() else None)
    return done


def summarize_report(project):
    """Find the newest report.json under project; return (path, score_line)."""
    reports = sorted(project.rglob("report.json"), key=lambda p: p.stat().st_mtime)
    if not reports:
        return None, ""
    path = reports[-1]
    line = ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return path, line
    flat = {}
    for key in ("baseline_score", "candidate_score"):
        if isinstance(data.get(key), (int, float)):
            flat[key] = data[key]

    def walk(obj):
        if isinstance(obj, dict):
            for key, val in obj.items():
                if isinstance(val, (int, float)) and str(key) not in flat and any(
                    token in str(key).lower() for token in ("score", "before", "after", "val", "accuracy")
                ):
                    flat[str(key)] = val
                walk(val)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    walk(data)
    if flat:
        line = ", ".join(f"{k}={v}" for k, v in list(flat.items())[:8])
    return path, line


def cmd_run(args):
    dry = args.dry_run
    backend = "mock" if dry else "codex"
    names = args.skill or []
    if SELF_NAME in names:
        print(f"'{SELF_NAME}' optimizes other skills; it cannot optimize itself.")
        return 2
    if not dry and not names:
        print("No --skill given. Real runs need one named skill (fan-out hints are empty for Codex sessions).")
        print("Example: skl-optimize run --skill plan --dry-run   # preview first")
        print("Example: skl-optimize run --skill plan --yes       # real run")
        return 2

    found = preflight(backend)
    if found is None:
        return 1
    python, git, _codex = found

    targets = {}
    if names:
        for name in names:
            skill_md = skills_root() / name / "SKILL.md"
            if skill_md.is_file():
                targets[name] = skill_md
        if not targets:
            print(f"No matched skills under {skills_root()}: {', '.join(names)}")
            return 0

    tmp_home = Path(tempfile.mkdtemp(prefix="skl-optimize-"))
    project = None
    try:
        count = snapshot_sessions(codex_home(), tmp_home)
        if count == 0:
            print(f"No Codex sessions found in {codex_home()} (sessions/ and archived_sessions/). Nothing to do.")
            return 0
        print(f"Found {count} session file(s) in {codex_home()}.")
        if names:
            print(f"Skills: {', '.join(targets)}")
        else:
            print("Skills: (dry-run preview, no skill selected)")
        print(f"Limits: --sessions {args.sessions}, --tasks {args.tasks}")
        if not dry:
            print("Note: chat excerpts are sent to your model provider and use Codex quota.")
            if not args.yes:
                if not sys.stdin.isatty():
                    print("Not a terminal and no --yes given. Re-run with --yes to confirm.")
                    return 1
                answer = input("Continue? [y/N] ").strip().lower()
                if answer not in ("y", "yes"):
                    print("Aborted. Nothing was changed.")
                    return 1
        if not ensure_config():
            return 1
        venv_py = ensure_skillopt(python, git)
        if venv_py is None:
            return 1

        runs = load_runs()
        todo = targets.items() if names else [(None, None)]
        failures = 0
        for name, skill_md in todo:
            project = fresh_project()
            verb = "dry-run" if dry else "run"
            extra = [
                "--scope", "all", "--source", "codex", "--codex-home", str(tmp_home),
                "--backend", backend, "--skill-root", str(skills_root()),
                "--lookback-hours", "0", "--progress",
                "--max-sessions", str(args.sessions), "--max-tasks", str(args.tasks),
            ]
            if skill_md is not None:
                extra += ["--target-skill-path", str(skill_md)]
            done = run_upstream(venv_py, verb, extra, project)
            if done.returncode != 0:
                failures += 1
                print(f"SkillOpt run failed for {name or 'preview'} (exit {done.returncode}).")
                tail = (done.stderr or done.stdout or "").strip().splitlines()
                for ln in tail[-5:]:
                    print(f"  {ln}")
                print("If nested `codex` failed, run the same command in a terminal.")
                continue
            report_path, score_line = summarize_report(project)
            label = name or "preview"
            if dry:
                print(f"[{label}] dry run only; nothing staged or registered for adoption. Project: {project}")
            else:
                print(f"[{label}] staged (not adopted). Project: {project}")
            if report_path:
                print(f"[{label}] report: {report_path}")
            if score_line:
                print(f"[{label}] scores: {score_line}")
            if name and not dry:
                runs[name] = str(project)
                save_runs(runs)
                print(f"[{label}] adopt with: skl-optimize adopt --skill {name}")
        return 1 if failures else 0
    finally:
        shutil.rmtree(tmp_home, ignore_errors=True)


def cmd_status(args):
    runs = load_runs()
    if not runs:
        print("No optimization runs yet. Run: skl-optimize run --skill NAME --dry-run")
        return 0
    venv_py = venv_python()
    for name, project in sorted(runs.items()):
        print(f"{name}: {project}")
        if venv_py.is_file():
            done = run_upstream(venv_py, "status", [], Path(project))
            out = (done.stdout or "").strip()
            if out:
                print("  " + out.replace("\n", "\n  ")[:2000])
    return 0


def cmd_adopt(args):
    if not args.skill and not args.all:
        print("Adopt needs an explicit selection: --skill NAME... or --all.")
        return 2
    if SELF_NAME in (args.skill or []):
        print(f"'{SELF_NAME}' is excluded from optimization and adoption.")
        return 2
    runs = load_runs()
    if not runs:
        print("No staged runs to adopt. Run `skl-optimize run --skill NAME --yes` first.")
        return 0
    names = sorted(runs) if args.all else list(args.skill)
    venv_py = venv_python()
    if not venv_py.is_file():
        print("SkillOpt is not installed yet. Run a skill first: skl-optimize run --skill NAME --yes")
        return 1
    failures = 0
    for name in names:
        if name == SELF_NAME:
            continue  # belt and braces: never adopt self
        project = runs.get(name)
        if not project:
            print(f"No staged run for skill '{name}'. Nothing adopted for it.")
            continue
        extra = []
        if name:
            extra += ["--skill", name]
        done = run_upstream(venv_py, "adopt", extra, Path(project))
        if done.returncode != 0 and "no_staged_skills" in (done.stdout or ""):
            # Runs made with --target-skill-path stage a legacy skill pair,
            # not per-skill proposals; adopt those without --skill.
            legacy_extra = []
            if name:
                legacy_extra = ["--target-skill-path", str(skills_root() / name / "SKILL.md")]
            done = run_upstream(venv_py, "adopt", legacy_extra, Path(project))
        if done.returncode != 0:
            failures += 1
            print(f"Adopt failed for '{name}' (exit {done.returncode}). SkillOpt keeps backups; live skill unchanged unless it reported success.")
        else:
            print(f"Adopted staged optimization for '{name}' (backup kept by SkillOpt).")
    return 1 if failures else 0


def build_parser():
    parser = argparse.ArgumentParser(prog="skl-optimize", description=__doc__)
    sub = parser.add_subparsers(dest="cmd")

    p_run = sub.add_parser("run", help="stage an optimization (never auto-adopts)")
    p_run.add_argument("--skill", action="append", default=[],
                       help="skill name to optimize (repeatable); required for a real run")
    p_run.add_argument("--sessions", type=int, default=60)
    p_run.add_argument("--tasks", type=int, default=10)
    p_run.add_argument("--dry-run", action="store_true", help="mock backend, report only")
    p_run.add_argument("--yes", action="store_true", help="confirm without prompting")
    p_run.set_defaults(func=cmd_run)

    p_status = sub.add_parser("status", help="show staged runs")
    p_status.set_defaults(func=cmd_status)

    p_adopt = sub.add_parser("adopt", help="apply a staged optimization")
    p_adopt.add_argument("--skill", action="append", default=[])
    p_adopt.add_argument("--all", action="store_true", help="adopt every staged skill")
    p_adopt.set_defaults(func=cmd_adopt)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        # Bare `skl-optimize` means `run` (spec CLI: skl-optimize [run] ...).
        args = parser.parse_args(["run"] + list(argv or sys.argv[1:]))
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
