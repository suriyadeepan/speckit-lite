import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OPTIMIZE = REPO / "skills" / "skl-optimize" / "scripts" / "optimize.py"


def load_optimize():
    spec = importlib.util.spec_from_file_location("optimize", OPTIMIZE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TempHomeCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir()
        self.env = dict(os.environ)
        self.env["HOME"] = str(self.home)
        self.env.pop("CODEX_HOME", None)
        # Fake codex/git on PATH so preflight passes without real tools.
        fakebin = Path(self.tmp.name) / "bin"
        fakebin.mkdir()
        for tool in ("codex", "git"):
            script = fakebin / tool
            script.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            script.chmod(0o755)
        self.env["PATH"] = str(fakebin) + os.pathsep + self.env.get("PATH", "")

    def tearDown(self):
        self.tmp.cleanup()

    def run_setup(self, *extra):
        return subprocess.run(
            [sys.executable, str(REPO / "setup.py"), *extra],
            capture_output=True, text=True, env=self.env, cwd=str(REPO), timeout=120,
        )

    def run_optimize(self, *extra):
        return subprocess.run(
            [sys.executable, str(OPTIMIZE), *extra],
            capture_output=True, text=True, env=self.env, timeout=120,
        )


class SetupInstallTests(TempHomeCase):
    def test_install_creates_skill_command_and_is_idempotent(self):
        first = self.run_setup()
        self.assertEqual(first.returncode, 0, first.stderr)
        skill = self.home / ".agents" / "skills" / "skl-optimize" / "SKILL.md"
        self.assertTrue(skill.is_file())
        cmd = self.home / ".local" / "bin" / "skl-optimize"
        self.assertTrue(cmd.is_file())
        self.assertTrue(os.access(cmd, os.X_OK))
        second = self.run_setup()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("Already present", second.stdout)

    def test_update_preserves_modified_skill_and_force_backs_up(self):
        self.assertEqual(self.run_setup().returncode, 0)
        target = self.home / ".agents" / "skills" / "plan" / "SKILL.md"
        original_len = len(target.read_text(encoding="utf-8"))
        target.write_text(target.read_text(encoding="utf-8") + "\nadopted optimization\n",
                          encoding="utf-8")
        upd = self.run_setup("--update")
        self.assertEqual(upd.returncode, 0, upd.stderr)
        self.assertIn("adopted optimization", target.read_text(encoding="utf-8"))
        self.assertIn("locally modified", upd.stdout)
        forced = self.run_setup("--force")
        self.assertEqual(forced.returncode, 0, forced.stderr)
        restored = target.read_text(encoding="utf-8")
        self.assertNotIn("adopted optimization", restored)
        self.assertEqual(len(restored), original_len)
        backups = list((self.home / ".agents" / "skills-backups").glob("plan-*"))
        self.assertEqual(len(backups), 1)
        self.assertIn("adopted optimization",
                      (backups[0] / "SKILL.md").read_text(encoding="utf-8"))


class OptimizeUnitTests(TempHomeCase):
    def test_snapshot_both_active_and_archived_originals_unchanged(self):
        mod = load_optimize()
        codex_home = self.home / ".codex"
        active = codex_home / "sessions" / "2026" / "01" / "01" / "rollout-a.jsonl"
        archived = codex_home / "archived_sessions" / "rollout-b.jsonl"
        dupe = codex_home / "sessions" / "2026" / "01" / "02" / "rollout-b.jsonl"
        for path, text in ((active, "active"), (archived, "archived"), (dupe, "other-b")):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        tmp_home = Path(self.tmp.name) / "snap-home"
        count = mod.snapshot_sessions(codex_home, tmp_home)
        self.assertEqual(count, 3)
        names = sorted(p.name for p in (tmp_home / "archived_sessions").glob("*.jsonl"))
        self.assertEqual(len(names), 3)
        self.assertEqual(active.read_text(encoding="utf-8"), "active")
        self.assertEqual(archived.read_text(encoding="utf-8"), "archived")

    def test_config_preserves_existing_values(self):
        mod = load_optimize()
        cfg = self.home / ".skillopt-sleep" / "config.json"
        cfg.parent.mkdir(parents=True)
        cfg.write_text(json.dumps({"backend": "codex", "custom": 1}), encoding="utf-8")
        with mock.patch.object(mod, "home", return_value=self.home):
            self.assertTrue(mod.ensure_config())
        data = json.loads(cfg.read_text(encoding="utf-8"))
        self.assertEqual(data["backend"], "codex")
        self.assertEqual(data["custom"], 1)
        self.assertIs(data["multi_skill_fanout"], True)
        self.assertIs(data["evolve_memory"], False)

    def test_config_conflict_aborts_without_changes(self):
        mod = load_optimize()
        cfg = self.home / ".skillopt-sleep" / "config.json"
        cfg.parent.mkdir(parents=True)
        cfg.write_text(json.dumps({"evolve_memory": True}), encoding="utf-8")
        with mock.patch.object(mod, "home", return_value=self.home):
            self.assertFalse(mod.ensure_config())
        self.assertEqual(json.loads(cfg.read_text(encoding="utf-8")), {"evolve_memory": True})

    def test_config_invalid_json_aborts(self):
        mod = load_optimize()
        cfg = self.home / ".skillopt-sleep" / "config.json"
        cfg.parent.mkdir(parents=True)
        cfg.write_text("{nope", encoding="utf-8")
        with mock.patch.object(mod, "home", return_value=self.home):
            self.assertFalse(mod.ensure_config())


class OptimizeCliTests(TempHomeCase):
    def test_no_history_clear_message_exit0_no_skill_writes(self):
        self.assertEqual(self.run_setup().returncode, 0)
        plan_md = self.home / ".agents" / "skills" / "plan" / "SKILL.md"
        before = plan_md.read_text(encoding="utf-8")
        result = self.run_optimize("run", "--skill", "plan", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("No Codex sessions found", result.stdout)
        self.assertEqual(plan_md.read_text(encoding="utf-8"), before)

    def test_bare_real_run_requires_skill(self):
        result = self.run_optimize("run", "--yes")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--skill", result.stdout)

    def test_status_with_no_runs_exit0(self):
        result = self.run_optimize("status")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("No optimization runs yet", result.stdout)

    def test_adopt_without_selection_exit2(self):
        result = self.run_optimize("adopt")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
