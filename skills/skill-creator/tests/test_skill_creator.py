#!/usr/bin/env python3
"""Regression tests for the skill-creator command-line tools."""

import os
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}


def run_script(name: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / name), *args],
        check=False,
        capture_output=True,
        text=True,
        env=ENV,
    )


def write_skill(path: Path, name: str = "test-skill", extra: str = "") -> None:
    path.mkdir(parents=True)
    (path / "SKILL.md").write_text(
        "---\n"
        f"name: {name}\n"
        "description: A deterministic test skill used by regression checks.\n"
        f"{extra}"
        "---\n\n"
        "# Test Skill\n\n"
        "## When to Activate\n\n"
        "- Use for regression tests.\n",
        encoding="utf-8",
    )


class SkillCreatorTests(unittest.TestCase):
    def test_description_character_gate(self) -> None:
        for text, expected in [("—", 1), ("«»", 1), ("→", 1), ("😀", 1), ("Привет äöüß", 0), ("\u00a0", 1)]:
            with self.subTest(text=text), tempfile.TemporaryDirectory() as temp_dir:
                skill = Path(temp_dir) / "test-skill"
                write_skill(skill)
                path = skill / "SKILL.md"
                content = path.read_text(encoding="utf-8")
                path.write_text(content.replace("regression checks.", f"regression {text} checks."), encoding="utf-8")
                result = run_script("quick_validate.py", "--json", str(skill))
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(any("disallowed characters" in error for error in report["errors"]), expected == 1)

    def test_description_length_and_nontrigger_warnings(self) -> None:
        for length, expected in [(219, True), (220, False), (420, False), (421, True), (1024, True), (1025, False)]:
            with self.subTest(length=length), tempfile.TemporaryDirectory() as temp_dir:
                skill = Path(temp_dir) / "test-skill"
                write_skill(skill)
                path = skill / "SKILL.md"
                content = path.read_text(encoding="utf-8")
                description = "Not for " + "x" * (length - len("Not for "))
                path.write_text(content.replace("A deterministic test skill used by regression checks.", description), encoding="utf-8")
                result = run_script("quick_validate.py", str(skill), "--json")
                report = json.loads(result.stdout)
                self.assertEqual(result.returncode, int(length > 1024))
                self.assertEqual(any("Description length" in warning for warning in report["warnings"]), expected)
                self.assertFalse(any("non-trigger" in warning for warning in report["warnings"]))

        with tempfile.TemporaryDirectory() as temp_dir:
            skill = Path(temp_dir) / "test-skill"
            write_skill(skill)
            result = run_script("quick_validate.py", "--json", str(skill))
            self.assertEqual(result.returncode, 0)
            self.assertTrue(any("non-trigger" in warning for warning in json.loads(result.stdout)["warnings"]))

    def test_drift_warning_counts_all_markers(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skill = Path(temp_dir) / "test-skill"
            write_skill(skill)
            path = skill / "SKILL.md"
            with path.open("a", encoding="utf-8") as file:
                file.write("\n~/.pi/ jMunch jmunch_tool web_read context7_tool\n")
            result = run_script("quick_validate.py", "--json", str(skill))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            warnings = json.loads(result.stdout)["warnings"]
            drift = [warning for warning in warnings if "Classic-Pi drift:" in warning]
            self.assertEqual(len(drift), 1)
            for count in ("classic_pi_home=1", "jmunch=2", "web_read=1", "context7_legacy=1"):
                self.assertIn(count, drift[0])

    def test_json_report_contains_validation_result(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skill = Path(temp_dir) / "test-skill"
            write_skill(skill)
            for path, expected in [(skill, True), (skill / "missing", False)]:
                with self.subTest(valid=expected):
                    result = run_script("quick_validate.py", "--json", str(path))
                    report = json.loads(result.stdout)
                    self.assertEqual(set(report), {"valid", "message", "errors", "warnings"})
                    self.assertIs(report["valid"], expected)
                    self.assertIsInstance(report["message"], str)
                    self.assertIsInstance(report["errors"], list)
                    self.assertIsInstance(report["warnings"], list)
                    self.assertEqual(result.returncode, 0 if expected else 1)

    def test_validator_rejects_empty_required_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skill = Path(temp_dir) / "empty-fields"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                '---\nname: ""\ndescription: ""\n---\n\n'
                "# Empty\n\n## When to Activate\n\n- Test.\n",
                encoding="utf-8",
            )
            result = run_script("quick_validate.py", str(skill))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("non-empty", result.stdout)

    def test_unknown_frontmatter_field_is_portability_warning(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skill = Path(temp_dir) / "test-skill"
            write_skill(skill, extra="future-field: supported-by-another-client\n")
            result = run_script("quick_validate.py", str(skill))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("Unknown frontmatter", result.stdout)

    def test_validator_rejects_duplicate_frontmatter_keys(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skill = Path(temp_dir) / "duplicate-key"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\nname: duplicate-key\nname: shadowed\n"
                "description: Duplicate key fixture.\n---\n\n"
                "# Duplicate\n\n## When to Activate\n\n- Test.\n",
                encoding="utf-8",
            )
            result = run_script("quick_validate.py", str(skill))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("duplicate key", result.stdout)

    def test_initializer_dry_run_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir) / "skills"
            result = run_script(
                "init_skill.py", "new-skill", "--path", str(parent), "--dry-run"
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse(parent.exists())
            self.assertIn("DRY RUN", result.stdout)

    def test_initializer_defaults_to_minimal_package(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir) / "skills"
            result = run_script("init_skill.py", "new-skill", "--path", str(parent))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            skill = parent / "new-skill"
            files = {path.relative_to(skill).as_posix() for path in skill.rglob("*") if path.is_file()}
            self.assertEqual(files, {"SKILL.md"})

    def test_initializer_examples_are_explicit_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir) / "skills"
            result = run_script(
                "init_skill.py", "new-skill", "--path", str(parent), "--with-examples"
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            skill = parent / "new-skill"
            files = {path.relative_to(skill).as_posix() for path in skill.rglob("*") if path.is_file()}
            self.assertEqual(
                files,
                {
                    "SKILL.md",
                    "assets/example_asset.txt",
                    "references/api_reference.md",
                    "scripts/example.py",
                },
            )

    def test_packager_dry_run_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            skill = root / "test-skill"
            output = root / "dist"
            write_skill(skill)
            result = run_script(
                "package_skill.py", str(skill), str(output), "--dry-run"
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse(output.exists())

    def test_packager_rejects_external_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            skill = root / "test-skill"
            write_skill(skill)
            secret = root / "outside.txt"
            secret.write_text("external content", encoding="utf-8")
            (skill / "linked.txt").symlink_to(secret)
            output = root / "dist"
            result = run_script("package_skill.py", str(skill), str(output))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("symlink", result.stdout.lower())
            self.assertFalse((output / "test-skill.skill").exists())

    def test_packager_refuses_overwrite_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            skill = root / "test-skill"
            output = root / "dist"
            write_skill(skill)
            first = run_script("package_skill.py", str(skill), str(output))
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            second = run_script("package_skill.py", str(skill), str(output))
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("already exists", second.stdout)
            forced = run_script(
                "package_skill.py", str(skill), str(output), "--force"
            )
            self.assertEqual(forced.returncode, 0, forced.stdout + forced.stderr)

    def test_packager_rejects_output_inside_skill(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skill = Path(temp_dir) / "test-skill"
            write_skill(skill)
            result = run_script("package_skill.py", str(skill), str(skill / "dist"))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("inside the skill", result.stdout)

    def test_sync_is_preview_only_without_apply(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skills = Path(temp_dir) / "skills"
            write_skill(skills / "test-skill")
            output = skills / "README.md"
            preview = run_script("sync_skills_index.py", "--skills-dir", str(skills))
            self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
            self.assertFalse(output.exists())
            self.assertIn("PREVIEW", preview.stdout)
            apply = run_script(
                "sync_skills_index.py", "--skills-dir", str(skills), "--apply"
            )
            self.assertEqual(apply.returncode, 0, apply.stdout + apply.stderr)
            self.assertTrue(output.exists())
            content = output.read_text(encoding="utf-8")
            self.assertIn("test-skill", content)
            self.assertIn("generated-by: skill-creator", content)

    def test_sync_rejects_invalid_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skills = Path(temp_dir) / "skills"
            write_skill(skills / "invalid", name="INVALID_NAME")
            result = run_script("sync_skills_index.py", "--skills-dir", str(skills))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("hyphen-case", result.stdout)

    def test_sync_rejects_duplicate_frontmatter_names(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skills = Path(temp_dir) / "skills"
            write_skill(skills / "alpha", name="duplicate-name")
            write_skill(skills / "beta", name="duplicate-name")
            result = run_script("sync_skills_index.py", "--skills-dir", str(skills))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("duplicate", result.stdout.lower())

    def test_sync_protects_curated_output_without_separate_authorization(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skills = Path(temp_dir) / "skills"
            write_skill(skills / "test-skill")
            output = skills / "README.md"
            curated = (
                "# Curated Registry\n\n"
                "Documentation may quote <!-- generated-by: skill-creator/scripts/"
                "sync_skills_index.py --> without transferring ownership.\n\n"
                "AUDIT JOURNAL MUST SURVIVE\n"
            )
            output.write_text(curated, encoding="utf-8")

            preview = run_script("sync_skills_index.py", "--skills-dir", str(skills))
            self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
            self.assertIn("protected-curated", preview.stdout)
            self.assertEqual(output.read_text(encoding="utf-8"), curated)

            refused = run_script(
                "sync_skills_index.py", "--skills-dir", str(skills), "--apply"
            )
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("replace-curated", refused.stdout)
            self.assertEqual(output.read_text(encoding="utf-8"), curated)

            authorized = run_script(
                "sync_skills_index.py",
                "--skills-dir",
                str(skills),
                "--apply",
                "--replace-curated",
            )
            self.assertEqual(
                authorized.returncode, 0, authorized.stdout + authorized.stderr
            )
            self.assertNotIn("AUDIT JOURNAL", output.read_text(encoding="utf-8"))

    def test_sync_updates_its_own_generated_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skills = Path(temp_dir) / "skills"
            write_skill(skills / "first", name="first")
            first = run_script(
                "sync_skills_index.py", "--skills-dir", str(skills), "--apply"
            )
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            write_skill(skills / "second", name="second")
            second = run_script(
                "sync_skills_index.py", "--skills-dir", str(skills), "--apply"
            )
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertIn("second", (skills / "README.md").read_text(encoding="utf-8"))

    def test_package_fingerprint_changes_with_package_content(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skill = Path(temp_dir) / "test-skill"
            write_skill(skill)
            first = run_script("package_fingerprint.py", str(skill))
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            (skill / "helper.txt").write_text("changed", encoding="utf-8")
            second = run_script("package_fingerprint.py", str(skill))
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertNotEqual(first.stdout, second.stdout)


if __name__ == "__main__":
    unittest.main()
