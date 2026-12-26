#!/usr/bin/env python3
"""Stage, screen, and package a skill without modifying its source."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile


SCANNER = Path(__file__).resolve().parent / "scan-personal.sh"
DEFAULT_VALIDATOR = Path(__file__).resolve().parents[2] / "skill-creator/scripts/quick_validate.py"
MANIFEST_NAME = ".batch-manifest.json"


def inside(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.is_file() and not p.is_symlink()
                  and "__pycache__" not in p.relative_to(root).parts)


def stage(src: Path, destination: Path) -> dict:
    src, destination = src.resolve(), destination.resolve()
    if not src.is_dir():
        raise ValueError("source is not a directory")
    if inside(destination, src):
        raise ValueError("staging directory must be outside source")
    if destination.exists():
        raise ValueError("staging directory already exists")
    excluded = []
    staged = []

    def ignore(directory: str, names: list[str]) -> set[str]:
        skipped = {name for name in names if name in {".git", "__pycache__"}
                   or name.endswith(".pyc") or name.startswith(".env")
                   or (Path(directory) / name).is_symlink()}
        excluded.extend((Path(directory) / name).relative_to(src).as_posix() for name in skipped)
        return skipped

    shutil.copytree(src, destination, ignore=ignore)
    staged.extend(p.relative_to(destination).as_posix() for p in files(destination))
    return {"ok": True, "command": "stage", "src": str(src), "staging_dir": str(destination),
            "staged_files": staged, "excluded": sorted(excluded)}


def verify(root: Path, markers: str, validator: Path | None) -> dict:
    root = root.resolve()
    scan = {"hard_count": 0, "soft_count": 0, "hard": [], "soft": []}
    syntax = {"ok": True, "errors": []}
    validation = {"status": "skipped", "errors": [], "warnings": []}
    result = {"ok": False, "command": "verify", "staging_dir": str(root), "scan": scan,
              "syntax": syntax, "validator": validation, "errors": [], "warnings": []}
    if not root.is_dir():
        result["errors"].append("staging directory does not exist")
        return result
    if not markers.strip():
        result["errors"].append("personal markers must be non-empty")
        return result
    env = os.environ.copy()
    env["PERSONAL_MARKERS"] = markers
    try:
        proc = subprocess.run(["sh", str(SCANNER), str(root)], capture_output=True, text=True,
                              env=env, check=False)
        data = json.loads(proc.stdout)
        if proc.returncode or not data.get("ok"):
            raise ValueError("scanner failed")
        for kind in ("hard", "soft"):
            hits = data[kind]
            scan[kind] = [{"file": hit["file"], "line": hit["line"], "class": kind} for hit in hits]
            scan[f"{kind}_count"] = len(hits)
    except (OSError, ValueError, KeyError, TypeError):
        result["errors"].append("personal scan failed")

    with tempfile.TemporaryDirectory() as cache:
        env = os.environ.copy()
        env["PYTHONPYCACHEPREFIX"] = cache
        for path in files(root):
            if path.suffix not in {".py", ".sh"}:
                continue
            cmd = (["python3", "-m", "py_compile", str(path)] if path.suffix == ".py"
                   else ["bash", "-n", str(path)])
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)
                if proc.returncode:
                    syntax["errors"].append(path.relative_to(root).as_posix())
            except OSError:
                syntax["errors"].append(path.relative_to(root).as_posix())
    syntax["ok"] = not syntax["errors"]

    validator = validator.resolve() if validator else DEFAULT_VALIDATOR
    if not validator.is_file():
        result["warnings"].append("skill validator unavailable")
    else:
        try:
            proc = subprocess.run(["python3", str(validator), "--json", str(root)],
                                  capture_output=True, text=True, check=False)
            report = json.loads(proc.stdout)
            validation.update(status="completed", errors=report["errors"], warnings=report["warnings"])
            if proc.returncode and not validation["errors"]:
                validation["errors"].append("validator failed")
        except (OSError, ValueError, KeyError, TypeError):
            validation.update(status="failed", errors=["validator failed"])
    result["ok"] = not (result["errors"] or scan["hard_count"] or syntax["errors"]
                        or validation["errors"])
    return result


def pack(root: Path, out: Path, markers: str, src: Path | None,
         validator: Path | None, force: bool) -> dict:
    root, out = root.resolve(), out.resolve()
    if inside(out, root) or (src is not None and inside(out, src.resolve())):
        raise ValueError("archive must be outside staging and source")
    if out.exists() and not force:
        raise ValueError("archive already exists")
    report = verify(root, markers, validator)
    if not report["ok"]:
        return {"ok": False, "command": "pack", "verify": report}
    paths = files(root)
    names = [p.relative_to(root).as_posix() for p in paths]
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path, name in zip(paths, names):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            with path.open("rb") as source, archive.open(info, "w") as target:
                shutil.copyfileobj(source, target)
    with zipfile.ZipFile(out) as archive:
        if archive.namelist() != names:
            raise ValueError("archive entries do not match staging files")
    return {"ok": True, "command": "pack", "archive": str(out), "files_count": len(names),
            "verify": report}


def _staged_skill_dirs(staging_root: Path) -> list[Path]:
    return sorted(p for p in staging_root.iterdir() if p.is_dir() and not p.name.startswith("."))


def _skill_purpose(skill_dir: Path) -> str:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return ""
    text = skill_md.read_text(encoding="utf-8-sig", errors="replace")
    match = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not match:
        return ""
    for line in match.group(1).splitlines():
        if line.startswith("description:"):
            value = line.split(":", 1)[1].strip().strip('"').strip("'")
            short = value.split(" Not for ", 1)[0].rstrip(".")
            return short[:120] + ("..." if len(short) > 120 else "")
    return ""


def _readme_row(skill_dir: Path) -> str:
    has_scripts = any(p.is_file() for p in (skill_dir / "scripts").rglob("*")) if (skill_dir / "scripts").is_dir() else False
    kind = "Script-backed" if has_scripts else "Text-only"
    tests_dir = skill_dir / "tests"
    test_count = 0
    if tests_dir.is_dir():
        for test_file in sorted(tests_dir.glob("test_*.py")):
            test_count += len(re.findall(r"^\s*def test_", test_file.read_text(encoding="utf-8", errors="replace"), re.MULTILINE))
    tests_col = str(test_count) if test_count else "—"
    purpose = _skill_purpose(skill_dir) or f"Portable `{skill_dir.name}` skill"
    return f"| `skills/{skill_dir.name}/` | {kind} | {tests_col} | {purpose} |"


def batch_stage(sources: list[Path], staging_root: Path) -> dict:
    if not sources:
        raise ValueError("at least one source directory is required")
    staging_root = staging_root.resolve()
    resolved: list[Path] = []
    seen: set[str] = set()
    for src in sources:
        rp = src.resolve()
        if not rp.is_dir():
            raise ValueError(f"source is not a directory: {src}")
        if inside(staging_root, rp) or inside(rp, staging_root):
            raise ValueError(f"staging root overlaps source: {rp.name}")
        if rp.name in seen:
            raise ValueError(f"duplicate skill name: {rp.name}")
        if (staging_root / rp.name).exists():
            raise ValueError(f"staging target already exists: {rp.name}")
        seen.add(rp.name)
        resolved.append(rp)
    staging_root.mkdir(parents=True, exist_ok=True)
    items = [stage(rp, staging_root / rp.name) for rp in resolved]
    manifest = {"staging_root": str(staging_root), "skills": items}
    (staging_root / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"ok": True, "command": "batch-stage", "staging_root": str(staging_root),
            "count": len(items), "skills": [item["staging_dir"] for item in items]}


def batch_verify(staging_root: Path, markers: str, validator: Path | None) -> dict:
    staging_root = staging_root.resolve()
    if not staging_root.is_dir():
        return {"ok": False, "command": "batch-verify", "errors": ["staging root does not exist"], "skills": {}}
    skill_dirs = _staged_skill_dirs(staging_root)
    if not skill_dirs:
        return {"ok": False, "command": "batch-verify", "errors": ["no staged skills found"], "skills": {}}
    reports = {d.name: verify(d, markers, validator) for d in skill_dirs}
    passed = sum(1 for r in reports.values() if r["ok"])
    failed = len(reports) - passed
    return {"ok": failed == 0, "command": "batch-verify", "staging_root": str(staging_root),
            "total": len(reports), "passed": passed, "failed": failed, "skills": reports}


def _sync_dir(src: Path, target: Path, force: bool) -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix=f".{target.name}.tmp-", dir=target.parent))
    try:
        for file_path in files(src):
            dest = tmp_dir / file_path.relative_to(src)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file_path, dest)
        if target.exists():
            if not force:
                raise ValueError(f"sync target already exists: {target}")
            shutil.rmtree(target)
        tmp_dir.rename(target)
    except Exception:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise


def batch_sync(staging_root: Path, markers: str, dist_dir: Path, repo_skills_dir: Path,
               validator: Path | None, force: bool, dry_run: bool, confirm_full_read: bool) -> dict:
    if not dry_run and not confirm_full_read:
        raise ValueError("batch-sync requires --confirm-full-read after reading every staged file")
    staging_root = staging_root.resolve()
    dist_dir, repo_skills_dir = dist_dir.resolve(), repo_skills_dir.resolve()
    for out_dir in (dist_dir, repo_skills_dir):
        if inside(out_dir, staging_root) or inside(staging_root, out_dir):
            raise ValueError("output directories must not overlap staging root")
    report = batch_verify(staging_root, markers, validator)
    if not report["ok"]:
        return {"ok": False, "command": "batch-sync", "dry_run": dry_run, "verify": report}
    skill_dirs = _staged_skill_dirs(staging_root)
    conflicts = []
    for skill_dir in skill_dirs:
        if not force:
            if (dist_dir / f"{skill_dir.name}.zip").exists():
                conflicts.append(str(dist_dir / f"{skill_dir.name}.zip"))
            if (repo_skills_dir / skill_dir.name).exists():
                conflicts.append(str(repo_skills_dir / skill_dir.name))
    if conflicts:
        raise ValueError(f"existing targets require --force: {', '.join(conflicts)}")
    readme_rows = [_readme_row(d) for d in skill_dirs]
    if dry_run:
        return {"ok": True, "command": "batch-sync", "dry_run": True,
                "planned_archives": [str(dist_dir / f"{d.name}.zip") for d in skill_dirs],
                "planned_targets": [str(repo_skills_dir / d.name) for d in skill_dirs],
                "readme_rows": readme_rows, "verify": report}
    dist_dir.mkdir(parents=True, exist_ok=True)
    repo_skills_dir.mkdir(parents=True, exist_ok=True)
    archives, synced = [], []
    for skill_dir in skill_dirs:
        archive_path = dist_dir / f"{skill_dir.name}.zip"
        packed = pack(skill_dir, archive_path, markers, None, validator, force)
        if not packed["ok"]:
            return {"ok": False, "command": "batch-sync", "dry_run": False, "verify": packed["verify"]}
        target_dir = repo_skills_dir / skill_dir.name
        _sync_dir(skill_dir, target_dir, force)
        archives.append(str(archive_path))
        synced.append(str(target_dir))
    return {"ok": True, "command": "batch-sync", "dry_run": False, "archives": archives,
            "synced": synced, "readme_rows": readme_rows, "verify": report}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    staging = commands.add_parser("stage")
    staging.add_argument("src", type=Path)
    staging.add_argument("--staging-dir", type=Path, required=True)
    for name in ("verify", "pack"):
        sub = commands.add_parser(name)
        sub.add_argument("staging_dir", type=Path)
        sub.add_argument("--personal-markers", required=True)
        sub.add_argument("--validator", type=Path)
        if name == "pack":
            sub.add_argument("--out", type=Path, required=True)
            sub.add_argument("--src", type=Path)
            sub.add_argument("--force", action="store_true")
    b_stage = commands.add_parser("batch-stage")
    b_stage.add_argument("sources", nargs="+", type=Path)
    b_stage.add_argument("--staging-root", type=Path, required=True)
    b_verify = commands.add_parser("batch-verify")
    b_verify.add_argument("--staging-root", type=Path, required=True)
    b_verify.add_argument("--personal-markers", required=True)
    b_verify.add_argument("--validator", type=Path)
    b_sync = commands.add_parser("batch-sync")
    b_sync.add_argument("--staging-root", type=Path, required=True)
    b_sync.add_argument("--personal-markers", required=True)
    b_sync.add_argument("--dist-dir", type=Path, required=True)
    b_sync.add_argument("--repo-skills-dir", type=Path, required=True)
    b_sync.add_argument("--validator", type=Path)
    b_sync.add_argument("--force", action="store_true")
    b_sync.add_argument("--dry-run", action="store_true")
    b_sync.add_argument("--confirm-full-read", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "stage":
            result = stage(args.src, args.staging_dir)
        elif args.command == "verify":
            result = verify(args.staging_dir, args.personal_markers, args.validator)
        elif args.command == "pack":
            result = pack(args.staging_dir, args.out, args.personal_markers, args.src,
                          args.validator, args.force)
        elif args.command == "batch-stage":
            result = batch_stage(args.sources, args.staging_root)
        elif args.command == "batch-verify":
            result = batch_verify(args.staging_root, args.personal_markers, args.validator)
        else:
            result = batch_sync(args.staging_root, args.personal_markers, args.dist_dir,
                                args.repo_skills_dir, args.validator, args.force,
                                args.dry_run, args.confirm_full_read)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        result = {"ok": False, "command": args.command, "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
