#!/usr/bin/env python3
"""Verify one npm pack artifact and extract only safe regular files/directories."""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import hmac
import json
import os
import re
import shutil
import stat
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

DEFAULT_MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
DEFAULT_MAX_MEMBERS = 20_000
DEFAULT_MAX_FILE_BYTES = 128 * 1024 * 1024
DEFAULT_MAX_TOTAL_BYTES = 512 * 1024 * 1024
MAX_JSON_BYTES = 20 * 1024 * 1024
SUPPORTED_SRI = ("sha512", "sha384", "sha256", "sha1")
WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:")
CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")
SHA1_RE = re.compile(r"^[0-9a-fA-F]{40}$")


class AuditError(Exception):
    """Expected validation or extraction refusal."""


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def regular_file(path: Path, label: str, max_bytes: int | None = None) -> os.stat_result:
    try:
        info = path.lstat()
    except OSError as error:
        raise AuditError(f"{label} is not readable: {error}") from error
    if not stat.S_ISREG(info.st_mode):
        raise AuditError(f"{label} must be a regular non-symlink file: {path}")
    if max_bytes is not None and info.st_size > max_bytes:
        raise AuditError(f"{label} exceeds {max_bytes} bytes: {info.st_size}")
    return info


def load_json(path: Path, label: str) -> Any:
    regular_file(path, label, MAX_JSON_BYTES)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise AuditError(f"invalid {label}: {error}") from error


def one_object(payload: Any, label: str) -> dict[str, Any]:
    if isinstance(payload, list):
        if len(payload) != 1:
            raise AuditError(f"{label} must contain exactly one package result")
        payload = payload[0]
    if not isinstance(payload, dict):
        raise AuditError(f"{label} must be a JSON object")
    return payload


def artifact_path(pack_json: Path, pack: dict[str, Any]) -> Path:
    filename = pack.get("filename")
    if not isinstance(filename, str) or not filename:
        raise AuditError("npm pack JSON is missing filename")
    if CONTROL_CHAR_RE.search(filename) or "\\" in filename or PurePosixPath(filename).name != filename:
        raise AuditError(f"unsafe npm pack filename: {filename!r}")
    artifact = pack_json.parent / filename
    regular_file(artifact, "npm tarball")
    return artifact


def file_digest(path: Path, algorithm: str, cache: dict[str, bytes]) -> bytes:
    if algorithm in cache:
        return cache[algorithm]
    digest = hashlib.new(algorithm)
    try:
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as error:
        raise AuditError(f"cannot hash npm tarball: {error}") from error
    cache[algorithm] = digest.digest()
    return cache[algorithm]


def verify_sha1(path: Path, expected: Any, label: str, cache: dict[str, bytes]) -> bool:
    if expected is None:
        return False
    if not isinstance(expected, str) or not SHA1_RE.fullmatch(expected):
        raise AuditError(f"invalid {label} SHA-1 value")
    actual = file_digest(path, "sha1", cache).hex()
    if not hmac.compare_digest(actual.lower(), expected.lower()):
        raise AuditError(f"{label} SHA-1 mismatch")
    return True


def parse_sri(value: Any, label: str) -> dict[str, list[bytes]]:
    if not isinstance(value, str) or not value.strip():
        raise AuditError(f"invalid {label} SRI value")
    parsed: dict[str, list[bytes]] = {}
    for token in value.split():
        algorithm, separator, encoded = token.partition("-")
        if not separator or algorithm not in SUPPORTED_SRI:
            continue
        encoded = encoded.split("?", 1)[0]
        try:
            padding = "=" * ((-len(encoded)) % 4)
            raw = base64.b64decode(encoded + padding, validate=True)
        except (ValueError, binascii.Error) as error:
            raise AuditError(f"invalid {label} SRI digest") from error
        parsed.setdefault(algorithm, []).append(raw)
    if not parsed:
        raise AuditError(f"{label} contains no supported SRI digest")
    return parsed


def verify_sri(path: Path, expected: Any, label: str, cache: dict[str, bytes]) -> str:
    candidates = parse_sri(expected, label)
    algorithm = next(item for item in SUPPORTED_SRI if item in candidates)
    actual = file_digest(path, algorithm, cache)
    if not any(hmac.compare_digest(actual, candidate) for candidate in candidates[algorithm]):
        raise AuditError(f"{label} {algorithm} SRI mismatch")
    return algorithm


def verify_identity_and_integrity(
    artifact: Path,
    view: dict[str, Any],
    pack: dict[str, Any],
) -> list[str]:
    for field in ("name", "version"):
        if not isinstance(view.get(field), str) or not view[field]:
            raise AuditError(f"npm view JSON is missing {field}")
        if pack.get(field) != view[field]:
            raise AuditError(f"npm view/pack {field} mismatch")

    dist = view.get("dist")
    if not isinstance(dist, dict):
        raise AuditError("npm view JSON is missing dist metadata")

    cache: dict[str, bytes] = {}
    verified: list[str] = []
    if verify_sha1(artifact, dist.get("shasum"), "npm view dist.shasum", cache):
        verified.append("dist.shasum")
    if dist.get("integrity") is not None:
        algorithm = verify_sri(artifact, dist["integrity"], "npm view dist.integrity", cache)
        verified.append(f"dist.integrity:{algorithm}")
    if pack.get("shasum") is not None:
        verify_sha1(artifact, pack["shasum"], "npm pack shasum", cache)
        verified.append("pack.shasum")
    if pack.get("integrity") is not None:
        algorithm = verify_sri(artifact, pack["integrity"], "npm pack integrity", cache)
        verified.append(f"pack.integrity:{algorithm}")
    if not verified:
        raise AuditError("no registry or npm pack integrity metadata is available")
    return verified


def normalized_member_path(name: str) -> tuple[str, tuple[str, ...]]:
    if not name or CONTROL_CHAR_RE.search(name) or "\\" in name:
        raise AuditError(f"unsafe archive member name: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or WINDOWS_DRIVE_RE.match(name):
        raise AuditError(f"absolute archive member path: {name!r}")
    parts = tuple(part for part in path.parts if part not in ("", "."))
    if not parts or any(part == ".." for part in parts):
        raise AuditError(f"traversal archive member path: {name!r}")
    normalized = "/".join(parts)
    return normalized, parts


def normalized_npm_member_path(member: tarfile.TarInfo) -> tuple[str, tuple[str, ...]]:
    normalized, parts = normalized_member_path(member.name)
    if parts[0] != "package":
        raise AuditError(f"npm archive member must stay under package/: {member.name!r}")
    if len(parts) == 1 and not member.isdir():
        raise AuditError("npm archive package root must be a directory")
    return normalized, parts


def inspect_archive(
    artifact: Path,
    max_members: int,
    max_file_bytes: int,
    max_total_bytes: int,
) -> tuple[int, int, int]:
    entries: dict[str, str] = {}
    member_count = 0
    file_count = 0
    total_bytes = 0
    try:
        with tarfile.open(artifact, mode="r:gz") as archive:
            for member in archive:
                member_count += 1
                if member_count > max_members:
                    raise AuditError(f"archive exceeds {max_members} members")
                normalized, _ = normalized_npm_member_path(member)
                if normalized in entries:
                    raise AuditError(f"duplicate archive path: {normalized}")
                if member.isdir():
                    entries[normalized] = "directory"
                    continue
                if not member.isfile():
                    raise AuditError(f"links and special archive entries are forbidden: {normalized}")
                if member.size < 0 or member.size > max_file_bytes:
                    raise AuditError(f"archive file exceeds limit: {normalized} ({member.size} bytes)")
                total_bytes += member.size
                if total_bytes > max_total_bytes:
                    raise AuditError(f"archive exceeds {max_total_bytes} unpacked bytes")
                entries[normalized] = "file"
                file_count += 1
    except (OSError, tarfile.TarError) as error:
        raise AuditError(f"invalid npm tarball: {error}") from error

    if file_count == 0:
        raise AuditError("archive contains no regular files")
    for normalized in entries:
        parts = normalized.split("/")
        for index in range(1, len(parts)):
            parent = "/".join(parts[:index])
            if entries.get(parent) == "file":
                raise AuditError(f"archive path descends through a file: {normalized}")
    return member_count, file_count, total_bytes


def same_file(before: os.stat_result, after: os.stat_result) -> bool:
    return (
        before.st_dev,
        before.st_ino,
        before.st_size,
        before.st_mtime_ns,
    ) == (
        after.st_dev,
        after.st_ino,
        after.st_size,
        after.st_mtime_ns,
    )


def extract_archive(artifact: Path, destination: Path, expected_stat: os.stat_result) -> None:
    if os.path.lexists(destination):
        raise AuditError(f"extraction destination must not exist: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{destination.name}.extract-", dir=destination.parent))
    try:
        with tarfile.open(artifact, mode="r:gz") as archive:
            for member in archive:
                _, parts = normalized_npm_member_path(member)
                target = staging.joinpath(*parts)
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                if not member.isfile():
                    raise AuditError(f"archive changed after validation: {member.name!r}")
                target.parent.mkdir(parents=True, exist_ok=True)
                source = archive.extractfile(member)
                if source is None:
                    raise AuditError(f"cannot read archive member: {member.name!r}")
                remaining = member.size
                try:
                    with target.open("xb") as output:
                        while remaining:
                            chunk = source.read(min(1024 * 1024, remaining))
                            if not chunk:
                                raise AuditError(f"truncated archive member: {member.name!r}")
                            output.write(chunk)
                            remaining -= len(chunk)
                finally:
                    source.close()
        current_stat = regular_file(artifact, "npm tarball")
        if not same_file(expected_stat, current_stat):
            raise AuditError("npm tarball changed during verification/extraction")
        if os.path.lexists(destination):
            raise AuditError(f"extraction destination appeared during extraction: {destination}")
        os.replace(staging, destination)
    except (tarfile.TarError, EOFError) as error:
        shutil.rmtree(staging, ignore_errors=True)
        raise AuditError(
            f"npm tarball changed or corrupted during extraction: {error}"
        ) from error
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--view-json", required=True, type=Path)
    parser.add_argument("--pack-json", required=True, type=Path)
    parser.add_argument("--extract-dir", required=True, type=Path)
    parser.add_argument("--max-archive-bytes", type=positive_int, default=DEFAULT_MAX_ARCHIVE_BYTES)
    parser.add_argument("--max-members", type=positive_int, default=DEFAULT_MAX_MEMBERS)
    parser.add_argument("--max-file-bytes", type=positive_int, default=DEFAULT_MAX_FILE_BYTES)
    parser.add_argument("--max-total-bytes", type=positive_int, default=DEFAULT_MAX_TOTAL_BYTES)
    return parser


def run(args: argparse.Namespace) -> dict[str, Any]:
    view_json = args.view_json.expanduser().resolve()
    pack_json = args.pack_json.expanduser().resolve()
    audit_root = pack_json.parent
    if view_json.parent != audit_root:
        raise AuditError("npm view/pack JSON files must share one audit root")
    destination = args.extract_dir.expanduser().resolve()
    try:
        relative_destination = destination.relative_to(audit_root)
    except ValueError as error:
        raise AuditError("extraction destination must stay inside the audit root") from error
    if not relative_destination.parts:
        raise AuditError("extraction destination cannot be the audit root")

    view = one_object(load_json(view_json, "npm view JSON"), "npm view JSON")
    pack = one_object(load_json(pack_json, "npm pack JSON"), "npm pack JSON")
    artifact = artifact_path(pack_json, pack)
    initial_stat = regular_file(artifact, "npm tarball", args.max_archive_bytes)
    verified = verify_identity_and_integrity(artifact, view, pack)
    members, files, total_bytes = inspect_archive(
        artifact,
        args.max_members,
        args.max_file_bytes,
        args.max_total_bytes,
    )
    extract_archive(artifact, destination, initial_stat)
    return {
        "name": view["name"],
        "version": view["version"],
        "integrity": verified,
        "members": members,
        "regularFiles": files,
        "unpackedBytes": total_bytes,
        "extracted": str(destination),
    }


def main() -> int:
    args = build_parser().parse_args()
    try:
        result = run(args)
    except (AuditError, OSError) as error:
        print(f"[REFUSED] {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
