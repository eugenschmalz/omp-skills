"""A2 contract for the installed Python/Shell analyzers; use managed TMPDIR."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


GUARD = Path(__file__).resolve().parents[1] / "scripts" / "guard.py"


class GuardA2(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        work = Path(temp.name).resolve()
        self.repo = work / "repo"
        self.repo.mkdir()
        self.home = work / "home"
        self.home.mkdir()
        self.missing = work / "missing"
        self.missing.mkdir()
        self.slow = work / "slow"
        self.slow.mkdir()
        git = shutil.which("git")
        if git is None:
            self.fail("A2 fixtures require Git")
        for path in (self.missing, self.slow):
            (path / "git").symlink_to(git)
        mock = self.slow / "shfmt"
        mock.write_text("#!/bin/sh\nexec sleep 8\n", encoding="utf-8")
        (self.slow / "sleep").symlink_to(shutil.which("sleep"))
        mock.chmod(0o700)
        self.env = {
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.home),
            "XDG_CACHE_HOME": str(self.home),
            "RUFF_CACHE_DIR": str(self.home / "ruff-cache"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "LC_ALL": "C",
            "RAYON_NUM_THREADS": "2",
        }
        subprocess.run(
            [git, "init", "-q", "--template=", str(self.repo)],
            env=self.env, check=True, timeout=5,
        )
        self.fixture("ruff.toml", "line-length = 88\n")
        self.sources = []

    def fixture(self, name, content):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def source(self, name, content):
        self.sources.append(self.fixture(name, content))
        return name

    def tools(self):
        paths = {
            name: shutil.which(name) for name in ("git", "ruff", "shellcheck", "shfmt")
        }
        return os.pathsep.join(dict.fromkeys(str(Path(path).parent) for path in paths.values() if path))

    def invoke(self, path, expected, *args, seconds=4):
        def snapshot():
            state = {}
            for file in self.sources:
                stat = file.stat()
                state[file] = (file.read_bytes(), stat.st_ino, stat.st_mtime_ns, stat.st_ctime_ns)
            return state

        before = snapshot()
        result = subprocess.run(
            [sys.executable, "-I", str(GUARD), "--timeout", str(seconds), *args],
            cwd=self.repo, env={**self.env, "PATH": str(path)},
            capture_output=True, text=True, timeout=12,
        )
        self.assertEqual(snapshot(), before, "check-only changed fixture sources")
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    @unittest.skipUnless(all(shutil.which(t) for t in ("git", "ruff", "shellcheck", "shfmt")), "real analyzers unavailable")
    def test_clean_git_discovery(self):
        self.source("clean.py", "answer = 42\n")
        self.source("clean.sh", '#!/bin/sh\nprintf "%s\\n" ok\n')
        result = self.invoke(self.tools(), 0, "--json")
        report = json.loads(result.stdout)
        self.assertTrue(report["ok"])
        self.assertEqual(set(report["files"]), {"clean.py", "clean.sh"})

    @unittest.skipUnless(all(shutil.which(t) for t in ("git", "ruff", "shellcheck", "shfmt")), "real analyzers unavailable")
    def test_real_lint_findings(self):
        py = self.source("lint.py", "import os\n")
        sh = self.source("lint.sh", '#!/bin/sh\nvalue=$1\nprintf "%s\\n" $value\n')
        report = json.loads(self.invoke(self.tools(), 1, "--json", py, sh).stdout)
        findings = {(hit["file"], hit["code"]) for hit in report["findings"]}
        self.assertIn((py, "F401"), findings)
        self.assertIn((sh, "SC2086"), findings)

    @unittest.skipUnless(all(shutil.which(t) for t in ("git", "ruff", "shellcheck", "shfmt")), "real analyzers unavailable")
    def test_ruff_format_finds_both_paths_without_lint_findings(self):
        first = self.source("format.py", "answer= 42\n")
        second = self.source("nested/format me.py", "answer= 42\n")
        clean = self.source("nested/clean.py", "answer = 42\n")
        report = json.loads(self.invoke(self.tools(), 1, "--json", first, second, clean).stdout)
        self.assertEqual(
            {(hit["file"], hit["tool"], hit["code"]) for hit in report["findings"]},
            {(first, "ruff-format", "FMT"), (second, "ruff-format", "FMT")},
        )
        self.assertEqual(len(report["findings"]), 2)

    @unittest.skipUnless(all(shutil.which(t) for t in ("git", "ruff", "shellcheck", "shfmt")), "real analyzers unavailable")
    def test_shfmt_listing_is_a_finding(self):
        sh = self.source("format.sh", "#!/bin/sh\necho    ok\n")
        result = self.invoke(self.tools(), 1, sh)
        self.assertIn("  format.sh FMT needs formatting\n", result.stdout)

    @unittest.skipUnless(all(shutil.which(t) for t in ("git", "ruff", "shellcheck", "shfmt")), "real analyzers unavailable")
    def test_malformed_shell_is_not_formatting(self):
        sh = self.source("invalid.sh", "#!/bin/sh\nif true; then\n")
        report = json.loads(self.invoke(self.tools(), 1, "--json", sh).stdout)
        self.assertIn((sh, "shellcheck", "SC1072"), {
            (hit["file"], hit["tool"], hit["code"]) for hit in report["findings"]
        })
        formatter_hits = [
            (hit["file"], hit["code"], hit["message"])
            for hit in report["findings"] if hit["tool"] == "shfmt"
        ]
        self.assertEqual(formatter_hits, [(sh, "ERR", 'if statement must end with "fi"')])

    def test_missing_tools_is_no_verdict_in_text_and_json(self):
        py = self.source("clean.py", "answer = 42\n")
        sh = self.source("clean.sh", "#!/bin/sh\necho ok\n")
        text = self.invoke(self.missing, 2, py, sh).stdout
        self.assertIn("summary: no verdict", text)
        self.assertIn("note: python: ruff not found", text)
        report = json.loads(self.invoke(self.missing, 2, "--json", py, sh).stdout)
        self.assertIs(report["ok"], False)
        self.assertFalse(report["findings"])

    def test_timeout_is_no_verdict(self):
        sh = self.source("clean.sh", "#!/bin/sh\necho ok\n")
        result = self.invoke(self.slow, 2, sh, seconds=1)
        self.assertIn("summary: no verdict", result.stdout)
        self.assertIn("note: shfmt: failed (timeout after 1s)", result.stdout)
        self.assertNotIn(" FMT ", result.stdout)


if __name__ == "__main__":
    unittest.main()
