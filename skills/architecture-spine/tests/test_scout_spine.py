import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "scout_spine.py"


class ScoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_scout(self, *args, root=None):
        process = subprocess.run(
            [sys.executable, str(SCRIPT), str(root or self.root), *args],
            capture_output=True, text=True, check=False,
        )
        return process, json.loads(process.stdout)

    def test_clean_evidence_and_links(self):
        self.put("docs/architecture/overview.md", "[Decision](../../decisions/0001-first.md)\n```mermaid\na-->b\n```\n")
        self.put("decisions/0001-first.md", "# First\n")
        self.put("decisions/0002-second.md", "# Second\n")
        process, result = self.run_scout()
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["verdict"], "clean")
        self.assertEqual(len(result["adrs"]["files"]), 2)
        overview = next(item for item in result["markdown_checks"] if item["path"].endswith("overview.md"))
        self.assertEqual(overview["mermaid_blocks"], 1)
        self.assertEqual(overview["broken_links"], [])

    def test_non_git_and_zero_commit(self):
        process, result = self.run_scout()
        self.assertEqual(process.returncode, 0)
        self.assertFalse(result["git"]["history_available"])
        init = subprocess.run(["git", "init", "-q", str(self.root)], capture_output=True, text=True, check=False)
        self.assertEqual(init.returncode, 0, init.stderr)
        process, result = self.run_scout()
        self.assertEqual(process.returncode, 0)
        self.assertFalse(result["git"]["history_available"])
        self.assertEqual(result["verdict"], "clean")

    def test_markdown_and_adr_warnings(self):
        self.put("architecture/overview.md", "[Missing](missing.md)\n```mermaid\na-->b\n")
        self.put("decisions/0001-first.md", "# First\n")
        self.put("decisions/ADR-0001-other.md", "# Duplicate\n")
        self.put("decisions/0003-third.md", "# Third\n")
        process, result = self.run_scout()
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["verdict"], "warnings")
        self.assertIn("0001", result["adrs"]["duplicate_prefixes"])
        self.assertEqual(result["adrs"]["gaps"], [2])
        overview = next(item for item in result["markdown_checks"] if item["path"].endswith("overview.md"))
        self.assertEqual(overview["broken_links"], ["missing.md"])
        self.assertTrue(overview["unbalanced_fence"])
        self.assertEqual(overview["mermaid_blocks"], 1)

    def test_skill_name_collision(self):
        self.put(".pi/skills/one/SKILL.md", "---\nname: shared\n---\n")
        self.put(".pi/skills/two/SKILL.md", "---\nname: 'shared'\n---\n")
        self.put(".pi/skills/three/SKILL.md", "---\nname: other\n---\n")
        process, result = self.run_scout("--check-skill-name", "shared")
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["verdict"], "warnings")
        self.assertEqual(len(result["skill_name_collisions"]), 2)

    def test_missing_root(self):
        process, result = self.run_scout(root=self.root / "missing")
        self.assertEqual(process.returncode, 1)
        self.assertFalse(result["exists"])
        self.assertEqual(result["verdict"], "fail")
        self.assertTrue(result["errors"])

    def test_target_scopes_git_status(self):
        init = subprocess.run(["git", "init", "-q", str(self.root)], capture_output=True, text=True, check=False)
        self.assertEqual(init.returncode, 0, init.stderr)
        self.put("one.txt", "one")
        self.put("two.txt", "two")
        process, result = self.run_scout("--target", "one.txt")
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["git"]["status"], ["?? one.txt"])


if __name__ == "__main__":
    unittest.main()
