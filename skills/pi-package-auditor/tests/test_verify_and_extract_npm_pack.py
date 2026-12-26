#!/usr/bin/env python3
"""Regression tests for verify_and_extract_npm_pack.py."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify_and_extract_npm_pack.py"


class NpmPackGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def make_archive(self, members: list[tuple[str, bytes | None, bytes | None]]) -> Path:
        archive_path = self.root / "demo-1.0.0.tgz"
        with tarfile.open(archive_path, "w:gz") as archive:
            for name, content, link_target in members:
                member = tarfile.TarInfo(name)
                if link_target is not None:
                    member.type = tarfile.SYMTYPE
                    member.linkname = link_target.decode("utf-8")
                    archive.addfile(member)
                else:
                    payload = content or b""
                    member.size = len(payload)
                    archive.addfile(member, io.BytesIO(payload))
        return archive_path

    def write_metadata(self, archive_path: Path, *, corrupt_sha1: bool = False) -> tuple[Path, Path]:
        data = archive_path.read_bytes()
        sha1 = hashlib.sha1(data).hexdigest()
        if corrupt_sha1:
            sha1 = "0" * 40
        integrity = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode("ascii")
        view_path = self.root / "npm-view.json"
        pack_path = self.root / "npm-pack.json"
        view_path.write_text(
            json.dumps({
                "name": "demo",
                "version": "1.0.0",
                "dist": {"shasum": sha1, "integrity": integrity},
            }),
            encoding="utf-8",
        )
        pack_path.write_text(
            json.dumps([{
                "name": "demo",
                "version": "1.0.0",
                "filename": archive_path.name,
                "shasum": hashlib.sha1(data).hexdigest(),
                "integrity": integrity,
            }]),
            encoding="utf-8",
        )
        return view_path, pack_path

    def run_guard(
        self,
        view_path: Path,
        pack_path: Path,
        *extra: str,
        extract_dir: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--view-json",
                str(view_path),
                "--pack-json",
                str(pack_path),
                "--extract-dir",
                str(extract_dir or self.root / "extracted"),
                *extra,
            ],
            text=True,
            capture_output=True,
            timeout=10,
            check=False,
        )

    def test_valid_archive_is_verified_and_extracted(self) -> None:
        archive_path = self.make_archive([("package/index.js", b"export default 1;\n", None)])
        view_path, pack_path = self.write_metadata(archive_path)

        result = self.run_guard(view_path, pack_path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "extracted/package/index.js").read_bytes(), b"export default 1;\n")
        summary = json.loads(result.stdout)
        self.assertEqual(summary["name"], "demo")
        self.assertIn("dist.integrity:sha512", summary["integrity"])

    def test_traversal_is_refused_without_external_write(self) -> None:
        archive_path = self.make_archive([("../escape.txt", b"no", None)])
        view_path, pack_path = self.write_metadata(archive_path)

        result = self.run_guard(view_path, pack_path)

        self.assertEqual(result.returncode, 2)
        self.assertIn("traversal", result.stderr)
        self.assertFalse((self.root / "escape.txt").exists())
        self.assertFalse((self.root / "extracted").exists())

    def test_control_character_path_is_refused(self) -> None:
        archive_path = self.make_archive([("package/hidden\nname.js", b"no", None)])
        view_path, pack_path = self.write_metadata(archive_path)

        result = self.run_guard(view_path, pack_path)

        self.assertEqual(result.returncode, 2)
        self.assertIn("unsafe archive member name", result.stderr)
        self.assertFalse((self.root / "extracted").exists())

    def test_top_level_member_is_refused(self) -> None:
        archive_path = self.make_archive([
            (".npmrc", b"registry=http://untrusted.invalid/\n", None),
            ("package/index.js", b"ok", None),
        ])
        view_path, pack_path = self.write_metadata(archive_path)

        result = self.run_guard(view_path, pack_path)

        self.assertEqual(result.returncode, 2)
        self.assertIn("must stay under package/", result.stderr)
        self.assertFalse((self.root / "extracted").exists())

    def test_symlink_is_refused(self) -> None:
        archive_path = self.make_archive([("package/link", None, b"../../outside")])
        view_path, pack_path = self.write_metadata(archive_path)

        result = self.run_guard(view_path, pack_path)

        self.assertEqual(result.returncode, 2)
        self.assertIn("links and special", result.stderr)
        self.assertFalse((self.root / "extracted").exists())

    def test_integrity_mismatch_is_refused(self) -> None:
        archive_path = self.make_archive([("package/index.js", b"ok", None)])
        view_path, pack_path = self.write_metadata(archive_path, corrupt_sha1=True)

        result = self.run_guard(view_path, pack_path)

        self.assertEqual(result.returncode, 2)
        self.assertIn("SHA-1 mismatch", result.stderr)
        self.assertFalse((self.root / "extracted").exists())

    def test_unpacked_size_limit_is_enforced(self) -> None:
        archive_path = self.make_archive([("package/index.js", b"large", None)])
        view_path, pack_path = self.write_metadata(archive_path)

        result = self.run_guard(view_path, pack_path, "--max-total-bytes", "4")

        self.assertEqual(result.returncode, 2)
        self.assertIn("unpacked bytes", result.stderr)
        self.assertFalse((self.root / "extracted").exists())

    def test_duplicate_path_is_refused(self) -> None:
        archive_path = self.make_archive([
            ("package/index.js", b"first", None),
            ("package/index.js", b"second", None),
        ])
        view_path, pack_path = self.write_metadata(archive_path)

        result = self.run_guard(view_path, pack_path)

        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate archive path", result.stderr)
        self.assertFalse((self.root / "extracted").exists())

    def test_package_identity_mismatch_is_refused(self) -> None:
        archive_path = self.make_archive([("package/index.js", b"ok", None)])
        view_path, pack_path = self.write_metadata(archive_path)
        payload = json.loads(pack_path.read_text(encoding="utf-8"))
        payload[0]["version"] = "2.0.0"
        pack_path.write_text(json.dumps(payload), encoding="utf-8")

        result = self.run_guard(view_path, pack_path)

        self.assertEqual(result.returncode, 2)
        self.assertIn("version mismatch", result.stderr)
        self.assertFalse((self.root / "extracted").exists())

    def test_destination_outside_audit_root_is_refused(self) -> None:
        archive_path = self.make_archive([("package/index.js", b"ok", None)])
        view_path, pack_path = self.write_metadata(archive_path)
        with tempfile.TemporaryDirectory() as outside_root:
            outside = Path(outside_root) / "extracted"

            result = self.run_guard(view_path, pack_path, extract_dir=outside)

            self.assertEqual(result.returncode, 2)
            self.assertIn("inside the audit root", result.stderr)
            self.assertFalse(outside.exists())

    def test_corrupted_tarball_raises_audit_error_not_traceback(self) -> None:
        import gzip
        import importlib.util

        spec = importlib.util.spec_from_file_location("guard", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        bogus = self.root / "bogus.tgz"
        bogus.write_bytes(gzip.compress(b"definitely not a tar stream"))
        info = module.regular_file(bogus, "npm tarball")

        with self.assertRaises(module.AuditError):
            module.extract_archive(bogus, self.root / "extracted", info)
        self.assertFalse((self.root / "extracted").exists())
        self.assertFalse(list(self.root.glob(".extracted.extract-*")))


if __name__ == "__main__":
    unittest.main()
