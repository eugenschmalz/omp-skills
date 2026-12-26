#!/usr/bin/env python3
"""
Skill Initializer - Creates a new skill from template

Usage:
    init_skill.py <skill-name> --path <path>

Examples:
    init_skill.py my-new-skill --path .pi/skills
    init_skill.py my-api-helper --path .pi/skills --with-examples
    init_skill.py custom-skill --path /custom/location
"""

import argparse
import re
import shutil
import tempfile
from pathlib import Path


NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


SKILL_TEMPLATE = """---
name: {skill_name}
description: "[TODO: Explain what this skill does and when to use it in 1-2 sentences. Avoid raw angle brackets.]"
---

# {skill_title}

## When to Activate

- [TODO: Trigger phrase or task pattern]
- [TODO: Second trigger]
- [TODO: Third trigger if needed]

## Documentation Strategy

- [TODO: Name the first-choice docs/reference source for ambiguous tasks.]
- [TODO: If external docs are not needed, say that explicitly.]

## Lifecycle and Resource Posture

- [TODO: State when this skill should not activate or should remain deferred.]
- [TODO: If it controls tooling, a service, watcher, index, or extension, separate prompt, startup, idle, storage, and maintenance costs; otherwise state that it has no persistent runtime resources.]
- [TODO: Define a measurable reactivation trigger for deferred capabilities, or state why none applies.]

---

## Instruction Compatibility and Clarification Gate

Before execution:
- Identify applicable runtime instructions and host-project rule files.
- Treat higher-priority safety, scope, Git, network, and approval rules as constraints on this skill.
- If simultaneous compliance is impossible or requirements remain materially ambiguous, stop, describe the concrete conflict or unknown, and ask the user.
- Never modify governing rule files merely to make this skill executable.

---

## Core Workflow

1. **Preflight / Discovery:**
   - [TODO: Inspect inputs, tools, and environment in read-only mode.]
2. **Deterministic Execution:**
   - [TODO: Run authorized commands non-interactively using flags or input files supported by the active environment.]
3. **Verification & Diff Hygiene:**
   - [TODO: Validate observable results with tests or compiler checks.]

---

## Safety Rules and Guardrails

- [TODO: Follow governing rules for destructive actions; user confirmation cannot override a higher-priority prohibition.]
- [TODO: Never expose secrets, credentials, or private keys.]
- [TODO: Keep all reads and writes inside the explicitly approved scope.]
- [TODO: Apply 'Verify Before Mutate' rule for code edits.]
- **Failure Mode Protocol:** If a command fails twice with the same error, STOP, output diagnostic tri-tuple (command, stderr, hypothesis), and ask for guidance.

---

## Resources

{resource_entries}

Delete this section when the skill has no bundled resources. Delete unused files or directories so the skill has no orphan resources.
"""

EXAMPLE_SCRIPT = '''#!/usr/bin/env python3
"""
Example helper script for {skill_name}

This is a placeholder script that can be executed directly.
Replace with actual implementation or delete if not needed.

Example real scripts from other skills:
- pdf/scripts/fill_fillable_fields.py - Fills PDF form fields
- pdf/scripts/convert_pdf_to_images.py - Converts PDF pages to images
"""

def main():
    print("This is an example script for {skill_name}")
    # TODO: Add actual script logic here
    # This could be data processing, file conversion, API calls, etc.

if __name__ == "__main__":
    main()
'''

EXAMPLE_REFERENCE = """# Reference Documentation for {skill_title}

This is a placeholder for detailed reference documentation.
Replace with actual reference content or delete if not needed.

Example real reference docs from other skills:
- product-management/references/communication.md - Comprehensive guide for status updates
- product-management/references/context_building.md - Deep-dive on gathering context
- bigquery/references/ - API references and query examples

## When Reference Docs Are Useful

Reference docs are ideal for:
- Comprehensive API documentation
- Detailed workflow guides
- Complex multi-step processes
- Information too lengthy for main SKILL.md
- Content that's only needed for specific use cases

## Structure Suggestions

### API Reference Example
- Overview
- Authentication
- Endpoints with examples
- Error codes
- Rate limits

### Workflow Guide Example
- Prerequisites
- Step-by-step instructions
- Common patterns
- Troubleshooting
- Best practices
"""

EXAMPLE_ASSET = """# Example Asset File

This placeholder represents where asset files would be stored.
Replace with actual asset files (templates, images, fonts, etc.) or delete if not needed.

Asset files are NOT intended to be loaded into context, but rather used within
the output the agent produces.

Example asset files from other skills:
- Brand guidelines: logo.png, slides_template.pptx
- Frontend builder: hello-world/ directory with HTML/React boilerplate
- Typography: custom-font.ttf, font-family.woff2
- Data: sample_data.csv, test_dataset.json

## Common Asset Types

- Templates: .pptx, .docx, boilerplate directories
- Images: .png, .jpg, .svg, .gif
- Fonts: .ttf, .otf, .woff, .woff2
- Boilerplate code: Project directories, starter files
- Icons: .ico, .svg
- Data files: .csv, .json, .xml, .yaml

Note: This is a text placeholder. Actual assets can be any file type.
"""


def title_case_skill_name(skill_name):
    """Convert hyphenated skill name to Title Case for display."""
    return " ".join(word.capitalize() for word in skill_name.split("-"))


def init_skill(skill_name, path, *, dry_run=False, with_examples=False):
    """Atomically initialize one minimal skill, optionally with example resources."""
    if not NAME_RE.fullmatch(skill_name) or len(skill_name) > 64:
        print(
            "[ERROR] Skill name must be 1-64 chars, lowercase letters/digits/hyphens, "
            "with no leading, trailing, or consecutive hyphens."
        )
        return None

    parent = Path(path).expanduser().resolve()
    skill_dir = parent / skill_name
    if skill_dir.exists():
        print(f"[ERROR] Skill directory already exists: {skill_dir}")
        return None
    if parent.exists() and not parent.is_dir():
        print(f"[ERROR] Parent path is not a directory: {parent}")
        return None

    print(f"[INFO] Target skill directory: {skill_dir}")
    if dry_run:
        print("[DRY RUN] No directories or files were created")
        return skill_dir

    staging_dir = None
    try:
        parent.mkdir(parents=True, exist_ok=True)
        staging_dir = Path(tempfile.mkdtemp(prefix=f".{skill_name}-", dir=parent))
        skill_title = title_case_skill_name(skill_name)
        resource_entries = "- [TODO: List each exact bundled file, or remove this section.]"
        if with_examples:
            resource_entries = "\n".join(
                (
                    "- `scripts/example.py` - [TODO: Replace or delete.]",
                    "- `references/api_reference.md` - [TODO: Replace or delete.]",
                    "- `assets/example_asset.txt` - [TODO: Replace or delete.]",
                )
            )
        (staging_dir / "SKILL.md").write_text(
            SKILL_TEMPLATE.format(
                skill_name=skill_name,
                skill_title=skill_title,
                resource_entries=resource_entries,
            ),
            encoding="utf-8",
        )

        if with_examples:
            scripts_dir = staging_dir / "scripts"
            scripts_dir.mkdir()
            example_script = scripts_dir / "example.py"
            example_script.write_text(
                EXAMPLE_SCRIPT.format(skill_name=skill_name), encoding="utf-8"
            )
            example_script.chmod(0o755)

            references_dir = staging_dir / "references"
            references_dir.mkdir()
            (references_dir / "api_reference.md").write_text(
                EXAMPLE_REFERENCE.format(skill_title=skill_title), encoding="utf-8"
            )

            assets_dir = staging_dir / "assets"
            assets_dir.mkdir()
            (assets_dir / "example_asset.txt").write_text(
                EXAMPLE_ASSET, encoding="utf-8"
            )

        if skill_dir.exists():
            raise FileExistsError(f"target appeared during initialization: {skill_dir}")
        staging_dir.replace(skill_dir)
        staging_dir = None
    except OSError as error:
        print(f"[ERROR] Skill initialization failed: {error}")
        return None
    finally:
        if staging_dir is not None:
            shutil.rmtree(staging_dir, ignore_errors=True)

    mode = "with example resources" if with_examples else "as a minimal package"
    print(f"[OK] Skill '{skill_name}' initialized atomically {mode} at {skill_dir}")
    print("Next steps:")
    print("1. Replace every TODO in SKILL.md")
    if with_examples:
        print("2. Customize or delete placeholder resources")
    else:
        print("2. Add bundled resources only when they improve reliability")
    print("3. Validate, audit, and verify the final package")
    return skill_dir


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_name", help="Portable hyphen-case skill name")
    parser.add_argument("--path", required=True, help="Explicit parent directory")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing")
    parser.add_argument(
        "--with-examples",
        action="store_true",
        help="Opt in to placeholder scripts, references, and assets",
    )
    return parser


def main():
    args = build_parser().parse_args()
    result = init_skill(
        args.skill_name,
        args.path,
        dry_run=args.dry_run,
        with_examples=args.with_examples,
    )
    return 0 if result is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
