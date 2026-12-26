import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/export_skill.py"


class ExportSkillTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.src = self.root / "source"
        self.src.mkdir()
        self.stage = self.root / "staged"
        self.archive = self.root / "skill.zip"
        self.missing_validator = self.root / "missing-validator.py"

    def run_export(self, *args):
        proc = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                              capture_output=True, text=True, check=False)
        return proc, json.loads(proc.stdout)

    def verify_args(self):
        return ["--personal-markers", "unlikely-marker-xyz", "--validator", self.missing_validator]

    def test_stage_excludes_and_preserves_source(self):
        for name in (".git/config", ".env", ".env.local", "__pycache__/x.pyc", "x.pyc", "keep.txt"):
            path = self.src / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("content")
        (self.src / "link").symlink_to(self.src / "keep.txt")
        before = sorted(p.relative_to(self.src).as_posix() for p in self.src.rglob("*"))
        proc, result = self.run_export("stage", self.src, "--staging-dir", self.stage)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(result["staged_files"], ["keep.txt"])
        self.assertEqual(set(result["excluded"]), {".git", ".env", ".env.local", "__pycache__", "x.pyc", "link"})
        self.assertEqual(before, sorted(p.relative_to(self.src).as_posix() for p in self.src.rglob("*")))
        self.assertEqual((self.src / "keep.txt").read_text(), "content")

    def test_recursion_guards(self):
        proc, _ = self.run_export("stage", self.src, "--staging-dir", self.src / "nested")
        self.assertEqual(proc.returncode, 1)
        self.assertFalse((self.src / "nested").exists())
        self.stage.mkdir()
        for out in (self.stage / "file.zip", self.src / "file.zip"):
            proc, _ = self.run_export("pack", self.stage, "--out", out, "--src", self.src, *self.verify_args())
            self.assertEqual(proc.returncode, 1)
            self.assertFalse(out.exists())

    def test_canary_is_redacted_from_verify_and_pack(self):
        self.stage.mkdir()
        canary = "CANARY_PERSONAL_LINE_777"
        (self.stage / "data.txt").write_text(canary + "\n")
        args = ["--personal-markers", canary, "--validator", self.missing_validator]
        for command in (("verify", self.stage, *args),
                        ("pack", self.stage, "--out", self.archive, *args)):
            proc, result = self.run_export(*command)
            self.assertEqual(proc.returncode, 1)
            report = result if command[0] == "verify" else result["verify"]
            self.assertGreaterEqual(report["scan"]["hard_count"], 1)
            self.assertNotIn(canary, proc.stdout)
            self.assertNotIn(canary, proc.stderr)
        self.assertFalse(self.archive.exists())

    def test_secret_assignment_is_hard_and_redacted(self):
        self.stage.mkdir()
        canary = "CANARY_SECRET_VALUE_999"
        (self.stage / "config.txt").write_text(f"API_KEY={canary}\npassword: {canary}\n")
        for command in (("verify", self.stage, *self.verify_args()),
                        ("pack", self.stage, "--out", self.archive, *self.verify_args())):
            proc, result = self.run_export(*command)
            self.assertEqual(proc.returncode, 1)
            report = result if command[0] == "verify" else result["verify"]
            self.assertGreaterEqual(report["scan"]["hard_count"], 2)
            self.assertNotIn(canary, proc.stdout)
            self.assertNotIn(canary, proc.stderr)
        self.assertFalse(self.archive.exists())

    def test_prose_secret_policy_is_soft_and_allows_pack(self):
        self.stage.mkdir()
        (self.stage / "SKILL.md").write_text("Never expose secrets, passwords, or an api_key in logs.\n")
        proc, report = self.run_export("verify", self.stage, *self.verify_args())
        self.assertEqual(proc.returncode, 0, report)
        self.assertEqual(report["scan"]["hard_count"], 0)
        self.assertGreaterEqual(report["scan"]["soft_count"], 1)
        proc, packed = self.run_export("pack", self.stage, "--out", self.archive, *self.verify_args())
        self.assertEqual(proc.returncode, 0, packed)
        self.assertTrue(self.archive.is_file())
    def test_syntax_errors(self):
        self.stage.mkdir()
        (self.stage / "broken.py").write_text("def broken(:\n")
        (self.stage / "broken.sh").write_text("if then\n")
        proc, result = self.run_export("verify", self.stage, *self.verify_args())
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(set(result["syntax"]["errors"]), {"broken.py", "broken.sh"})

    def test_happy_path_and_deterministic_archive(self):
        (self.src / "main.py").write_text("print('hello')\n")
        (self.src / "run.sh").write_text("#!/bin/sh\necho hello\n")
        proc, staged = self.run_export("stage", self.src, "--staging-dir", self.stage)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        proc, report = self.run_export("verify", self.stage, *self.verify_args())
        self.assertEqual(proc.returncode, 0, report)
        self.assertTrue(report["ok"])
        proc, result = self.run_export("pack", self.stage, "--out", self.archive, *self.verify_args())
        self.assertEqual(proc.returncode, 0, result)
        with zipfile.ZipFile(self.archive) as archive:
            self.assertEqual(archive.namelist(), staged["staged_files"])
            for name in archive.namelist():
                self.assertEqual(archive.read(name), (self.stage / name).read_bytes())
        original = self.archive.read_bytes()
        proc, _ = self.run_export("pack", self.stage, "--out", self.archive, *self.verify_args())
        self.assertEqual(proc.returncode, 1)
        proc, _ = self.run_export("pack", self.stage, "--out", self.archive, "--force", *self.verify_args())
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(original, self.archive.read_bytes())

    def _make_skill(self, name: str, body: str = "Clean skill.\n", with_script: bool = False) -> Path:
        skill = self.root / "pool" / name
        skill.mkdir(parents=True, exist_ok=True)
        (skill / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: \"Use for {name} tasks. Not for other tasks.\"\n---\n\n## When to Activate\n\n{body}",
            encoding="utf-8",
        )
        if with_script:
            (skill / "scripts").mkdir()
            (skill / "scripts/run.py").write_text("print('ok')\n", encoding="utf-8")
            (skill / "tests").mkdir()
            (skill / "tests/test_run.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_one(self): pass\n", encoding="utf-8")
        return skill

    def test_batch_stage_verify_and_redaction(self):
        alpha = self._make_skill("alpha")
        beta = self._make_skill("beta", body="CANARY_BATCH_SECRET_42\n")
        staging_root = self.root / "batch-stage"
        proc, staged = self.run_export("batch-stage", alpha, beta, "--staging-root", staging_root)
        self.assertEqual(proc.returncode, 0, staged)
        self.assertEqual(staged["count"], 2)
        self.assertTrue((staging_root / ".batch-manifest.json").is_file())
        proc, verified = self.run_export(
            "batch-verify", "--staging-root", staging_root,
            "--personal-markers", "CANARY_BATCH_SECRET_42", "--validator", self.missing_validator,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertEqual((verified["total"], verified["passed"], verified["failed"]), (2, 1, 1))
        self.assertNotIn("CANARY_BATCH_SECRET_42", proc.stdout)
        self.assertNotIn("CANARY_BATCH_SECRET_42", proc.stderr)

    def test_batch_stage_rejects_duplicate_names(self):
        first = self._make_skill("dup")
        second = self.root / "other/dup"
        second.mkdir(parents=True)
        (second / "SKILL.md").write_text("content", encoding="utf-8")
        proc, result = self.run_export("batch-stage", first, second, "--staging-root", self.root / "batch-dup")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("duplicate", result["errors"][0])

    def test_batch_sync_enforces_full_read_gate_and_dry_run(self):
        alpha = self._make_skill("alpha", with_script=True)
        staging_root = self.root / "batch-gate"
        dist_dir = self.root / "dist"
        repo_skills = self.root / "repo-skills"
        self.run_export("batch-stage", alpha, "--staging-root", staging_root)
        proc, blocked = self.run_export(
            "batch-sync", "--staging-root", staging_root,
            "--dist-dir", dist_dir, "--repo-skills-dir", repo_skills, *self.verify_args(),
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("--confirm-full-read", blocked["errors"][0])
        self.assertFalse(dist_dir.exists())
        self.assertFalse(repo_skills.exists())
        proc, dry = self.run_export(
            "batch-sync", "--staging-root", staging_root,
            "--dist-dir", dist_dir, "--repo-skills-dir", repo_skills, "--dry-run", *self.verify_args(),
        )
        self.assertEqual(proc.returncode, 0, dry)
        self.assertTrue(dry["dry_run"])
        self.assertEqual(len(dry["readme_rows"]), 1)
        self.assertIn("Script-backed | 1", dry["readme_rows"][0])
        self.assertFalse(dist_dir.exists())

    def test_batch_sync_is_atomic_on_single_skill_failure(self):
        alpha = self._make_skill("alpha")
        broken = self._make_skill("broken", body="CANARY_FAIL_ATOMIC\n")
        staging_root = self.root / "batch-atomic"
        dist_dir = self.root / "dist-atomic"
        repo_skills = self.root / "repo-atomic"
        self.run_export("batch-stage", alpha, broken, "--staging-root", staging_root)
        proc, res = self.run_export(
            "batch-sync", "--staging-root", staging_root,
            "--dist-dir", dist_dir, "--repo-skills-dir", repo_skills,
            "--confirm-full-read", "--personal-markers", "CANARY_FAIL_ATOMIC",
            "--validator", self.missing_validator,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(dist_dir.exists())
        self.assertFalse(repo_skills.exists())
        self.assertNotIn("CANARY_FAIL_ATOMIC", proc.stdout)

    def test_batch_sync_happy_path_and_force_guard(self):
        alpha = self._make_skill("alpha", with_script=True)
        beta = self._make_skill("beta")
        staging_root = self.root / "batch-ok"
        dist_dir = self.root / "dist-ok"
        repo_skills = self.root / "repo-ok"
        self.run_export("batch-stage", alpha, beta, "--staging-root", staging_root)
        proc, synced = self.run_export(
            "batch-sync", "--staging-root", staging_root,
            "--dist-dir", dist_dir, "--repo-skills-dir", repo_skills,
            "--confirm-full-read", *self.verify_args(),
        )
        self.assertEqual(proc.returncode, 0, synced)
        self.assertTrue((dist_dir / "alpha.zip").is_file())
        self.assertTrue((dist_dir / "beta.zip").is_file())
        self.assertTrue((repo_skills / "alpha/SKILL.md").is_file())
        self.assertTrue((repo_skills / "beta/SKILL.md").is_file())
        self.assertEqual(len(synced["readme_rows"]), 2)
        proc, conflict = self.run_export(
            "batch-sync", "--staging-root", staging_root,
            "--dist-dir", dist_dir, "--repo-skills-dir", repo_skills,
            "--confirm-full-read", *self.verify_args(),
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("--force", conflict["errors"][0])
        proc, forced = self.run_export(
            "batch-sync", "--staging-root", staging_root,
            "--dist-dir", dist_dir, "--repo-skills-dir", repo_skills,
            "--confirm-full-read", "--force", *self.verify_args(),
        )
        self.assertEqual(proc.returncode, 0, forced)


if __name__ == "__main__":
    unittest.main()
