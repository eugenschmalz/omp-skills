# Changelog

All notable changes to this repository are documented in this file.

## [0.2.0] - 2026-12-26

### Added
- **Auto-discovering CI (`scripts/ci_check.py`):** stdlib-only runner wired into `.github/workflows/test.yml` that automatically discovers `skills/*/tests`, validates every `skills/*` via `quick_validate.py --json`, and enforces zero-bytecode/symlink/env hygiene and redacted privacy gates.
- **Batch 2 (11 portable OMP/Pi skills, 17 total):**
  - `skills/auto-reflection/`, `skills/gherkin/`, `skills/git-commit-message/`, `skills/github-pr-workflow/`, `skills/independent-work-review/`, `skills/issue-acceptance/`, `skills/issue-authoring/` (`scripts/create-issue.sh`), `skills/oss-production-release/`, `skills/project-evolution-advisor/`, `skills/todo-planning/`, `skills/verification-rule/`.

## [0.1.0] - 2026-12-26

### Added
- **Pilot Batch 1 (6 portable OMP/Pi skills):**
  - `skills/skill-creator/`: skill scaffolding, structural validator (`quick_validate.py`), fingerprinting, packaging, and 20 stdlib unit tests.
  - `skills/skill-auditor/`: read-only preflight (`scout_audit.py` with degraded fallback), 4-dimension audit framework, and 6 stdlib unit tests.
  - `skills/architecture-spine/`: repository architecture scout (`scout_spine.py`), boundary/ADR guidance, and 6 stdlib unit tests.
  - `skills/karpathy-guidelines/`: surgical coding workflow and targeted verification.
  - `skills/spec-kernel/`: compact 4-part implementation mini-spec contract.
  - `skills/git-context-manager/`: read-only Git context inspection (`git://` URIs + bounded CLI fallback).
- **CI & Trust Pack:** GitHub Actions workflow (`.github/workflows/test.yml`) running all 32 `unittest` tests on Python 3.12 (`PyYAML` for `skill-creator`), `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md`, and issue templates.
