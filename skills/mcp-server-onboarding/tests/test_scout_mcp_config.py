import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "scout_mcp_config.py"
DESCRIPTION = "Use when inspecting a specific configured service and explaining its supported operations. " + "Provides carefully scoped capabilities for ordinary tasks without accessing unrelated systems. " + "Not for modifying credentials or managing unrelated services."


class ScoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.paths = [self.root / name for name in ("mcp.json", "active.json", "parked.json")]
        self.config = {"mcpServers": {"always": {"command": "python3", "enabled": True}, "active": {"command": "python3", "enabled": False}, "parked": {"type": "http", "url": "https://example.org/mcp", "enabled": False}}}
        self.active = [{"name": "active", "description": DESCRIPTION}]
        self.parked = [{"name": "parked", "description": DESCRIPTION}]

    def run_scout(self, write=True):
        if write:
            for path, data in zip(self.paths, (self.config, self.active, self.parked)):
                path.write_text(json.dumps(data), encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), "--mcp-json", str(self.paths[0]), "--active-catalog", str(self.paths[1]), "--parked-catalog", str(self.paths[2])], capture_output=True, text=True, check=False)
        return result, json.loads(result.stdout)

    def test_clean_three_tier_configuration(self):
        result, output = self.run_scout()
        self.assertEqual((result.returncode, output["verdict"]), (0, "clean"))
        self.assertEqual(output["catalogs"], {"active": 1, "parked": 1})

    def test_duplicate_keys_at_any_depth(self):
        self.run_scout()
        self.paths[0].write_text('{"mcpServers":{"x":{"command":"a","command":"b"}}}', encoding="utf-8")
        result, output = self.run_scout(write=False)
        self.assertEqual(result.returncode, 1)
        self.assertTrue(any("duplicate" in error for error in output["errors"]))

    def test_unsupported_schema_and_transport(self):
        self.config["mcpServers"]["active"].update({"exposure": "x", "toolExposure": "y"})
        self.config["mcpServers"]["parked"]["type"] = "streamable-http"
        result, output = self.run_scout()
        self.assertEqual(result.returncode, 1)
        self.assertTrue(all(any(term in e for e in output["errors"]) for term in ("exposure", "toolExposure", "transport")))

    def test_latest_package_warns(self):
        self.config["mcpServers"]["active"].update({"command": "npx", "args": ["-y", "example@latest"]})
        result, output = self.run_scout()
        self.assertEqual((result.returncode, output["verdict"]), (0, "warnings"))
        self.assertTrue(any("latest" in warning for warning in output["warnings"]))

    def test_catalog_invariants(self):
        self.active.extend([{"name": "always", "description": DESCRIPTION}, {"name": "parked", "description": "x" * 2001 + " /" + "home/private"}])
        result, output = self.run_scout()
        self.assertEqual(result.returncode, 1)
        self.assertTrue(all(any(term in e for e in output["errors"]) for term in ("always-on", "both catalogs", "private material", "2000")))

    def test_missing_files(self):
        result, output = self.run_scout(write=False)
        self.assertEqual((result.returncode, output["verdict"]), (1, "fail"))
        self.assertEqual(sum(not value for value in output["files"].values()), 3)

    def test_secret_canary_never_emitted_on_errors(self):
        canary = "CANARY_SECRET_VALUE_999"
        self.config["mcpServers"]["active"].update({"env": {"TOKEN": canary}, "auth": {"secret": canary}, "exposure": canary})
        self.config["mcpServers"]["parked"].update({"headers": {"Authorization": canary}, "oauth": {"clientSecret": canary}, "url": "https://example.org/?token=" + canary, "requestIdFormat": canary})
        result, output = self.run_scout()
        self.assertEqual(result.returncode, 1)
        self.assertNotIn(canary, result.stdout)
        self.assertNotIn(canary, result.stderr)
        self.assertTrue(output["warnings"])


if __name__ == "__main__":
    unittest.main()
