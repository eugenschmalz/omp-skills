"""Isolated CLI tests for the read-only skill audit scout."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCOUT = Path(__file__).resolve().parents[1] / "scripts/scout_audit.py"


class ScoutAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.skill = self.root / "example"
        self.skill.mkdir()
        (self.skill / "SKILL.md").write_text(
            '---\nname: example\ndescription: "Use for examples. Not for production."\n---\n\n# Example\n',
            encoding="utf-8",
        )
        self.validator = self.root / "validator.py"
        self.validator.write_text(
            'import json\nprint(json.dumps({"errors": [], "warnings": []}))\n', encoding="utf-8"
        )

    def scout(self, target=None, *options):
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [sys.executable, "-B", str(SCOUT), str(target or self.skill), *options],
            capture_output=True, text=True, env=env, check=False,
        )
        return result, json.loads(result.stdout)

    def test_clean_skill_without_governor(self):
        proc, report = self.scout(None, "--no-governor", "--validator", str(self.validator))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(report["verdict"], "clean")
        self.assertEqual(report["validator"]["status"], "ok")
        self.assertEqual(report["governor"]["status"], "skipped")
        self.assertEqual(report["drift"]["total"], 0)

    def test_drift_produces_warnings(self):
        with (self.skill / "SKILL.md").open("a", encoding="utf-8") as file:
            file.write("~/.pi/\njMunch jmunch_tool web_read context7_tool\n")
        proc, report = self.scout(None, "--no-governor", "--validator", str(self.validator))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(report["verdict"], "warnings")
        self.assertTrue(all(count > 0 for count in report["drift"]["counts"].values()))

    def test_missing_and_invalid_targets_fail(self):
        for target in (self.root / "missing", self.root):
            with self.subTest(target=target):
                proc, report = self.scout(target, "--no-governor", "--validator", str(self.validator))
                self.assertEqual(proc.returncode, 1)
                self.assertEqual(report["verdict"], "fail")

    def test_missing_validator_is_degraded(self):
        proc, report = self.scout(None, "--no-governor", "--validator", str(self.root / "missing.py"))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(report["validator"]["status"], "unavailable")
        self.assertTrue(report["degraded_reasons"])
        self.assertEqual(report["verdict"], "warnings")

    def test_legacy_validator_text_fallback(self):
        self.validator.write_text(
            'import sys\nif "--json" in sys.argv:\n print("Usage: validator SKILL"); sys.exit(1)\nprint("Warnings:\\n- Check this\\nSkill is valid!")\n', encoding="utf-8"
        )
        proc, report = self.scout(None, "--no-governor", "--validator", str(self.validator))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(report["validator"]["warnings"], ["Check this"])
        self.assertTrue(report["degraded_reasons"])

    def test_governor_filters_other_skills(self):
        package = self.root / "omp_skill_governor"
        package.mkdir()
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "__main__.py").write_text(
            'import json\nprint(json.dumps({"skills_checked": 2, "errors": [{"target": "other"}], "warnings": [{"target": "example", "message": "warning"}]}))\n', encoding="utf-8"
        )
        proc, report = self.scout(None, "--validator", str(self.validator), "--governor-src", str(self.root))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(report["governor"]["status"], "ok")
        self.assertEqual(report["governor"]["errors"], [])
        self.assertEqual(report["governor"]["skills_checked"], 2)
        self.assertEqual(report["verdict"], "warnings")


if __name__ == "__main__":
    unittest.main()
