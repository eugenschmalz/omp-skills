#!/usr/bin/env python3
"""Collect bounded, read-only architecture evidence for a repository."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit


ADR = re.compile(r"^(?:ADR-)?(\d{4})(?:-|(?=\.md))[^/]*\.md$", re.IGNORECASE)
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")


def git_output(root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True,
        check=False, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    )


def inventory(root: Path, warnings: list[str]) -> list[Path]:
    files: list[Path] = []
    truncated = False
    for name in ("architecture", "decisions", "docs/architecture"):
        base = root / name
        if not base.exists():
            continue
        if not base.is_dir() or base.is_symlink():
            warnings.append(f"Architecture path is not a directory: {name}")
            continue
        for current, dirs, names in os.walk(base, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not (Path(current) / d).is_symlink())
            if len(Path(current).relative_to(base).parts) >= 1:
                dirs.clear()
            for filename in sorted(names):
                path = Path(current) / filename
                if path.is_symlink() or not path.is_file():
                    continue
                if len(files) == 80:
                    truncated = True
                    break
                files.append(path)
            if truncated:
                break
        if truncated:
            break
    for name in ("package.json", "pyproject.toml", "Cargo.toml", "go.mod", "Makefile"):
        path = root / name
        if path.is_file() and not path.is_symlink():
            if len(files) == 80:
                truncated = True
                break
            files.append(path)
    if truncated:
        warnings.append("Evidence inventory truncated at 80 files")
    return files


def check_markdown(root: Path, files: list[Path], warnings: list[str]) -> list[dict[str, object]]:
    markdown = [path for path in files if path.suffix.lower() == ".md"]
    if len(markdown) > 50:
        warnings.append("Markdown checks truncated at 50 files")
    results: list[dict[str, object]] = []
    for path in markdown[:50]:
        relative = str(path.relative_to(root))
        broken: list[str] = []
        fence: tuple[str, int] | None = None
        mermaid_blocks = 0
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            warnings.append(f"Cannot read {relative}: {exc}")
            continue
        for line in lines:
            match = FENCE.match(line)
            if match:
                marker, info = match.groups()
                if fence is None:
                    fence = (marker[0], len(marker))
                    if info.strip().split(maxsplit=1)[:1] == ["mermaid"]:
                        mermaid_blocks += 1
                elif marker[0] == fence[0] and len(marker) >= fence[1] and not info.strip():
                    fence = None
                continue
            if fence is not None:
                continue
            for link in LINK.findall(line):
                target = link.strip("<>")
                parsed = urlsplit(target)
                if parsed.scheme or parsed.netloc or not parsed.path or parsed.path.startswith("/"):
                    continue
                if not (path.parent / unquote(parsed.path)).exists():
                    broken.append(target)
        if broken:
            warnings.append(f"Broken Markdown links in {relative}: {', '.join(broken)}")
        if fence:
            warnings.append(f"Unbalanced code fence in {relative}")
        results.append({"path": relative, "broken_links": broken,
                        "unbalanced_fence": fence is not None, "mermaid_blocks": mermaid_blocks})
    return results


def collisions(root: Path, name: str, warnings: list[str]) -> list[str]:
    skills = root / ".pi" / "skills"
    matches: list[str] = []
    if not skills.is_dir() or skills.is_symlink():
        return matches
    for path in sorted(skills.glob("*/SKILL.md")):
        if path.is_symlink() or path.parent.is_symlink():
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            warnings.append(f"Cannot read {path.relative_to(root)}: {exc}")
            continue
        if not lines or lines[0].strip() != "---":
            continue
        for line in lines[1:]:
            if line.strip() == "---":
                break
            match = re.fullmatch(r"name:\s*(.*?)\s*", line)
            if match and match.group(1).strip("\"'") == name:
                matches.append(str(path.relative_to(root)))
                break
    if len(matches) > 1:
        warnings.append(f"Duplicate skill name {name}: {', '.join(matches)}")
    return matches


def scout(root: Path, targets: list[str], skill_name: str | None) -> dict[str, object]:
    errors: list[str] = []
    warnings: list[str] = []
    result: dict[str, object] = {
        "repo_root": str(root), "exists": root.exists(),
        "git": {"history_available": False, "history": [], "status": []},
        "evidence": [], "adrs": {"files": [], "duplicate_prefixes": {}, "gaps": []},
        "markdown_checks": [], "skill_name_collisions": [],
        "errors": errors, "warnings": warnings, "verdict": "clean",
    }
    if not root.is_dir():
        errors.append("Repository root is missing or is not a directory")
    else:
        try:
            history = git_output(root, ["log", "--oneline", "-5"])
            status = git_output(root, ["status", "--short", "--", *targets] if targets else ["status", "--short"])
            status_lines = status.stdout.splitlines()
            if len(status_lines) > 50:
                warnings.append("Git status truncated at 50 lines")
            if status.returncode and history.returncode == 0:
                warnings.append(f"Git status unavailable: {status.stderr.strip()}")
            result["git"] = {"history_available": history.returncode == 0 and bool(history.stdout.strip()),
                             "history": history.stdout.splitlines()[:5], "status": status_lines[:50]}
        except OSError as exc:
            warnings.append(f"Git unavailable: {exc}")
        files = inventory(root, warnings)
        result["evidence"] = [str(path.relative_to(root)) for path in files]
        numbers: dict[int, list[str]] = {}
        for path in files:
            match = ADR.fullmatch(path.name)
            if match:
                numbers.setdefault(int(match.group(1)), []).append(str(path.relative_to(root)))
        duplicates = {f"{n:04d}": paths for n, paths in numbers.items() if len(paths) > 1}
        ordered = sorted(numbers)
        gaps = [n for a, b in zip(ordered, ordered[1:]) for n in range(a + 1, b)]
        if duplicates:
            warnings.append("Duplicate ADR numeric prefixes: " + ", ".join(duplicates))
        if gaps:
            warnings.append("Gaps in discovered ADR numeric prefixes: " + ", ".join(f"{n:04d}" for n in gaps))
        result["adrs"] = {"files": [p for n in ordered for p in numbers[n]],
                          "duplicate_prefixes": duplicates, "gaps": gaps}
        result["markdown_checks"] = check_markdown(root, files, warnings)
        if skill_name is not None:
            result["skill_name_collisions"] = collisions(root, skill_name, warnings)
    result["verdict"] = "fail" if errors else "warnings" if warnings else "clean"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_root")
    parser.add_argument("--target", action="append", default=[])
    parser.add_argument("--check-skill-name")
    args = parser.parse_args()
    result = scout(Path(args.repo_root).resolve(), args.target, args.check_skill_name)
    print(json.dumps(result, indent=2))
    return 1 if result["verdict"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
