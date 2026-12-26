#!/usr/bin/env python3
"""Print a deterministic SHA-256 fingerprint for one safe skill package."""

import argparse
import hashlib
from pathlib import Path

from package_skill import collect_package_files


def compute_package_fingerprint(skill_path: str | Path) -> tuple[str, int]:
    """Hash relative paths and bytes for the packager-approved file set."""
    source = Path(skill_path).expanduser().resolve()
    if not source.is_dir() or not (source / "SKILL.md").is_file():
        raise ValueError(f"skill directory with SKILL.md not found: {source}")

    files = collect_package_files(source)
    digest = hashlib.sha256()
    for file_path in files:
        relative = file_path.relative_to(source).as_posix().encode("utf-8")
        data = file_path.read_bytes()
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest(), len(files)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_path", help="Skill directory containing SKILL.md")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        fingerprint, file_count = compute_package_fingerprint(args.skill_path)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"[ERROR] Package fingerprint failed: {error}")
        return 1
    print(f"SHA-256 {fingerprint} ({file_count} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
