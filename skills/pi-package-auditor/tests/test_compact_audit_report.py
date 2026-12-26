#!/usr/bin/env python3
"""Compact reports: small output without confusing triage, blockers, or approval."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_audit_report.py"
COMPACT_REPORT = """\
Package: synthetic-theme@1.0.0
Source: local
Goal: inspect before a user installation decision
Review: standard
Scope: exact local artifact, manifest and theme JSON; no executable paths; not run
Evidence: synthetic fixture digest and static format checks; publisher not authenticated
Findings:
- None confirmed.
Limitations:
- Non-blocking: runtime not measured; this inspected theme has no executable paths.
Verdict: safe-to-install
Recommended next step: ask for installation approval; do not install automatically
"""


class CompactReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_report(self, text: str, *, path: Path | None = None) -> subprocess.CompletedProcess[str]:
        report = path or self.root / "report.md"
        if path is None:
            report.write_text(text, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(report), "--profile", "compact"],
            text=True, capture_output=True, timeout=10, check=False,
        )

    def test_compact_standard_report_passes_without_detailed_matrices(self) -> None:
        result = self.run_report(COMPACT_REPORT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("[PASS]", result.stdout)

    def test_deep_review_can_use_compact_output(self) -> None:
        result = self.run_report(COMPACT_REPORT.replace("Review: standard", "Review: deep"))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_triage_has_no_security_verdict(self) -> None:
        text = COMPACT_REPORT.replace("Review: standard", "Review: triage").replace(
            "Verdict: safe-to-install", "Verdict: not-assessed"
        )
        result = self.run_report(text)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_triage_cannot_claim_an_audit_verdict(self) -> None:
        for verdict in ("safe-to-install", "install-with-filters", "needs-review", "reject"):
            with self.subTest(verdict=verdict):
                text = COMPACT_REPORT.replace("Review: standard", "Review: triage").replace(
                    "Verdict: safe-to-install", f"Verdict: {verdict}"
                )
                result = self.run_report(text)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("triage requires Verdict: not-assessed", result.stderr)

    def test_audit_requires_an_audit_verdict(self) -> None:
        result = self.run_report(COMPACT_REPORT.replace("Verdict: safe-to-install", "Verdict: not-assessed"))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("invalid Verdict", result.stderr)

    def test_unknown_review_depth_is_rejected(self) -> None:
        result = self.run_report(COMPACT_REPORT.replace("Review: standard", "Review: instant-safe"))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("invalid Review", result.stderr)

    def test_required_evidence_and_decision_fields_cannot_be_dropped(self) -> None:
        for label in ("Package:", "Source:", "Goal:", "Review:", "Scope:", "Evidence:", "Verdict:", "Recommended next step:"):
            with self.subTest(label=label):
                text = "\n".join(line for line in COMPACT_REPORT.splitlines() if not line.startswith(label))
                result = self.run_report(text)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(f"expected exactly one {label!r}", result.stderr)

    def test_empty_evidence_is_rejected(self) -> None:
        text = "\n".join("Evidence:" if line.startswith("Evidence:") else line for line in COMPACT_REPORT.splitlines())
        result = self.run_report(text)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("non-empty value", result.stderr)

    def test_duplicate_and_combined_verdicts_are_rejected(self) -> None:
        for replacement in ("Verdict: safe-to-install\nVerdict: reject", "Verdict: safe-to-install | reject"):
            with self.subTest(replacement=replacement):
                result = self.run_report(COMPACT_REPORT.replace("Verdict: safe-to-install", replacement))
                self.assertEqual(result.returncode, 1, result.stderr)

    def test_headings_and_field_order_are_checked(self) -> None:
        variants = (
            COMPACT_REPORT.replace("Findings:\n", ""),
            COMPACT_REPORT.replace("Limitations:\n", "Limitations:\nLimitations:\n"),
            COMPACT_REPORT.replace("Findings:", "Limitations:").replace("Limitations:\n- Non-blocking:", "Findings:\n- Non-blocking:"),
        )
        for text in variants:
            with self.subTest(text=text):
                result = self.run_report(text)
                self.assertEqual(result.returncode, 1, result.stderr)

    def test_classified_findings_remain_supported(self) -> None:
        text = COMPACT_REPORT.replace("- None confirmed.", "- [P2][Confirmed][confidence: high] helper - writes beyond the requested output path; no guard; source reviewed")
        text = text.replace("Verdict: safe-to-install", "Verdict: needs-review")
        result = self.run_report(text)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_unclassified_or_contradictory_findings_are_rejected(self) -> None:
        for replacement in (
            "- It could be dangerous.",
            "- None confirmed.\n- [P1][Probable][confidence: medium] helper - reachable unsafe write",
        ):
            with self.subTest(replacement=replacement):
                result = self.run_report(COMPACT_REPORT.replace("- None confirmed.", replacement))
                self.assertEqual(result.returncode, 1, result.stderr)

    def test_blocking_gap_prevents_positive_verdict(self) -> None:
        for verdict in ("safe-to-install", "install-with-filters"):
            with self.subTest(verdict=verdict):
                text = COMPACT_REPORT.replace("- Non-blocking:", "- Blocking:").replace(
                    "Verdict: safe-to-install", f"Verdict: {verdict}"
                )
                result = self.run_report(text)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("Blocking limitation", result.stderr)

    def test_blocking_gap_allows_needs_review(self) -> None:
        text = COMPACT_REPORT.replace("- Non-blocking:", "- Blocking:").replace(
            "Verdict: safe-to-install", "Verdict: needs-review"
        )
        result = self.run_report(text)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_limitations_need_explicit_materiality_and_nonempty_text(self) -> None:
        original = "- Non-blocking: runtime not measured; this inspected theme has no executable paths."
        for replacement in ("- Unknown.", "- Blocking:", "- Non-blocking:", "- None identified.\n" + original):
            with self.subTest(replacement=replacement):
                result = self.run_report(COMPACT_REPORT.replace(original, replacement))
                self.assertEqual(result.returncode, 1, result.stderr)

    def test_no_limitations_is_allowed(self) -> None:
        text = COMPACT_REPORT.replace(
            "- Non-blocking: runtime not measured; this inspected theme has no executable paths.",
            "- None identified.",
        )
        result = self.run_report(text)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_symlink_input_remains_refused(self) -> None:
        target = self.root / "target.md"
        target.write_text(COMPACT_REPORT, encoding="utf-8")
        link = self.root / "link.md"
        link.symlink_to(target)
        result = self.run_report("", path=link)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("regular non-symlink", result.stderr)


if __name__ == "__main__":
    unittest.main()
