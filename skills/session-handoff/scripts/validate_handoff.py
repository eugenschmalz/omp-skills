#!/usr/bin/env python3
"""Validate one standalone session-handoff Markdown prompt."""

import argparse
import re
import stat
from pathlib import Path

MAX_BYTES = 512 * 1024
REQUIRED_MARKERS = (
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
MARKER_RE = re.compile(r"<!--\s*handoff:([a-z0-9-]+)\s*-->")
PLACEHOLDER_PATTERNS = (
    (re.compile(r"\{\{[^{}]+\}\}"), "double-brace placeholder"),
    (re.compile(r"\[TODO(?::|\])|\bTODO:\s*", re.IGNORECASE), "TODO placeholder"),
    (re.compile(r"\bTBD\b", re.IGNORECASE), "TBD placeholder"),
)


def _frontmatter_description(content: str) -> str | None:
    if not content.startswith("---\n"):
        return None
    end = content.find("\n---\n", 4)
    if end < 0:
        return None
    description: str | None = None
    seen_keys: set[str] = set()
    for line in content[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        if key in seen_keys:
            return None
        seen_keys.add(key)
        if key == "description":
            description = value.strip().strip("\"'")
    return description or None


def validate_handoff(path: str | Path) -> list[str]:
    """Return bounded validation issues; an empty list means valid."""
    target = Path(path).expanduser().absolute()
    components = (target, *target.parents)
    if any(component.exists() and component.is_symlink() for component in components):
        return ["Symlink handoff targets or parent path components are not allowed"]
    try:
        mode = target.stat().st_mode
    except OSError as error:
        return [f"Cannot stat handoff target: {error}"]
    if not stat.S_ISREG(mode):
        return ["Handoff target must be one regular Markdown file"]
    if target.suffix.lower() != ".md":
        return ["Handoff target must use the .md extension"]
    if target.stat().st_size > MAX_BYTES:
        return [f"Handoff exceeds the {MAX_BYTES}-byte validation limit"]

    try:
        content = target.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        return [f"Cannot read handoff as UTF-8: {error}"]

    issues: list[str] = []
    if _frontmatter_description(content) is None:
        issues.append("Prompt frontmatter requires one non-empty description")

    found = MARKER_RE.findall(content)
    unknown = sorted(set(found) - set(REQUIRED_MARKERS))
    if unknown:
        issues.append(f"Unknown handoff marker(s): {', '.join(unknown)}")

    positions: list[int] = []
    for marker in REQUIRED_MARKERS:
        token = f"<!-- handoff:{marker} -->"
        count = content.count(token)
        if count == 0:
            issues.append(f"Missing marker: {marker}")
        elif count > 1:
            issues.append(f"Duplicate marker: {marker}")
        else:
            positions.append(content.index(token))
    if len(positions) == len(REQUIRED_MARKERS) and positions != sorted(positions):
        issues.append("Required handoff markers are out of order")

    for pattern, label in PLACEHOLDER_PATTERNS:
        if pattern.search(content):
            issues.append(f"Unresolved placeholder: {label}")

    return issues


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Explicit Markdown handoff prompt to validate")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    issues = validate_handoff(args.path)
    if issues:
        print("Handoff validation failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1
    print(f"Handoff is valid: {len(REQUIRED_MARKERS)} ordered quality markers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
