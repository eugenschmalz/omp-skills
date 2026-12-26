#!/usr/bin/env python3
"""Regression tests for the standalone session-handoff validator."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = SKILL_ROOT / "scripts" / "validate_handoff.py"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
MARKERS = (
    "objective",
    "authority",
    "constraints",
    "snapshot",
    "completed",
    "open-work",
    "freshness",
    "approvals",
    "verification",
    "done",
    "output",
)


def valid_handoff(markers: tuple[str, ...] = MARKERS) -> str:
    sections = "\n\n".join(
        f"<!-- handoff:{marker} -->\n## {marker.replace('-', ' ').title()}\nEvidence."
        for marker in markers
    )
    return (
        "---\n"
        "description: Resume one verified project workflow safely\n"
        "---\n\n"
        "# Standalone handoff\n\n"
        f"{sections}\n"
    )


def run_validator(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(VALIDATOR), str(path)],
        check=False,
        capture_output=True,
        text=True,
        env=ENV,
    )


class HandoffValidatorTests(unittest.TestCase):
    def test_accepts_complete_ordered_handoff(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "resume.md"
            target.write_text(valid_handoff(), encoding="utf-8")
            result = run_validator(target)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("Handoff is valid", result.stdout)

    def test_rejects_missing_marker(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "resume.md"
            target.write_text(
                valid_handoff(tuple(marker for marker in MARKERS if marker != "freshness")),
                encoding="utf-8",
            )
            result = run_validator(target)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("missing marker", result.stdout.lower())

    def test_rejects_duplicate_marker(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "resume.md"
            target.write_text(
                valid_handoff() + "\n<!-- handoff:objective -->\n",
                encoding="utf-8",
            )
            result = run_validator(target)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("duplicate marker", result.stdout.lower())

    def test_rejects_out_of_order_markers(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            markers = list(MARKERS)
            markers[3], markers[4] = markers[4], markers[3]
            target = Path(temp_dir) / "resume.md"
            target.write_text(valid_handoff(tuple(markers)), encoding="utf-8")
            result = run_validator(target)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("order", result.stdout.lower())

    def test_rejects_unresolved_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "resume.md"
            target.write_text(valid_handoff() + "\n{{UNRESOLVED}}\n", encoding="utf-8")
            result = run_validator(target)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("placeholder", result.stdout.lower())

    def test_rejects_missing_description(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "resume.md"
            target.write_text(
                valid_handoff().replace(
                    "description: Resume one verified project workflow safely\n", ""
                ),
                encoding="utf-8",
            )
            result = run_validator(target)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("description", result.stdout.lower())

    def test_rejects_symlink_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.md"
            source.write_text(valid_handoff(), encoding="utf-8")
            target = root / "linked.md"
            target.symlink_to(source)
            result = run_validator(target)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("symlink", result.stdout.lower())

    def test_rejects_symlink_parent_component(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            real = root / "real"
            real.mkdir()
            (real / "resume.md").write_text(valid_handoff(), encoding="utf-8")
            linked = root / "linked"
            linked.symlink_to(real, target_is_directory=True)
            result = run_validator(linked / "resume.md")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("symlink", result.stdout.lower())


if __name__ == "__main__":
    unittest.main()
