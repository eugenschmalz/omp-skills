#!/usr/bin/env python3
"""Read-only, JSON preflight for a skill package."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

DRIFT = {
    "legacy_path": re.compile(r"~/\.pi/"),
    "jmunch": re.compile(r"\bjMunch\b|\bjmunch_"),
    "web_read": re.compile(r"\bweb_read\b"),
    "context7": re.compile(r"\bcontext7_"),
}


def frontmatter_value(text: str, key: str) -> str | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        match = re.match(rf"^{re.escape(key)}:\s*(.*?)\s*$", line)
        if match:
            value = match.group(1)
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            return value
    return None


def run_validator(path: Path, target: Path, reasons: list[str]) -> dict[str, Any]:
    result: dict[str, Any] = {"status": "unavailable", "path": str(path), "valid": None, "errors": [], "warnings": []}
    if not path.is_file():
        reasons.append(f"Validator unavailable: {path}")
        return result
    try:
        proc = subprocess.run([sys.executable, "-B", str(path), str(target), "--json"], capture_output=True, text=True, timeout=30, check=False)
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError:
            data = None
        if isinstance(data, dict) and isinstance(data.get("errors"), list) and isinstance(data.get("warnings"), list):
            result.update(status="ok", valid=not data["errors"], errors=data["errors"], warnings=data["warnings"])
            return result
        if "No module named 'yaml'" in proc.stderr or 'No module named "yaml"' in proc.stderr:
            reasons.append("Validator unavailable: PyYAML is missing")
            return result
        if "usage" in (proc.stdout + proc.stderr).lower() or "unrecognized arguments" in proc.stderr.lower():
            reasons.append("Validator does not support JSON; using text output")
            proc = subprocess.run([sys.executable, "-B", str(path), str(target)], capture_output=True, text=True, timeout=30, check=False)
            if "No module named 'yaml'" in proc.stderr or 'No module named "yaml"' in proc.stderr:
                reasons.append("Validator unavailable: PyYAML is missing")
                return result
            errors: list[str] = []
            warnings: list[str] = []
            section: list[str] | None = None
            for line in proc.stdout.splitlines():
                if line == "Errors:":
                    section = errors
                elif line == "Warnings:":
                    section = warnings
                elif line.startswith("- ") and section is not None:
                    section.append(line[2:])
            if proc.returncode in (0, 1) and (proc.returncode == 0 or errors):
                result.update(status="ok", valid=proc.returncode == 0, errors=errors, warnings=warnings)
                return result
        result.update(status="error", errors=[proc.stderr.strip() or proc.stdout.strip() or "Validator returned invalid output"])
    except (OSError, subprocess.TimeoutExpired) as exc:
        result.update(status="error", errors=[str(exc)])
    return result


def run_governor(root: Path, names: set[str], source: str | None, disabled: bool, reasons: list[str]) -> dict[str, Any]:
    result: dict[str, Any] = {"status": "skipped" if disabled else "unavailable", "errors": [], "warnings": [], "skills_checked": None}
    if disabled:
        return result
    env = os.environ.copy()
    if source:
        env["PYTHONPATH"] = source + os.pathsep + env.get("PYTHONPATH", "")
    try:
        proc = subprocess.run([sys.executable, "-B", "-m", "omp_skill_governor", "health", "--skills-dir", str(root), "--json"], capture_output=True, text=True, timeout=30, env=env, check=False)
        if "No module named omp_skill_governor" in proc.stderr:
            reasons.append("Governor unavailable: module not found")
            return result
        data = json.loads(proc.stdout)
        if proc.returncode != 0 or not isinstance(data, dict):
            raise ValueError(proc.stderr.strip() or "Governor returned invalid output")
        def matches(issue: dict[str, Any]) -> bool:
            target = str(issue.get("target", ""))
            return target in names or Path(target).name in names or any(part.strip() in names for part in target.split(" <-> "))
        result.update(status="ok", errors=[i for i in data["errors"] if matches(i)], warnings=[i for i in data["warnings"] if matches(i)], skills_checked=data["skills_checked"])
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as exc:
        result.update(status="error", errors=[{"message": str(exc)}])
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_dir")
    parser.add_argument("--skills-dir")
    parser.add_argument("--validator")
    parser.add_argument("--governor-src")
    parser.add_argument("--no-governor", action="store_true")
    args = parser.parse_args()
    target = Path(args.skill_dir).expanduser()
    realpath = target.resolve()
    reasons: list[str] = []
    counts = {name: 0 for name in DRIFT}
    metrics: dict[str, Any] = {"skill_md_lines": None, "description_chars": None, "bundled_files": []}
    name = None
    failure = not target.is_dir() or not (target / "SKILL.md").is_file()
    if not failure:
        try:
            text = (target / "SKILL.md").read_text(encoding="utf-8")
            metrics["skill_md_lines"] = len(text.splitlines())
            description = frontmatter_value(text, "description")
            metrics["description_chars"] = len(description) if description is not None else None
            name = frontmatter_value(text, "name")
            metrics["bundled_files"] = sorted(str(p.relative_to(target)) for p in target.rglob("*") if p.is_file() and p.relative_to(target).as_posix() != "SKILL.md" and "__pycache__" not in p.parts)
            counts = {key: len(pattern.findall(text)) for key, pattern in DRIFT.items()}
        except (OSError, UnicodeError) as exc:
            failure = True
            reasons.append(f"Cannot read skill: {exc}")
    validator_path = Path(args.validator).expanduser() if args.validator else Path(__file__).resolve().parents[2] / "skill-creator/scripts/quick_validate.py"
    validator = run_validator(validator_path, target, reasons)
    governor = run_governor(Path(args.skills_dir).expanduser() if args.skills_dir else realpath.parent, {target.name, realpath.name, name or target.name}, args.governor_src or os.environ.get("OMP_SKILL_GOVERNOR_SRC"), args.no_governor, reasons)
    failure = failure or validator["status"] == "error" or validator["valid"] is False or governor["status"] == "error" or bool(governor["errors"])
    warnings = bool(sum(counts.values()) or validator["warnings"] or governor["warnings"] or reasons)
    result = {"target": str(target), "realpath": str(realpath), "is_symlink": target.is_symlink(), "exists": target.exists(), "metrics": metrics, "drift": {"counts": counts, "total": sum(counts.values())}, "validator": validator, "governor": governor, "degraded_reasons": reasons, "verdict": "fail" if failure else "warnings" if warnings else "clean"}
    print(json.dumps(result, ensure_ascii=False))
    return 1 if failure else 0


if __name__ == "__main__":
    sys.exit(main())
