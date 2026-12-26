#!/usr/bin/env python3
"""Auto-discovering CI verification for omp-skills (stdlib-only)."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys


REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_REL = Path("skills/skill-creator/scripts/quick_validate.py")

# Split literal fragments so this script passes its own privacy gate.
PRIVACY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "home_path",
        re.compile(
            r"(?:/ho" + r"me/|/Us" + r"ers/)[A-Za-z0-9_.-]+|C:\\Us" + r"ers\\",
            re.IGNORECASE,
        ),
    ),
    (
        "private_ip",
        re.compile(r"192\.168\.[0-9]+\.[0-9]+|10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}"),
    ),
    (
        "internal_uri",
        re.compile(
            r"(?:ag" + r"ent|hist" + r"ory|arti" + r"fact|mem" + r"ory|lo" + r"cal)://",
            re.IGNORECASE,
        ),
    ),
    (
        "secret_literal",
        re.compile(
            r"(?:api[_-]?key|sec" + r"ret|pass" + r"word|пароль)\s*[:=]\s*['\"]?[A-Za-z0-9_./+=-]{8,}"
            r"|gh" + r"p_[A-Za-z0-9]{20,}"
            r"|s" + r"k-[A-Za-z0-9]{20,}"
            r"|AI" + r"za[0-9A-Za-z_-]{30,}"
            r"|xo" + r"x[baprs]-[A-Za-z0-9-]{10,}"
            r"|BEGIN [A-Z ]*PRI" + r"VATE KEY",
            re.IGNORECASE,
        ),
    ),
]


def _check_hygiene(repo_root: Path) -> dict[str, object]:
    issues: list[dict[str, str]] = []
    for root, dirs, filenames in os.walk(repo_root, followlinks=False):
        root_path = Path(root)
        if ".git" in dirs:
            dirs.remove(".git")
        for dirname in list(dirs):
            full = root_path / dirname
            rel = full.relative_to(repo_root).as_posix()
            if full.is_symlink():
                issues.append({"path": rel, "reason": "symlink"})
                dirs.remove(dirname)
            elif dirname == "__pycache__":
                issues.append({"path": rel, "reason": "pycache"})
                dirs.remove(dirname)
        for filename in filenames:
            full = root_path / filename
            rel = full.relative_to(repo_root).as_posix()
            if full.is_symlink():
                issues.append({"path": rel, "reason": "symlink"})
            elif filename.endswith((".pyc", ".pyo")):
                issues.append({"path": rel, "reason": "bytecode"})
            elif filename == ".env" or filename.startswith(".env."):
                issues.append({"path": rel, "reason": "env_file"})
    return {"ok": not issues, "issues": sorted(issues, key=lambda x: x["path"])}


def _check_privacy(repo_root: Path, extra_markers: str) -> dict[str, object]:
    patterns = list(PRIVACY_PATTERNS)
    if extra_markers.strip():
        patterns.append(("personal_marker", re.compile(extra_markers, re.IGNORECASE)))
    hits: list[dict[str, object]] = []
    for root, dirs, filenames in os.walk(repo_root, followlinks=False):
        root_path = Path(root)
        dirs[:] = sorted(d for d in dirs if d not in {".git", "__pycache__"})
        for filename in sorted(filenames):
            full = root_path / filename
            if full.is_symlink() or filename.endswith((".pyc", ".pyo")):
                continue
            try:
                raw = full.read_bytes()
            except OSError:
                continue
            if b"\x00" in raw:
                continue
            text = raw.decode("utf-8", errors="replace")
            rel = full.relative_to(repo_root).as_posix()
            for lineno, line in enumerate(text.splitlines(), start=1):
                for label, pattern in patterns:
                    if pattern.search(line):
                        hits.append({"file": rel, "line": lineno, "class": label})
                        break
    return {"ok": not hits, "hit_count": len(hits), "hits": hits}


def _check_validate(repo_root: Path, strict_warnings: bool) -> dict[str, object]:
    skills_dir = repo_root / "skills"
    validator = repo_root / VALIDATOR_REL
    if not skills_dir.is_dir():
        return {"ok": False, "error": "skills/ directory not found", "skills": []}
    if not validator.is_file():
        return {"ok": False, "error": f"validator not found: {VALIDATOR_REL}", "skills": []}
    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not skill_dirs:
        return {"ok": False, "error": "no skill directories found under skills/", "skills": []}

    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    entries: list[dict[str, object]] = []
    all_ok = True
    for skill_dir in skill_dirs:
        proc = subprocess.run(
            [sys.executable, str(validator), "--json", str(skill_dir)],
            capture_output=True, text=True, env=env, check=False,
        )
        try:
            data = json.loads(proc.stdout)
            errors = list(data.get("errors", []))
            warnings = list(data.get("warnings", []))
            valid = bool(data.get("valid")) and proc.returncode == 0 and not errors
        except (ValueError, TypeError):
            valid, errors, warnings = False, ["validator returned invalid JSON"], []
        if strict_warnings and warnings:
            valid = False
        if not valid:
            all_ok = False
        entries.append({
            "skill": skill_dir.name,
            "ok": valid,
            "errors": errors,
            "warning_count": len(warnings),
        })
    return {"ok": all_ok, "count": len(entries), "skills": entries}


def _check_tests(repo_root: Path) -> dict[str, object]:
    skills_dir = repo_root / "skills"
    test_dirs = sorted(p for p in skills_dir.glob("*/tests") if p.is_dir()) if skills_dir.is_dir() else []
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    suites: list[dict[str, object]] = []
    total_tests = 0
    all_ok = bool(test_dirs)
    for test_dir in test_dirs:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(test_dir)],
            cwd=repo_root, capture_output=True, text=True, env=env, check=False,
        )
        match = re.search(r"Ran (\d+) test", proc.stderr)
        ran = int(match.group(1)) if match else 0
        ok = proc.returncode == 0 and ran > 0
        if not ok:
            all_ok = False
        total_tests += ran
        suites.append({
            "skill": test_dir.parent.name,
            "tests_run": ran,
            "ok": ok,
        })
    return {"ok": all_ok, "suite_count": len(suites), "total_tests": total_tests, "suites": suites}


def run_ci(repo_root: Path, strict_warnings: bool, extra_markers: str) -> dict[str, object]:
    repo_root = repo_root.resolve()
    hygiene = _check_hygiene(repo_root)
    privacy = _check_privacy(repo_root, extra_markers)
    validate = _check_validate(repo_root, strict_warnings)
    tests = _check_tests(repo_root)
    ok = bool(hygiene["ok"] and privacy["ok"] and validate["ok"] and tests["ok"])
    return {
        "ok": ok,
        "repo_root": str(repo_root),
        "hygiene": hygiene,
        "privacy": privacy,
        "validate": validate,
        "tests": tests,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--json", action="store_true", dest="json_output")
    parser.add_argument("--strict-warnings", action="store_true")
    parser.add_argument("--personal-markers", default=os.environ.get("PERSONAL_MARKERS", ""))
    args = parser.parse_args()

    report = run_ci(args.repo_root, args.strict_warnings, args.personal_markers)
    if args.json_output:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print(f"hygiene:  {'PASS' if report['hygiene']['ok'] else 'FAIL'} (issues={len(report['hygiene']['issues'])})")
        print(f"privacy:  {'PASS' if report['privacy']['ok'] else 'FAIL'} (hits={report['privacy']['hit_count']})")
        print(f"validate: {'PASS' if report['validate']['ok'] else 'FAIL'} (skills={report['validate'].get('count', 0)})")
        print(f"tests:    {'PASS' if report['tests']['ok'] else 'FAIL'} (suites={report['tests']['suite_count']}, tests={report['tests']['total_tests']})")
        if not report["ok"]:
            for item in report["hygiene"]["issues"]:
                print(f"  hygiene issue: {item['path']} ({item['reason']})", file=sys.stderr)
            for hit in report["privacy"]["hits"]:
                print(f"  privacy hit: {hit['file']}:{hit['line']} ({hit['class']})", file=sys.stderr)
            for entry in report["validate"].get("skills", []):
                if not entry["ok"]:
                    print(f"  validate fail: {entry['skill']} errors={entry['errors']}", file=sys.stderr)
            for suite in report["tests"]["suites"]:
                if not suite["ok"]:
                    print(f"  test fail: {suite['skill']} (ran={suite['tests_run']})", file=sys.stderr)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
