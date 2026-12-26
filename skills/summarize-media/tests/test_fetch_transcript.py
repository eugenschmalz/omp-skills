#!/usr/bin/env python3
"""Offline synthetic tests for the transcript output directory lifecycle."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "fetch-transcript.py"

STUB = r"""#!/usr/bin/env bash
# Stub yt-dlp: metadata on --dump-json, writes a synthetic SRT on download.
out=""
prev=""
for a in "$@"; do
  if [ "$prev" = "-o" ]; then out="$a"; fi
  prev="$a"
done
case " $* " in
  *" --dump-json "*)
    printf '%s\n' '{"id":"synthetic-video","title":"Synthetic Title","duration":12,"subtitles":{"en-orig":[{"ext":"srt"}]},"automatic_captions":{}}'
    exit 0 ;;
esac
if [ -n "$out" ]; then
  target="${out%.%(ext)s}.en-orig.srt"
  printf '1\n00:00:00,000 --> 00:00:01,000\nHello synthetic world.\n\n2\n00:00:01,000 --> 00:00:02,000\nSecond synthetic line.\n' > "$target"
  exit 0
fi
exit 1
"""


class FetchTranscriptLifecycleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tempdir = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tempdir.cleanup)
        cls.run_dir = pathlib.Path(cls.tempdir.name)
        cls.bin_dir = cls.run_dir / "bin"
        cls.bin_dir.mkdir(parents=True, exist_ok=True)
        stub = cls.bin_dir / "yt-dlp"
        stub.write_text(STUB)
        stub.chmod(0o755)
        cls.env = dict(os.environ, PATH=f"{cls.bin_dir}:{os.environ.get('PATH', '')}")
        cls.outdir = cls.run_dir / "transcripts"

    def run_script(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True, text=True, timeout=30, env=self.env,
        )

    def test_missing_outdir_rejected_no_default(self):
        result = self.run_script("https://example.invalid/watch?v=synthetic")
        self.assertEqual(result.returncode, 1)
        self.assertIn("--outdir is required", result.stdout)
        self.assertNotIn("transcript-", result.stdout)

    def test_explicit_new_outdir_is_created(self):
        outside = self.run_dir / "new-output"
        result = self.run_script(
            "https://example.invalid/watch?v=synthetic", "--outdir", str(outside)
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(outside.is_dir())
        self.assertTrue(pathlib.Path(json.loads(result.stdout)["transcript_path"]).is_file())

    def test_synthetic_capture_inside_managed_run(self):
        result = self.run_script(
            "https://example.invalid/watch?v=synthetic", "--outdir", str(self.outdir)
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        for key in ("transcript_path", "chunks_path", "srt_path"):
            path = pathlib.Path(payload[key])
            self.assertTrue(path.is_file(), key)
            self.assertTrue(str(path).startswith(str(self.run_dir)), key)
        chunks = pathlib.Path(payload["chunks_path"]).read_text(encoding="utf-8")
        self.assertIn("Hello synthetic world", chunks)


if __name__ == "__main__":
    unittest.main(verbosity=2)
