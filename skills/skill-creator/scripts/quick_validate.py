#!/usr/bin/env python3
"""Quick validation script for skills."""

import sys
import re
import json
import unicodedata
import yaml
from pathlib import Path

ALLOWED_PROPERTIES = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
    "disable-model-invocation",
}
PLACEHOLDER_RE = re.compile(r"\[TODO:|TODO:")
NON_ASCII_RE = re.compile(r"[^\x00-\x7F]")
API_FACING_RE = re.compile(
    r"\b(api|oauth|rest|graphql|endpoint|sdk|webhook|scope|scopes)\b", re.IGNORECASE
)
DOCS_STRATEGY_RE = re.compile(
    r"documentation strategy|authoritative docs|docs fallback|official docs|"
    r"google-workspace-developer|context7|search_workspace_docs|fetch_workspace_docs",
    re.IGNORECASE,
)
MAX_RESOURCE_FILES = 2000
DRIFT_PATTERNS = {
    "classic_pi_home": re.compile(r"~/\.pi/"),
    "jmunch": re.compile(r"\bjMunch\b|\bjmunch_"),
    "web_read": re.compile(r"\bweb_read\b"),
    "context7_legacy": re.compile(r"\bcontext7_"),
}


class UniqueKeySafeLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate mapping keys."""


def _construct_unique_mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            duplicate = key in mapping
        except TypeError as error:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                "found an unhashable mapping key",
                key_node.start_mark,
            ) from error
        if duplicate:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"found duplicate key: {key!r}",
                key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeySafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
)


def load_skill(skill_path):
    """Load a skill directory and parse its frontmatter."""
    skill_path = Path(skill_path)

    skill_md = skill_path / "SKILL.md"
    if not skill_md.exists():
        return None, None, None, ["SKILL.md not found"], []

    try:
        content = skill_md.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        return skill_path, skill_md, None, [f"Cannot read SKILL.md: {error}"], []
    if not content.startswith("---"):
        return skill_path, skill_md, content, ["No YAML frontmatter found"], []

    match = re.match(r"^---\n(.*?)\n---\n?", content, re.DOTALL)
    if not match:
        return skill_path, skill_md, content, ["Invalid frontmatter format"], []

    frontmatter_text = match.group(1)
    errors = []
    warnings = []

    try:
        frontmatter = yaml.load(frontmatter_text, Loader=UniqueKeySafeLoader)
        if not isinstance(frontmatter, dict):
            return (
                skill_path,
                skill_md,
                content,
                ["Frontmatter must be a YAML dictionary"],
                [],
            )
    except yaml.YAMLError as e:
        return skill_path, skill_md, content, [f"Invalid YAML in frontmatter: {e}"], []

    return (
        skill_path,
        skill_md,
        (frontmatter, content[match.end() :], content),
        errors,
        warnings,
    )


def build_validation_report(skill_path):
    """Return validation errors and warnings for a skill."""
    skill_path, skill_md, payload, errors, warnings = load_skill(skill_path)
    if errors:
        return {"errors": errors, "warnings": warnings}

    frontmatter, body, full_content = payload

    unexpected_keys = set(frontmatter.keys()) - ALLOWED_PROPERTIES
    if unexpected_keys:
        warnings.append(
            "Unknown frontmatter key(s) are ignored by Pi and may reduce portability: "
            f"{', '.join(sorted(map(str, unexpected_keys)))}"
        )

    if "name" not in frontmatter:
        errors.append("Missing 'name' in frontmatter")
    if "description" not in frontmatter:
        errors.append("Missing 'description' in frontmatter")

    name = frontmatter.get("name", "")
    if not isinstance(name, str):
        errors.append(f"Name must be a string, got {type(name).__name__}")
        name = ""
    else:
        name = name.strip()
    if not name:
        errors.append("Pi requires 'name' to be a non-empty string")
    else:
        if not re.fullmatch(r"[a-z0-9-]+", name):
            errors.append(
                f"Name '{name}' should be hyphen-case (lowercase letters, digits, and hyphens only)"
            )
        if name.startswith("-") or name.endswith("-") or "--" in name:
            errors.append(
                f"Name '{name}' cannot start/end with hyphen or contain consecutive hyphens"
            )
        if len(name) > 64:
            errors.append(
                f"Name is too long ({len(name)} characters). Maximum is 64 characters."
            )
        if skill_path and skill_path.name != name:
            warnings.append(
                f"Directory name '{skill_path.name}' differs from frontmatter name '{name}'. "
                "Pi allows this, but matching names improve portability."
            )

    description = frontmatter.get("description", "")
    if not isinstance(description, str):
        errors.append(f"Description must be a string, got {type(description).__name__}")
        description = ""
    else:
        if any(
            not (0x20 <= ord(ch) <= 0x7E or unicodedata.category(ch).startswith("L"))
            for ch in description
        ):
            errors.append("Project gate: description contains disallowed characters")
        description = description.strip()
    if not description:
        errors.append("Pi requires 'description' to be a non-empty string")
    else:
        if "<" in description or ">" in description:
            errors.append("Project gate: description cannot contain angle brackets (< or >)")
        if len(description) > 1024:
            errors.append(
                f"Description is too long ({len(description)} characters). Maximum is 1024 characters."
            )
        if len(description) < 220 or 420 < len(description) <= 1024:
            warnings.append(
                f"Description length ({len(description)}) is outside the recommended 220-420 characters"
            )
        if "not for" not in description.lower():
            warnings.append("Description should include a 'Not for' non-trigger")
        if PLACEHOLDER_RE.search(description):
            errors.append("Description still contains TODO placeholder text")

    if PLACEHOLDER_RE.search(body):
        errors.append("Project gate: SKILL.md still contains TODO placeholder text")

    if not re.search(r"^##\s+When to Activate", body, re.MULTILINE):
        errors.append("Project gate: missing '## When to Activate' section")

    compatibility = frontmatter.get("compatibility")
    if compatibility is not None and (
        not isinstance(compatibility, str) or not 1 <= len(compatibility.strip()) <= 500
    ):
        errors.append("Pi compatibility must be a non-empty string of at most 500 characters")

    metadata = frontmatter.get("metadata")
    if metadata is not None and (
        not isinstance(metadata, dict)
        or any(not isinstance(key, str) or not isinstance(value, str) for key, value in metadata.items())
    ):
        errors.append("Agent Skills metadata must map strings to strings")

    allowed_tools = frontmatter.get("allowed-tools")
    if allowed_tools is not None and not isinstance(allowed_tools, str):
        errors.append("Pi allowed-tools must be a space-delimited string")

    disable_invocation = frontmatter.get("disable-model-invocation")
    if disable_invocation is not None and not isinstance(disable_invocation, bool):
        errors.append("Pi disable-model-invocation must be a boolean")

    license_value = frontmatter.get("license")
    if license_value is not None and not isinstance(license_value, str):
        errors.append("Agent Skills license must be a string")

    drift_counts = {
        label: len(pattern.findall(full_content))
        for label, pattern in DRIFT_PATTERNS.items()
    }
    if any(drift_counts.values()):
        warnings.append(
            "Classic-Pi drift: "
            + ", ".join(f"{label}={count}" for label, count in drift_counts.items() if count)
        )

    line_count = len(full_content.splitlines())
    if line_count > 500:
        warnings.append(
            f"Agent Skills recommends SKILL.md under 500 lines; found {line_count}."
        )

    non_ascii_lines = []
    for index, line in enumerate(full_content.splitlines(), start=1):
        if NON_ASCII_RE.search(line):
            non_ascii_lines.append(index)
    if non_ascii_lines:
        warnings.append(
            f"SKILL.md contains non-ASCII text on line(s): {', '.join(map(str, non_ascii_lines[:5]))}"
        )

    resource_files = []
    for file_path in skill_path.rglob("*"):
        if file_path.is_symlink():
            errors.append(
                f"Security gate: symlinks are not allowed in skill packages: "
                f"{file_path.relative_to(skill_path)}"
            )
            continue
        if not file_path.is_file():
            continue
        if file_path.name == "SKILL.md" or "__pycache__" in file_path.parts:
            continue
        resource_files.append(file_path)
        if len(resource_files) > MAX_RESOURCE_FILES:
            errors.append(
                f"Security gate: package exceeds {MAX_RESOURCE_FILES} resource files"
            )
            break

    orphaned = []
    for file_path in resource_files:
        relative_path = file_path.relative_to(skill_path).as_posix()
        if relative_path not in full_content:
            orphaned.append(relative_path)
    if orphaned:
        warnings.append(
            "Bundled files not referenced in SKILL.md: " + ", ".join(sorted(orphaned))
        )

    if API_FACING_RE.search(full_content) and not DOCS_STRATEGY_RE.search(full_content):
        warnings.append(
            "API-facing skills should include a '## Documentation Strategy' section"
        )

    return {"errors": errors, "warnings": warnings}


def validate_skill(skill_path):
    """Return a validation result compatible with existing callers."""
    report = build_validation_report(skill_path)
    if report["errors"]:
        return False, report["errors"][0]

    warning_count = len(report["warnings"])
    if warning_count:
        return True, f"Skill is valid with {warning_count} warning(s)"

    return True, "Skill is valid!"


def print_report(report):
    """Print a human-readable validation report."""
    if report["errors"]:
        print("Errors:")
        for issue in report["errors"]:
            print(f"- {issue}")
    if report["warnings"]:
        print("Warnings:")
        for issue in report["warnings"]:
            print(f"- {issue}")


if __name__ == "__main__":
    args = sys.argv[1:]
    json_output = "--json" in args
    if json_output:
        args.remove("--json")
    if len(args) != 1:
        print("Usage: python quick_validate.py [--json] <skill_directory>")
        sys.exit(1)

    report = build_validation_report(args[0])
    if report["errors"]:
        valid, message = False, report["errors"][0]
    elif report["warnings"]:
        valid, message = True, f"Skill is valid with {len(report['warnings'])} warning(s)"
    else:
        valid, message = True, "Skill is valid!"
    if json_output:
        print(json.dumps({"valid": valid, "message": message, **report}))
    else:
        print_report(report)
        print(message)
    sys.exit(0 if valid else 1)
