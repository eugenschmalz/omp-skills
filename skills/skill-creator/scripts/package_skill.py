#!/usr/bin/env python3
"""Create a bounded, verified .skill archive from one skill directory."""

import argparse
import os
import stat
import tempfile
import zipfile
from pathlib import Path

from quick_validate import build_validation_report

MAX_FILES = 2000
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_TOTAL_BYTES = 100 * 1024 * 1024
SECRET_NAMES = {
    ".env",
    ".npmrc",
    ".pypirc",
    "credentials.json",
    "id_ed25519",
    "id_rsa",
    "service-account.json",
}
SECRET_SUFFIXES = {".key", ".pem", ".p12", ".pfx"}


def _inside(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def collect_package_files(skill_path: Path) -> list[Path]:
    """Return bounded regular files or raise ValueError for unsafe content."""
    files: list[Path] = []
    total_bytes = 0

    for root, dirnames, filenames in os.walk(skill_path, followlinks=False):
        root_path = Path(root)
        safe_dirs = []
        for dirname in sorted(dirnames):
            directory = root_path / dirname
            relative = directory.relative_to(skill_path)
            if directory.is_symlink():
                raise ValueError(f"symlink directory is not allowed: {relative}")
            if dirname == "__pycache__":
                continue
            if dirname.startswith("."):
                raise ValueError(f"hidden directory is not allowed: {relative}")
            safe_dirs.append(dirname)
        dirnames[:] = safe_dirs

        for filename in sorted(filenames):
            file_path = root_path / filename
            relative = file_path.relative_to(skill_path)
            if file_path.is_symlink():
                raise ValueError(f"symlink file is not allowed: {relative}")
            mode = file_path.lstat().st_mode
            if not stat.S_ISREG(mode):
                raise ValueError(f"special file is not allowed: {relative}")
            if filename in SECRET_NAMES or file_path.suffix.lower() in SECRET_SUFFIXES:
                raise ValueError(f"secret-like file is not allowed: {relative}")
            if any(part.startswith(".") for part in relative.parts):
                raise ValueError(f"hidden file is not allowed: {relative}")

            size = file_path.stat().st_size
            if size > MAX_FILE_BYTES:
                raise ValueError(
                    f"file exceeds {MAX_FILE_BYTES} bytes: {relative} ({size} bytes)"
                )
            total_bytes += size
            if total_bytes > MAX_TOTAL_BYTES:
                raise ValueError(
                    f"package exceeds total size limit of {MAX_TOTAL_BYTES} bytes"
                )
            files.append(file_path)
            if len(files) > MAX_FILES:
                raise ValueError(f"package exceeds file limit of {MAX_FILES}")

    return files


def package_skill(
    skill_path: str | Path,
    output_dir: str | Path | None = None,
    *,
    force: bool = False,
    dry_run: bool = False,
    verbose: bool = False,
) -> Path | None:
    """Validate and package one skill; return the archive path on success."""
    source = Path(skill_path).expanduser().resolve()
    if not source.is_dir():
        print(f"[ERROR] Skill folder not found or not a directory: {source}")
        return None
    if not (source / "SKILL.md").is_file():
        print(f"[ERROR] SKILL.md not found in {source}")
        return None

    report = build_validation_report(source)
    if report["errors"]:
        print("[ERROR] Validation failed:")
        for issue in report["errors"]:
            print(f"  - {issue}")
        return None
    if report["warnings"]:
        print("[WARN] Validation warnings:")
        for issue in report["warnings"]:
            print(f"  - {issue}")

    try:
        files = collect_package_files(source)
    except (OSError, ValueError) as error:
        print(f"[ERROR] Unsafe or unreadable package content: {error}")
        return None

    destination_dir = (
        Path(output_dir).expanduser().resolve() if output_dir else Path.cwd().resolve()
    )
    if _inside(destination_dir, source):
        print("[ERROR] Output directory cannot be inside the skill directory")
        return None

    archive = destination_dir / f"{source.name}.skill"
    if archive.exists() and not force:
        print(f"[ERROR] Archive already exists; use --force only when authorized: {archive}")
        return None

    print(f"[INFO] Validated {len(files)} file(s); output: {archive}")
    if verbose:
        for file_path in files:
            print(f"  - {file_path.relative_to(source)}")
    if dry_run:
        print("[DRY RUN] No archive was written")
        return archive

    destination_dir.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f".{source.name}-", suffix=".skill.tmp", dir=destination_dir, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)

        with zipfile.ZipFile(temporary_path, "w", zipfile.ZIP_DEFLATED) as archive_file:
            for file_path in files:
                relative = file_path.relative_to(source)
                archive_file.write(file_path, Path(source.name) / relative)

        with zipfile.ZipFile(temporary_path) as archive_file:
            bad_entry = archive_file.testzip()
            if bad_entry is not None:
                raise ValueError(f"archive integrity check failed at {bad_entry}")
            expected = {
                (Path(source.name) / file_path.relative_to(source)).as_posix()
                for file_path in files
            }
            if set(archive_file.namelist()) != expected:
                raise ValueError("archive entry verification failed")

        if archive.exists() and not force:
            raise FileExistsError(f"archive appeared during packaging: {archive}")
        os.replace(temporary_path, archive)
        temporary_path = None
        print(f"[OK] Packaged and verified: {archive}")
        return archive
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print(f"[ERROR] Packaging failed: {error}")
        return None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_path", help="Skill directory containing SKILL.md")
    parser.add_argument("output_dir", nargs="?", help="Archive output directory")
    parser.add_argument("--dry-run", action="store_true", help="Validate without writing")
    parser.add_argument("--force", action="store_true", help="Replace an existing archive")
    parser.add_argument("--verbose", action="store_true", help="List every archived file")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    result = package_skill(
        args.skill_path,
        args.output_dir,
        force=args.force,
        dry_run=args.dry_run,
        verbose=args.verbose,
    )
    return 0 if result is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
