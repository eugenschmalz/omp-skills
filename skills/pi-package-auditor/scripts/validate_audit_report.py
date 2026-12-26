#!/usr/bin/env python3
"""Validate the deterministic structure of one Pi package audit report."""

from __future__ import annotations

import argparse
import os
import re
import stat
import sys
from pathlib import Path

MAX_REPORT_BYTES = 2 * 1024 * 1024
VERDICTS = {"safe-to-install", "install-with-filters", "needs-review", "reject"}
COMPACT_LABELS = (
    "Package:", "Source:", "Goal:", "Review:", "Scope:", "Evidence:",
    "Verdict:", "Recommended next step:",
)
HEADINGS = (
    "Resources:",
    "Evidence:",
    "Findings:",
    "Risks:",
    "Runtime/Overhead:",
    "Component dispositions:",
    "Conflicts/Overlap:",
)
SCALAR_LABELS = ("Package:", "Source:", "Goal:", "Verdict:", "Recommended next step:")
RESOURCE_LABELS = (
    "- Loaded Pi extensions:",
    "- Loaded Pi skills:",
    "- Loaded Pi prompts:",
    "- Loaded Pi themes:",
    "- Bundled inactive artifacts:",
    "- Package executables/bin:",
    "- Install/dependency lifecycle:",
)
EVIDENCE_LABELS = (
    "- Identity:",
    "- Transport integrity:",
    "- Publisher/authenticity:",
    "- Git object authenticity:",
    "- Artifact/source correspondence:",
    "- Audit toolchain:",
    "- Maintenance:",
    "- Inspected scope:",
    "- Verification:",
)
RUNTIME_LABELS = (
    "- Startup:",
    "- Idle:",
    "- Per-turn/tool-call:",
    "- Prompt/token impact:",
    "- Persistence/disk growth:",
)
SCOPE_LABEL = "- Scope recommendation:"
SCOPE_VALUES = {"inspect-only", "sandbox", "temporary", "project-local", "global", "fork-or-vendor"}
PROVENANCE_STATES = {
    "- Transport integrity:": {"verified", "partial", "unverified", "unavailable"},
    "- Publisher/authenticity:": {"verified", "advertised-only", "unverified", "unavailable"},
    "- Git object authenticity:": {"signed-verified", "unsigned", "unverified", "unavailable"},
    "- Artifact/source correspondence:": {"verified", "partial", "unverified", "unavailable"},
}
RUNTIME_MODES = {"measured", "estimated", "unknown"}
DISPOSITIONS = {
    "use",
    "exclude-with-pi-filter",
    "leave-disabled",
    "do-not-invoke",
    "fork-or-vendor",
    "not-applicable",
}
FINDING_RE = re.compile(
    r"^- \[P[0-3]\]\[(?:Confirmed|Probable)\]"
    r"\[confidence: (?:high|medium|low)\] .+"
)
RISK_RE = re.compile(r"^- \[Verification gap\]\[confidence: (?:high|medium|low)\] .+")
DISPOSITION_RE = re.compile(
    r"^- .+?: (" + "|".join(sorted(DISPOSITIONS)) + r")\s+-\s+.+$"
)


class ReportRefusal(Exception):
    """Unsafe or unreadable input refusal."""


def read_report(path: Path) -> str:
    try:
        info = path.lstat()
    except OSError as error:
        raise ReportRefusal(f"report is not readable: {error}") from error
    if not stat.S_ISREG(info.st_mode):
        raise ReportRefusal(f"report must be a regular non-symlink file: {path}")
    if info.st_size > MAX_REPORT_BYTES:
        raise ReportRefusal(f"report exceeds {MAX_REPORT_BYTES} bytes: {info.st_size}")
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise ReportRefusal(f"report is not valid readable UTF-8: {error}") from error


def matches_for_prefix(lines: list[str], prefix: str) -> list[int]:
    return [index for index, line in enumerate(lines) if line.startswith(prefix)]


def require_one(lines: list[str], prefix: str, issues: list[str]) -> int | None:
    matches = matches_for_prefix(lines, prefix)
    if len(matches) != 1:
        issues.append(f"expected exactly one {prefix!r} line, found {len(matches)}")
        return None
    value = lines[matches[0]][len(prefix) :].strip()
    if not value:
        issues.append(f"{prefix!r} must have a non-empty value")
    return matches[0]


def section_bullets(lines: list[str], start: int, end: int) -> list[str]:
    return [line for line in lines[start + 1 : end] if line.startswith("- ")]


def first_word_after(line: str, prefix: str) -> str:
    value = line[len(prefix) :].strip()
    return value.split(maxsplit=1)[0] if value else ""


def validate_compact(text: str) -> list[str]:
    lines = [line.strip() for line in text.splitlines()]
    issues: list[str] = []
    positions: dict[str, int] = {}
    for label in COMPACT_LABELS:
        position = require_one(lines, label, issues)
        if position is not None:
            positions[label] = position
    for heading in ("Findings:", "Limitations:"):
        matches = [index for index, line in enumerate(lines) if line == heading]
        if len(matches) != 1:
            issues.append(f"expected exactly one {heading!r} heading, found {len(matches)}")
        else:
            positions[heading] = matches[0]
    if issues:
        return issues

    order = (*COMPACT_LABELS[:-2], "Findings:", "Limitations:", *COMPACT_LABELS[-2:])
    indexes = [positions[label] for label in order]
    if indexes != sorted(indexes):
        issues.append("required report fields/headings are out of order")
    review = lines[positions["Review:"]][len("Review:") :].strip()
    verdict = lines[positions["Verdict:"]][len("Verdict:") :].strip()
    if review not in {"triage", "standard", "deep"}:
        issues.append(f"invalid Review value: {review!r}")
    if review == "triage":
        if verdict != "not-assessed":
            issues.append("triage requires Verdict: not-assessed")
    elif verdict not in VERDICTS:
        issues.append(f"invalid Verdict value: {verdict!r}")

    findings = section_bullets(lines, positions["Findings:"], positions["Limitations:"])
    if not findings:
        issues.append("Findings section must contain a bullet")
    if "- None confirmed." in findings and len(findings) > 1:
        issues.append("Findings cannot combine 'None confirmed.' with classified findings")
    for finding in findings:
        if finding != "- None confirmed." and not FINDING_RE.fullmatch(finding):
            issues.append(f"invalid finding classification: {finding!r}")

    limitations = section_bullets(lines, positions["Limitations:"], positions["Verdict:"])
    if not limitations:
        issues.append("Limitations section must contain a bullet")
    if "- None identified." in limitations and len(limitations) > 1:
        issues.append("Limitations cannot combine 'None identified.' with limitations")
    for limitation in limitations:
        if limitation != "- None identified." and not re.fullmatch(
            r"- (?:Blocking|Non-blocking):\s+\S.*", limitation
        ):
            issues.append(f"invalid limitation classification: {limitation!r}")
    if verdict in {"safe-to-install", "install-with-filters"} and any(
        line.startswith("- Blocking:") for line in limitations
    ):
        issues.append("Blocking limitation is incompatible with a positive audit verdict")
    return issues


def validate(text: str, profile: str = "detailed") -> list[str]:
    if profile == "compact":
        return validate_compact(text)
    if profile != "detailed":
        return [f"invalid report profile: {profile!r}"]
    lines = [line.strip() for line in text.splitlines()]
    issues: list[str] = []
    positions: dict[str, int] = {}

    for label in SCALAR_LABELS + RESOURCE_LABELS + EVIDENCE_LABELS + RUNTIME_LABELS + (SCOPE_LABEL,):
        position = require_one(lines, label, issues)
        if position is not None:
            positions[label] = position

    for heading in HEADINGS:
        matches = [index for index, line in enumerate(lines) if line == heading]
        if len(matches) != 1:
            issues.append(f"expected exactly one {heading!r} heading, found {len(matches)}")
        else:
            positions[heading] = matches[0]

    verdict_lines = matches_for_prefix(lines, "Verdict:")
    if len(verdict_lines) == 1:
        verdict = lines[verdict_lines[0]][len("Verdict:") :].strip()
        if verdict not in VERDICTS:
            issues.append(f"invalid Verdict value: {verdict!r}")

    for prefix, allowed in PROVENANCE_STATES.items():
        matches = matches_for_prefix(lines, prefix)
        if len(matches) == 1:
            state = first_word_after(lines[matches[0]], prefix)
            if state not in allowed:
                issues.append(f"invalid state for {prefix!r}: {state!r}")

    for prefix in RUNTIME_LABELS:
        matches = matches_for_prefix(lines, prefix)
        if len(matches) == 1:
            mode = first_word_after(lines[matches[0]], prefix)
            if mode not in RUNTIME_MODES:
                issues.append(f"invalid evidence mode for {prefix!r}: {mode!r}")

    scope_matches = matches_for_prefix(lines, SCOPE_LABEL)
    if len(scope_matches) == 1:
        scope = first_word_after(lines[scope_matches[0]], SCOPE_LABEL)
        if scope not in SCOPE_VALUES:
            issues.append(f"invalid scope recommendation: {scope!r}")
        if "Runtime/Overhead:" in positions and "Component dispositions:" in positions:
            if not positions["Runtime/Overhead:"] < scope_matches[0] < positions["Component dispositions:"]:
                issues.append("scope recommendation must be inside Runtime/Overhead")

    required_order = (
        "Package:",
        "Source:",
        "Goal:",
        *HEADINGS,
        "Verdict:",
        "Recommended next step:",
    )
    if all(label in positions for label in required_order):
        indexes = [positions[label] for label in required_order]
        if indexes != sorted(indexes):
            issues.append("required report fields/headings are out of order")

    if "Findings:" in positions and "Risks:" in positions:
        findings = section_bullets(lines, positions["Findings:"], positions["Risks:"])
        if not findings:
            issues.append("Findings section must contain a bullet")
        if "- None confirmed." in findings and len(findings) > 1:
            issues.append("Findings cannot combine 'None confirmed.' with classified findings")
        for finding in findings:
            if finding != "- None confirmed." and not FINDING_RE.fullmatch(finding):
                issues.append(f"invalid finding classification: {finding!r}")

    if "Risks:" in positions and "Runtime/Overhead:" in positions:
        risks = section_bullets(lines, positions["Risks:"], positions["Runtime/Overhead:"])
        if not risks:
            issues.append("Risks section must contain a bullet")
        if "- None identified." in risks and len(risks) > 1:
            issues.append("Risks cannot combine 'None identified.' with verification gaps")
        for risk in risks:
            if risk != "- None identified." and not RISK_RE.fullmatch(risk):
                issues.append(f"invalid residual-risk classification: {risk!r}")

    if "Component dispositions:" in positions and "Conflicts/Overlap:" in positions:
        dispositions = section_bullets(
            lines,
            positions["Component dispositions:"],
            positions["Conflicts/Overlap:"],
        )
        if not dispositions:
            issues.append("Component dispositions section must contain a bullet")
        for disposition in dispositions:
            if not DISPOSITION_RE.fullmatch(disposition):
                issues.append(f"invalid component disposition: {disposition!r}")

    return issues


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="one explicit Markdown audit report")
    parser.add_argument(
        "--profile", choices=("compact", "detailed"), default="detailed",
        help="report shape; default preserves existing detailed-report callers",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    path = args.report.expanduser()
    try:
        text = read_report(path)
    except ReportRefusal as error:
        print(f"[REFUSED] {error}", file=sys.stderr)
        return 2

    issues = validate(text, args.profile)
    if issues:
        for issue in issues:
            print(f"[INVALID] {issue}", file=sys.stderr)
        return 1

    print(f"[PASS] audit report structure is valid: {os.fspath(path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
