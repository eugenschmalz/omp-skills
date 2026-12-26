---
name: skill-creator
description: "Use to edit, update, or modernize an existing OMP/Pi skill, turn a proven repeatable workflow into a skill, or structurally validate (quick_validate), package (.skill), or explicitly sync a skill index. Not for zero-history research-led creation (create-new-skill), diagnostic audits (skill-auditor), or personal-data sanitization (skill-opensource)."
license: Complete terms in LICENSE.txt
compatibility: Requires Python 3 and PyYAML. Index synchronization is preview-only unless explicitly applied.
---

# Skill Creator

Create skills that are safe, concise, Pi-compatible, and ready for project adoption.

## When to Activate

- The user wants to create a new skill.
- The user wants to update, improve, or modernize an existing skill.
- The user asks how to teach Pi a reusable workflow.
- A repeated workflow should be formalized as a skill.
- A skill needs quick structural validation or packaging.

## Documentation Strategy

Use the active OMP/Pi installation's skill specification (`docs/skills.md`) as the authoritative source of truth for skill behavior, and `docs/usage.md` for context-file discovery. If local installation docs are unavailable, locate current official documentation and report the fallback rather than guessing.

Core requirements:
- `SKILL.md` must exist and start with YAML frontmatter.
- `name` and `description` are required.
- `name` must use lowercase letters, numbers, and hyphens; max 64 chars; no leading, trailing, or consecutive hyphens.
- `description` must be specific and no longer than 1024 chars.
- Project-enabled skills belong in `.pi/skills/`, preferably as `.pi/skills/<skill-name>/SKILL.md`.
- Use relative paths for bundled scripts, references, and assets.
- Treat unknown frontmatter fields, folder/name differences, and the 500-line recommendation according to current Pi behavior; distinguish Pi errors from local quality gates.

## Instruction Compatibility Gate

Before creating or changing a skill:
1. Identify applicable runtime instructions and host `AGENTS.override.md`, `AGENTS.md`, or `CLAUDE.md` files.
2. Check the proposed workflow against safety, scope, Git, network, authentication, and approval rules.
3. If simultaneous compliance is impossible, stop and report the exact conflict. Never weaken or edit governing rules merely to enable the skill.
4. Keep domain-specific skills inside their approved host project.

## Lifecycle and Resource Posture

This skill is on-demand and launches no persistent service, watcher, index, or network client. Its helper scripts write only to explicit targets after preview or validation gates. Retain it as development tooling while skills are created or maintained; reevaluate it when Pi's skill format, host approval model, or registry ownership changes.

When designing another skill, do not confuse runtime cost with development-tooling value. Evaluate prompt/discovery, startup, idle process, storage/index, maintenance, and operator-friction costs separately. For deferred or disabled capabilities, record a measurable reactivation trigger rather than deleting useful lifecycle tooling by default.

## Authoring Craft

Write skill instructions for predictable execution rather than reference prose:
- **Trigger-first `description` (WHEN + compact WHAT):** `description` is the live router text in the system prompt. Lead with concrete situations and domain leading words that answer when to reach for the skill, followed by compact scope per Pi docs. Keep one trigger per distinct branch instead of synonym padding, avoid router-only wrapper skills, and fix observed trigger misses by adding the missing situation terms.
- **Exhaustive completion criteria:** End each workflow step on a checkable, exhaustive condition (for example, "every modified file passes validation with zero errors", not "validate changes") so execution does not stop early. Sharpen a fuzzy exit condition before splitting a step.
- **Observable outputs and the no-op test:** Frame load-bearing rules as ordered procedures that produce a checkable artifact (decision line, checklist field, or command result). Delete `no-op` sentences that merely restate default agent behavior without changing decisions or outputs.
- **Co-located hierarchy and anti-sprawl:** Order `SKILL.md` as executable steps > on-demand in-skill facts > linked `references/` files (always using paths relative to the skill root). Keep a rule, its definition, and its caveats co-located; push detail into `references/` only when `SKILL.md` bloats.
- **Single source of truth and sediment pruning:** Keep one authoritative place per rule inside the package. When updating a skill, delete superseded layers (`sediment`) instead of stacking corrective notes.
- **Explicit operational escape valves:** Where an operational workflow rule has legitimate exceptions, state the narrow exception condition and require naming that condition tag in the output when used (no tag = no exception). Never attach escape valves to higher-priority runtime, security, secret, or host-approval boundaries.
- **Top-and-tail load-bearing gates:** State the primary scope and safety gate at the start of the workflow and echo it as a pre-yield self-check at the end so long runs do not drop it.
- **Verify-at-use dated catalogs:** Mark any bundled list of fluctuating tools, models, endpoints, libraries, or format capabilities as dated defaults whose currency must be verified at use time.

## Workflow

Resolve `[skill-root]` to the verified absolute directory containing this `SKILL.md` before running commands. Never assume the process working directory is the skill directory, and never execute the literal placeholder.

### 1. Plan

Before writing files, decide:
- blast radius and canonical placement: apply the repo-vanish test ("if this repository vanished, would the skill still mean anything?"). Keep repo-bound workflows in project `.pi/skills/<skill-name>/` by default; expose a skill through global `~/.omp/agent/skills/` links only when shared availability and its consequences are intended and authorized;
- canonical target vs. symlink path: before editing an existing skill, resolve `realpath` across project `.pi/skills/` and active global skill roots. Distinguish editing a project-isolated package from mutating a globally shared canonical package (including one reached via a symlink), and confirm the shared blast radius is authorized;
- activation triggers and explicit non-triggers for `## When to Activate`;
- safety rules for writes, deletes, auth, and secrets;
- whether the skill needs scripts, references, or assets;
- whether it is API-facing and needs an authoritative documentation fallback;
- which lifecycle phases need it: bootstrap, implementation, debugging, maintenance, migration, or scaling;
- whether it controls persistent tooling and, if so, the independent prompt, startup, idle, storage/index, maintenance, and operator-friction costs;
- whether adoption state is `retain-active`, `retain-disabled/fail-closed`, `defer-nondiscoverable`, or `reject`, including measurable reactivation triggers for deferred capabilities.

### 2. Initialize

Preview, then create a minimal starter package with `scripts/init_skill.py`:

```bash
python3 "[skill-root]/scripts/init_skill.py" my-new-skill --path .pi/skills/ --dry-run
python3 "[skill-root]/scripts/init_skill.py" my-new-skill --path .pi/skills/
```

The default creates only `SKILL.md`. Opt in to placeholder resources only when they are useful:

```bash
python3 "[skill-root]/scripts/init_skill.py" my-new-skill --path .pi/skills/ --with-examples
```

The initializer writes through a temporary sibling and adopts the completed directory atomically. Delete unused resources before adoption.

### 3. Implement

Edit `SKILL.md` and bundled resources.

Read references only when needed:
- `references/best_practices.md` - skill design principles and structure.
- `references/quality-gate-checklist.md` - audit checklist before adoption.
- `references/workflows.md` - sequential and conditional workflow patterns.
- `references/output-patterns.md` - output templates and example patterns.

Keep the package concise and mention every bundled file that remains.

When the skill bundles `scripts/`, separate read-only scouts from mutating actions:
- **Scouts (read-only probes) first:** Keep discovery and health scripts strictly non-mutating (`scout-` prefix or read-only mode) and emit structured stdout (such as JSON via `jq -n` or `json.dumps`). Avoid `set -e` where partial probes must report degraded state; populate every expected field or emit explicit `null`/unavailable markers with no silent omissions. Use only actually available and permitted tools, and define a native fallback when optional or specialized tools are absent.
- **Actions (mutating scripts) second:** Provide `--dry-run` or a read-only preview equivalent. Plan `backup -> mutate -> verify -> rollback on failure` for the worker's authorized target edits only. Before rollback, check for intervening changes; preserve unrelated or concurrent work and stop if a safe selective rollback is not possible. Never use destructive Git commands or auto-restart services or harnesses; any restart requires separate authorization.
- **Behavioral verification:** For newly authored or already-audited scripts, syntax checks (`bash -n`, `python3 -m py_compile`) are necessary but insufficient when safe behavioral checks are permitted: exercise `--dry-run`, degraded/missing-tool fallback, and scoped rollback on synthetic fixtures inside managed scratch. Keep unaudited imported scripts strictly non-executed per `### 5. Audit`.

### 4. Quick Validate

Use `scripts/quick_validate.py` for structural and local quality validation:

```bash
python3 "[skill-root]/scripts/quick_validate.py" .pi/skills/my-new-skill/
```

Fix errors before enabling or packaging. Review warnings manually; warnings may represent portability or project-quality recommendations rather than Pi-invalid structure.

### 5. Audit

Before enabling an external or imported skill, audit it for:
- conflicts with active runtime instructions and host-project rule files;
- unsafe commands, side effects, symlinks, special files, or scope escapes;
- hardcoded secrets;
- missing or vague activation triggers and non-triggers;
- false minimalism that ignores debugging, maintenance, migration, or scaling value;
- conflated prompt/startup/idle/storage/maintenance/operator costs;
- deferred capabilities without measurable reactivation triggers;
- stale paths or undeclared harness assumptions;
- orphaned bundled files;
- missing documentation strategy for API-facing skills.

Do not execute scripts from unaudited imported skills. Read them first, explain risk if any, and ask before running anything that mutates files or environment. After a full-package audit, record a deterministic fingerprint with `scripts/package_fingerprint.py`; treat the audit as stale when the fingerprint changes.

```bash
python3 "[skill-root]/scripts/package_fingerprint.py" .pi/skills/my-new-skill/
```

### 6. Package

Use `scripts/package_skill.py` only after validation. Preview before writing:

```bash
python3 "[skill-root]/scripts/package_skill.py" .pi/skills/my-new-skill/ ./dist --dry-run
python3 "[skill-root]/scripts/package_skill.py" .pi/skills/my-new-skill/ ./dist
```

The packager rejects symlinks, special files, hidden/secret-like files, oversized packages, output inside the source, and implicit overwrite. Use `--force` only after explicit overwrite authorization. Successful archives are written atomically and integrity-checked.

### 7. Synchronize Local Skills Index

Index synchronization is optional and preview-only by default. Inspect the exact targets, then apply only when the user or governing project rules authorize those writes:

```bash
python3 "[skill-root]/scripts/sync_skills_index.py" --skills-dir .pi/skills/
python3 "[skill-root]/scripts/sync_skills_index.py" --skills-dir .pi/skills/ --apply
```

Use `--output` or repeat `--additional-output` only for explicit approved paths. Generated indexes carry an ownership marker and can be updated normally. Existing non-generated files are treated as curated and protected; prefer a separate generated-only output. Use `--replace-curated` with `--apply` only after exact authorization to intentionally replace the entire curated file. The script never infers sibling projects or personal vaults.

## Bundled Files

- `scripts/init_skill.py` - initializes a Pi skill directory from a template.
- `scripts/quick_validate.py` - validates frontmatter, triggers, length, references, and docs strategy hints.
- `scripts/package_skill.py` - validates and creates a `.skill` archive.
- `scripts/package_fingerprint.py` - computes a deterministic full-package audit fingerprint over safe package files.
- `scripts/sync_skills_index.py` - previews or atomically updates explicit local skills indexes while protecting curated outputs.
- `references/best_practices.md` - design principles and anatomy.
- `references/quality-gate-checklist.md` - security, structure, and deep-audit checklist.
- `references/workflows.md` - workflow design patterns.
- `references/output-patterns.md` - output format patterns.
- `tests/test_skill_creator.py` - isolated regression tests for validation, initialization, packaging, fingerprinting, and index synchronization.
- `LICENSE.txt` - Apache 2.0 license text.

## Best Practices Summary

- Keep `SKILL.md` under 500 lines.
- Prefer English for portable skill instructions unless local-language examples are necessary.
- Use clear activation triggers and non-triggers.
- Preserve useful lifecycle tooling when its real costs are low; defer it with explicit reactivation triggers when activation is premature.
- Reference every bundled file by exact relative path.
- Prefer `python3`, `npx`, and `docker compose` over outdated command forms.
- Require confirmation or dry-run for destructive operations.
- For API-facing skills, document the first-choice authoritative docs source.
