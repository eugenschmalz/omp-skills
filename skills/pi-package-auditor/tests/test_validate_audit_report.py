#!/usr/bin/env python3
"""Regression tests for validate_audit_report.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_audit_report.py"

VALID_REPORT = """\
Package: demo@1.0.0
Source: npm
Goal: inspect before installation

Resources:
- Loaded Pi extensions: extension.ts
- Loaded Pi skills: none
- Loaded Pi prompts: none
- Loaded Pi themes: none
- Bundled inactive artifacts: docs/example.md
- Package executables/bin: demo
- Install/dependency lifecycle: no lifecycle scripts found

Evidence:
- Identity: exact npm name and version
- Transport integrity: verified - sha512 SRI matched
- Publisher/authenticity: advertised-only - registry attestation fetched, not verified
- Git object authenticity: unsigned - exact tag inspected
- Artifact/source correspondence: partial - source files matched, build not reproduced
- Audit toolchain: Python 3; npm wrapper parity unknown
- Maintenance: recent publish only; broader state unknown
- Inspected scope: manifest, entrypoint, reachable local imports
- Verification: static checks only; package code not executed

Findings:
- [P2][Confirmed][confidence: high] extension - unbounded log growth; trigger/impact and mitigation recorded in ledger

Risks:
- [Verification gap][confidence: medium] runtime startup behavior was not executed

Runtime/Overhead:
- Startup: estimated - low from static inspection
- Idle: unknown - runtime was not executed
- Per-turn/tool-call: estimated - medium on the registered hook path
- Prompt/token impact: estimated - bounded count with unbounded field length
- Persistence/disk growth: estimated - log path has no retention control
- Scope recommendation: sandbox - runtime evidence is still required

Component dispositions:
- extension: leave-disabled - requires bounded prompt fields
- CLI: use - static evidence acceptable for the stated goal
- dispatcher: do-not-invoke - conflicts with host orchestration

Conflicts/Overlap:
- Dispatcher overlaps the host worker manager.

Verdict: needs-review
Recommended next step: perform an approved isolated runtime pilot
"""


class AuditReportValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_validator(self, content: str, *, path: Path | None = None) -> subprocess.CompletedProcess[str]:
        report = path or self.root / "report.md"
        if path is None:
            report.write_text(content, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(report)],
            text=True,
            capture_output=True,
            timeout=10,
            check=False,
        )

    def test_valid_report_passes(self) -> None:
        result = self.run_validator(VALID_REPORT)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("[PASS]", result.stdout)

    def test_report_with_no_findings_or_gaps_passes(self) -> None:
        content = VALID_REPORT.replace(
            "- [P2][Confirmed][confidence: high] extension - unbounded log growth; trigger/impact and mitigation recorded in ledger",
            "- None confirmed.",
        ).replace(
            "- [Verification gap][confidence: medium] runtime startup behavior was not executed",
            "- None identified.",
        )

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_dual_verdict_is_rejected(self) -> None:
        content = VALID_REPORT.replace(
            "Verdict: needs-review",
            "Verdict: reject | needs-review",
        )

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid Verdict value", result.stderr)

    def test_duplicate_verdict_is_rejected(self) -> None:
        content = VALID_REPORT.replace(
            "Recommended next step:",
            "Verdict: reject\nRecommended next step:",
        )

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 1)
        self.assertIn("expected exactly one 'Verdict:' line, found 2", result.stderr)

    def test_missing_required_heading_is_rejected(self) -> None:
        content = VALID_REPORT.replace("Conflicts/Overlap:\n", "")

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 1)
        self.assertIn("'Conflicts/Overlap:' heading, found 0", result.stderr)

    def test_advertised_only_publisher_state_is_accepted(self) -> None:
        result = self.run_validator(VALID_REPORT)

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_publisher_state_is_rejected(self) -> None:
        content = VALID_REPORT.replace(
            "Publisher/authenticity: advertised-only",
            "Publisher/authenticity: probably-verified",
        )

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid state for '- Publisher/authenticity:'", result.stderr)

    def test_unlabelled_runtime_estimate_is_rejected(self) -> None:
        content = VALID_REPORT.replace(
            "- Startup: estimated - low from static inspection",
            "- Startup: low from static inspection",
        )

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid evidence mode for '- Startup:'", result.stderr)

    def test_ambiguous_filter_only_scope_is_rejected(self) -> None:
        content = VALID_REPORT.replace(
            "- Scope recommendation: sandbox",
            "- Scope recommendation: filter-only",
        )

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid scope recommendation", result.stderr)

    def test_unclassified_finding_is_rejected(self) -> None:
        content = VALID_REPORT.replace(
            "- [P2][Confirmed][confidence: high] extension - unbounded log growth; trigger/impact and mitigation recorded in ledger",
            "- High risk: unbounded log growth",
        )

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid finding classification", result.stderr)

    def test_none_confirmed_cannot_coexist_with_a_finding(self) -> None:
        content = VALID_REPORT.replace(
            "Risks:\n",
            "- None confirmed.\n\nRisks:\n",
        )

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot combine 'None confirmed.'", result.stderr)

    def test_none_identified_cannot_coexist_with_a_gap(self) -> None:
        content = VALID_REPORT.replace(
            "Runtime/Overhead:\n",
            "- None identified.\n\nRuntime/Overhead:\n",
        )

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot combine 'None identified.'", result.stderr)

    def test_component_cannot_use_a_package_verdict(self) -> None:
        content = VALID_REPORT.replace(
            "- dispatcher: do-not-invoke - conflicts with host orchestration",
            "- dispatcher: reject - conflicts with host orchestration",
        )

        result = self.run_validator(content)

        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid component disposition", result.stderr)

    def test_symlink_report_is_refused(self) -> None:
        target = self.root / "target.md"
        target.write_text(VALID_REPORT, encoding="utf-8")
        link = self.root / "link.md"
        link.symlink_to(target)

        result = self.run_validator("", path=link)

        self.assertEqual(result.returncode, 2)
        self.assertIn("regular non-symlink file", result.stderr)


if __name__ == "__main__":
    unittest.main()
