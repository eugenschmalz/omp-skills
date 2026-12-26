import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LEDGER = {
    'version': 3,
    'task': {'query': 'Question', 'mode': 'deep', 'as_of': '2025-01-01', 'success_criteria': 'Answer'},
    'questions': [{'id': 'Q1', 'text': 'Question', 'essential': True}],
    'queries': [{'id': 'R1', 'question_id': 'Q1', 'method': 'search', 'text': 'Question', 'goal': 'Find answer', 'status': 'useful'}],
    'sources': [{'id': 'S1', 'url': 'https://example.com/', 'title': 'Source', 'publisher': 'Publisher', 'source_type': 'primary', 'published_at': None, 'accessed_at': '2025-01-01', 'query_ids': ['R1']}],
    'claims': [{'id': 'C1', 'question_id': 'Q1', 'text': 'Answer', 'material': True, 'requires_independent': False, 'confidence': 'high', 'evidence': [{'source_id': 'S1', 'quote': 'Answer', 'locator': 'Section'}]}],
    'contradictions': [], 'gaps': [], 'verdict': 'done',
}


class ProtocolTests(unittest.TestCase):
    def run_ledger(self, ledger, synthesis=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'ledger.json'
            path.write_text(json.dumps(ledger))
            args = [sys.executable, str(ROOT / 'scripts/scout-research-state.py'), str(path)]
            if synthesis == 'missing':
                args.append(str(Path(directory) / 'missing.md'))
            elif synthesis:
                summary = Path(directory) / 'synthesis.md'
                summary.write_text('The source supports this answer, as documented in the quoted evidence and research ledger. https://example.com/')
                args.append(str(summary))
            result = subprocess.run(args, capture_output=True, text=True, timeout=10)
            return result, json.loads(result.stdout)

    def test_valid_ledger(self):
        result, output = self.run_ledger(LEDGER, synthesis=True)
        self.assertEqual(result.returncode, 0, output)
        self.assertTrue(output['valid'])

    def test_invalid_ledger(self):
        result, output = self.run_ledger({**LEDGER, 'version': 2})
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(output['valid'])
        self.assertTrue(output['errors'])

    def test_missing_synthesis(self):
        result, output = self.run_ledger(LEDGER, synthesis='missing')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(output['synthesis_checked'])
        self.assertTrue(output['errors'])

    @unittest.skipUnless(shutil.which('jq'), 'jq not installed')
    def test_health_probe(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            curl = root / 'curl'
            curl.write_text('#!/bin/sh\nwhile [ "$1" != "-o" ]; do shift; done\nshift\nprintf \'{"results":[{"engine":"stub"}]}\' > "$1"\nprintf 200\n')
            curl.chmod(0o755)
            env = {**os.environ, 'PATH': str(root) + os.pathsep + os.environ['PATH'], 'SEARXNG_HEALTH_RUN_DIR': directory}
            command = ['bash', str(ROOT / 'scripts/scout-searxng-health.sh'), 'https://example.com']
            result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            output = json.loads(result.stdout)
            self.assertTrue(output['ok'])
            self.assertEqual(output['result_count'], 1)
            self.assertEqual(list(root.glob('searxng-health.*')), [])
            env['SEARXNG_HEALTH_RUN_DIR'] = str(root / 'missing')
            result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(json.loads(result.stdout)['ok'])


if __name__ == '__main__':
    unittest.main()
