import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

CHECK = Path(__file__).resolve().parents[1] / 'scripts/check.sh'
VALID = '''# REGISTRATION
Source: fixture
# FLOW
One source
# FINDINGS
1. OBSERVED value 42
# THREATS TO VALIDITY
None known
# VERDICT
useful
# REPRODUCTION
Read fixture
'''


class CheckTests(unittest.TestCase):
    def check_fixture(self, text, code, message):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.md'
            path.write_text(text)
            before = hashlib.sha256(path.read_bytes()).digest()
            result = subprocess.run(['bash', str(CHECK), str(path)], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, code, result.stdout + result.stderr)
            self.assertIn(message, result.stdout)
            self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), before)

    def test_valid(self):
        self.check_fixture(VALID, 0, 'PASS')

    def test_missing_section(self):
        self.check_fixture(VALID.replace('# THREATS TO VALIDITY', '# OTHER'), 1, 'missing section THREATS')

    def test_opinion(self):
        self.check_fixture(VALID.replace('value 42', 'best value 42'), 1, 'opinion wording')

    def test_quote_exemption(self):
        self.check_fixture(VALID.replace('OBSERVED value 42', 'QUOTE "best value 42"'), 0, 'anchored QUOTE')

    def test_uri_in_quote(self):
        for scheme in ('agent', 'artifact', 'history'):
            with self.subTest(scheme=scheme):
                uri = scheme + ':' + '//' + 'example'
                self.check_fixture(VALID.replace('OBSERVED value 42', 'QUOTE "' + uri + '"'), 1, 'session-internal URI')

    def test_unlabeled(self):
        self.check_fixture(VALID.replace('OBSERVED value 42', 'value 42'), 1, 'without provenance label')

    def test_misordered(self):
        self.check_fixture(VALID.replace('# FINDINGS', '# TEMP').replace('# THREATS TO VALIDITY', '# FINDINGS').replace('# TEMP', '# THREATS'), 1, 'fail closed')


if __name__ == '__main__':
    unittest.main()
