---
name: skill-opensource
description: "Use to de-personalize or sanitize a skill for open source or public sharing: strip personal data, session history, user quotes, paths, and .git on a staging copy and zip it without editing the original. Not for plain skill validation/packaging (skill-creator) or full-repo OSS release (oss-production-release)."
---

# Skill de-personalization (open-source prep)

HARD GATE: work happens ONLY on a staging copy in a dedicated per-run scratch directory; the original skill directory is NEVER edited. Grep-clean is not clean - every shipped file is READ FULLY before packaging.

Set `SKILL_ROOT` to the canonical installed directory containing this `SKILL.md`, resolving any installation symlink. Resolve bundled scripts from that directory. Run the bundled scanner as `sh "$SKILL_ROOT/scripts/scan-personal.sh"`.

Staging holds pre-sanitization personal data, so it never goes in shared temp (`/tmp` or a bare `TMPDIR`): create a dedicated per-run private scratch directory (for example under user-owned state storage or an optional scratch-manager helper), stage only there, and remove it on success **and on every failure path** (trap/finally around the whole pipeline). Save redacted evidence before cleanup; never leave a staging copy behind after a failed run.

## When to Activate

Use this skill when asked to de-personalize a skill, prepare it for open source or sharing (strip personal data, session history, user quotes, and .git), or package a sanitized skill copy as a zip. It runs a staging-copy pipeline -- exclude personal files, read everything fully, marker scan, genericize, verify, package -- and never edits the original skill.

Do not use it for ordinary packaging/validation without de-personalization (that is `skill-creator`); the two are sequential, not competing: sanitize here first, then validate/package there.

## Workflow (in order)

0. **Inventory.** List every file in the source skill, including dotfiles (`find`, hidden on). Classify: publishable vs personal-infrastructure.
1. **Stage.** Copy into the managed-scratch run dir (`<run-dir>/stage/<name>/`). EXCLUDE from the copy:
   - `.git/` - commit history carries author identity;
   - personal books and private content: quote books (QUOTES.md), REF books, correspondence, anything with the user's verbatim words or profanity;
   - `__pycache__/`, `*.pyc`, `.env*`, credentials, tokens.
   Rule: a file that exists only because of personal sessions (books, caches, logs, mirrors) does not ship.
2. **Read every remaining file fully** before editing a single line. Grep hits alone are not sanitization.
3. **Marker battery.** Run `sh "$SKILL_ROOT/scripts/scan-personal.sh" <staging-dir>` to report hard and soft matches as JSON. Per-run person markers are **mandatory**: before scanning, the operator must supply the specific person's names/emails (and other identifying strings) as an extra regex second argument or via `PERSONAL_MARKERS`, for example `'example-user|sample-project|name@example.invalid'`; if no per-run markers are supplied, stop and ask — the built-in battery alone will miss them. Fix each hit or justify it as a false positive in the report. Redact hit text in any shared report: the scanner prints up to 200 chars of matched line text, so report file/line/count and the pattern class only, never raw hit text outside the managed run dir.
4. **Genericize (text level):**
   - Drop personal attributions and dates; keep the rules they introduced.
   - Remove project names, user quotes, and session artifacts from history. Keep the `Current state` and `Session mistakes` headings with a neutral status line or "None yet."
   - Replace machine-specific paths with paths resolved from the installed skill root. Retain generic path references only where they explain installation or behavior.
   - Personal skill/tool/project names in examples -> generic class names ("home-infra skills, work trackers").
   - Personal measured data embedded in scripts/templates (skeleton values, hardware norms, compression ratios) -> `None`/placeholder; verify the script still runs.
   - Project jargon terms (own abbreviations, internal system names) -> rename to neutral equivalents, keep formulas/logic intact.
   - Remove assumptions about local mirrors, tools, or skills. Describe them as optional if they still help.
5. **Verify.** `bash -n` every `.sh`; `python3 -m py_compile` every `.py` by default. Smoke-running changed scripts is approval-gated: only after the full-read step, only fully read sanitized scripts, only with explicit approval for that run, with bounded output on tiny synthetic input (removed after); never smoke-run unread or unsanitized code, and never publish or package real private material. Re-run the battery on the staging copy; each remaining hit is justified or fixed.
6. **Package.** From the staging parent: `zip -r <archive>.zip <names...> -x '*__pycache__*'`. Verify `unzip -l` matches the staging tree exactly - no excluded file slipped in.
7. **Report.** Per skill: what was stripped, what was kept and why, battery exit status and false-positive count, archive path. Hit text is redacted (file/line/count only). Clean the dedicated per-run scratch directory after packaging and report evidence are saved -- including after any failure above; a failed run leaves no staging residue.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Battery clean, personal content still ships | grep is necessary, not sufficient | Full read of every file (step 2) is the gate, not the scan |
| Sanitized copy broken | Edits touched script logic | py_compile / bash -n / smoke-run every changed script |
| Session mistakes section deleted | Over-stripping | Keep the header with "None yet." - other skills reference it |
| Measured data left in demo scripts | Numbers look generic | Embedded values in skeletons/norms are personal until proven generic; placeholder them |
| Excluded file in the zip | Zip built from the wrong tree or a stale archive | Zip only from staging; diff `unzip -l` against the staging listing |
| Documented command fails after moving the skill | The command uses a fixed installation path | Resolve the script from the installed skill root |
| False-positive flood drowns real hits | Bare short patterns ("omp", "pass", "token") | Battery uses anchored/compound patterns; triage soft hits, fix hard hits |
| Pre-sanitization staging left behind after a failure | Cleanup only on the success path | Trap/finally around the pipeline; remove the dedicated run dir on failure too; verify it is absent before yielding |
| Raw personal hit text in a shared report | Scanner prints up to 200 chars of matched line | Redact: report file/line/count only; full scan output stays in the managed run dir |

## Current state

The scanner is read-only. It requires a compatible `grep` (with recursive search and file exclusions) and Python 3. A scan is a screening aid, not a substitute for reading every shipped file.

## Scripts

| Script | Purpose |
|---|---|
| `sh "$SKILL_ROOT/scripts/scan-personal.sh" <dir> [extra-regex]` | Read-only marker scan. Writes JSON with `ok`, `dir`, `hard`, and `soft` on success. Pass extra patterns as the second argument or via `PERSONAL_MARKERS`. |
| `scripts/export_skill.py stage <src> --staging-dir <dir>` | Copy a skill to staging, excluding caches, environment files, Git metadata and symlinks. |
| `scripts/export_skill.py verify <staging-dir> --personal-markers <regex> [--validator PATH]` | Scan with redacted results, check syntax and validate the staged skill. |
| `scripts/export_skill.py pack <staging-dir> --out <zip> --personal-markers <regex> [--src PATH] [--validator PATH] [--force]` | Verify and create a deterministic archive outside the staging and source directories. |
| `scripts/export_skill.py batch-stage <src...> --staging-root <dir>` | Stage multiple skills into a scratch root with `.batch-manifest.json` without editing sources. |
| `scripts/export_skill.py batch-verify --staging-root <dir> --personal-markers <regex> [--validator PATH]` | Verify all staged skills and emit one redacted JSON summary. |
| `scripts/export_skill.py batch-sync --staging-root <dir> --personal-markers <regex> --dist-dir <dir> --repo-skills-dir <dir> --confirm-full-read [--dry-run] [--force]` | After mandatory full-read, atomically verify, pack `.zip` archives, sync clean copies, and emit deterministic README rows. |
| `tests/test_export_skill.py` | Isolated tests for single-skill and batch staging, redaction, verification, packaging and sync. |

## Session mistakes

None yet.

Self-check before yielding: every file read fully; battery re-run clean or hits justified; changed scripts compile and smoke-run; zip listing matches staging; report names what was stripped and what was kept.
