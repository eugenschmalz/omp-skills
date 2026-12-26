# Changelog

All notable changes to this repository are documented in this file.

## [0.4.0] - 2026-12-26

### Added
- **Batch 3B (12 portable English-only OMP/Pi skills, 38 total, 233 stdlib unit tests across 14 suites):**
  - `skills/grill-me-curator/` (`scripts/grill_memory.py`, 66 unit tests)
  - `skills/pi-package-auditor/` (`scripts/validate_audit_report.py`, `scripts/verify_and_extract_npm_pack.py`, 42 unit tests)
  - `skills/evidence-based-research/` (`scripts/research.py`, 36 unit tests)
  - `skills/autodrawio-v2/` (5 C4 `.drawio` Python scripts, `LICENSE.drawio`, 9 unit tests)
  - `skills/code-guard/` (`scripts/guard.py`, 7 unit tests with graceful analyzer skips)
  - `skills/distill/` (`scripts/check.sh`, 7 unit tests)
  - `skills/web-research-protocol/` (`scripts/scout-research-state.py`, health probes, 4 unit tests)
  - `skills/summarize-media/` (`scripts/fetch-transcript.py`, `scripts/scout-video.sh`, 3 unit tests)
  - `skills/architect-partner/`, `skills/architect-calculator/` (split cleanly from nested layout; optional `openpyxl`), `skills/llm-docs/` (Linux prerequisites documented), `skills/data-architect/`.

## [0.3.0] - 2026-12-26

### Added
- **Batch 3A (9 portable OMP/Pi skills, 26 total, 59 stdlib unit tests across 6 suites):**
  - `skills/skill-opensource/` (`scripts/export_skill.py`, `scripts/scan-personal.sh`, 12 unit tests)
  - `skills/session-handoff/` (`scripts/validate_handoff.py`, 8 unit tests)
  - `skills/mcp-server-onboarding/` (`scripts/scout_mcp_config.py`, 7 unit tests)
  - `skills/code-craftsman/`, `skills/create-new-skill/`, `skills/deep-technical-research/`, `skills/final-review/`, `skills/greenfield-project-bootstrap/`, `skills/grill-me/`.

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
