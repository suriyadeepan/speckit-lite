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
        self.assertIs(data["evidence_log"], False)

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


class UniqueProjectDirTests(TempHomeCase):
    def test_unique_dirs_same_second_and_concurrent(self):
        import concurrent.futures

        mod = load_optimize()
        with mock.patch.object(mod, "home", return_value=self.home):
            paths = [mod.fresh_project() for _ in range(5)]
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                paths += list(pool.map(lambda _: mod.fresh_project(), range(16)))
        self.assertEqual(len(paths), 21)
        self.assertEqual(len({str(p) for p in paths}), 21)
        for path in paths:
            self.assertTrue(path.is_dir())
            self.assertEqual(path.parent.name, "work")


class DryRunRegistryTests(TempHomeCase):
    def _run_with_mocks(self, mod, argv):
        calls = []

        def fake_upstream(venv_py, verb, extra, project):
            calls.append((verb, Path(project)))
            return subprocess.CompletedProcess([], 0, stdout="{}", stderr="")

        args = mod.build_parser().parse_args(argv)
        with mock.patch.object(mod, "home", return_value=self.home), \
             mock.patch.object(mod, "preflight", return_value=("py", "git", "codex")), \
             mock.patch.object(mod, "snapshot_sessions", return_value=1), \
             mock.patch.object(mod, "ensure_skillopt", return_value=Path("/fake/python")), \
             mock.patch.object(mod, "run_upstream", side_effect=fake_upstream), \
             mock.patch.object(mod, "summarize_report", return_value=(None, "")):
            rc = mod.cmd_run(args)
        return rc, calls

    def setUp(self):
        super().setUp()
        skill_md = self.home / ".agents" / "skills" / "decide" / "SKILL.md"
        skill_md.parent.mkdir(parents=True)
        skill_md.write_text("# decide\n", encoding="utf-8")

    def test_dry_run_does_not_register_adoption_candidate(self):
        mod = load_optimize()
        rc, calls = self._run_with_mocks(mod, ["run", "--skill", "decide", "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertEqual(calls[0][0], "dry-run")
        with mock.patch.object(mod, "home", return_value=self.home):
            self.assertEqual(mod.load_runs(), {})

    def test_real_proposal_survives_later_dry_run_and_stays_adoptable(self):
        mod = load_optimize()
        with mock.patch.object(mod, "home", return_value=self.home):
            rc, real_calls = self._run_with_mocks(mod, ["run", "--skill", "decide", "--yes"])
            self.assertEqual(rc, 0)
            registered = mod.load_runs().get("decide")
            self.assertTrue(registered)
            self.assertEqual(Path(registered), real_calls[0][1])
            rc, dry_calls = self._run_with_mocks(mod, ["run", "--skill", "decide", "--dry-run"])
            self.assertEqual(rc, 0)
            self.assertNotEqual(dry_calls[0][1], Path(registered))
            # Registry still points at the real, adoptable run.
            self.assertEqual(mod.load_runs().get("decide"), registered)
            self.assertTrue(Path(registered).is_dir())


class EvidenceLogConfigTests(TempHomeCase):
    def _write_config(self, data):
        cfg = self.home / ".skillopt-sleep" / "config.json"
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return cfg

    def test_evidence_log_disabled_by_default_and_existing_values_preserved(self):
        mod = load_optimize()
        cfg = self._write_config({"backend": "codex", "custom": 7})
        with mock.patch.object(mod, "home", return_value=self.home):
            self.assertTrue(mod.ensure_config())
        data = json.loads(cfg.read_text(encoding="utf-8"))
        self.assertIs(data["evidence_log"], False)
        self.assertEqual(data["backend"], "codex")
        self.assertEqual(data["custom"], 7)

    def test_conflicting_evidence_log_true_aborts_without_changes(self):
        mod = load_optimize()
        cfg = self._write_config({"evidence_log": True, "custom": 1})
        before = cfg.read_text(encoding="utf-8")
        with mock.patch.object(mod, "home", return_value=self.home):
            self.assertFalse(mod.ensure_config())
        self.assertEqual(cfg.read_text(encoding="utf-8"), before)


class AdoptFallbackTests(TempHomeCase):
    def test_adopt_falls_back_to_legacy_pair_when_no_per_skill_proposals(self):
        mod = load_optimize()
        fake_venv = self.home / "venv-python"
        fake_venv.write_text("", encoding="utf-8")
        calls = []

        def fake_upstream(venv_py, verb, extra, project):
            calls.append((verb, list(extra), Path(project)))
            if "--skill" in extra:
                return subprocess.CompletedProcess([], 2, stdout='{"error": "no_staged_skills"}', stderr="")
            return subprocess.CompletedProcess([], 0, stdout="{}", stderr="")

        with mock.patch.object(mod, "home", return_value=self.home):
            mod.save_runs({"decide": "/tmp/some-project"})
            args = mod.build_parser().parse_args(["adopt", "--skill", "decide"])
            with mock.patch.object(mod, "venv_python", return_value=fake_venv), \
                 mock.patch.object(mod, "run_upstream", side_effect=fake_upstream):
                self.assertEqual(mod.cmd_adopt(args), 0)
        self.assertEqual(len(calls), 2)
        self.assertNotIn("--skill", calls[1][1])
        self.assertIn("--target-skill-path", calls[1][1])
