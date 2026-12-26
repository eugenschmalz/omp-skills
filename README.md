# omp-skills

Portable, de-personalized skills for **OMP (Oh My Pi)** and **Pi-compatible coding agents**. Bundled scripts and tests target **Python 3.12+** (`PyYAML` is required for `skill-creator/scripts/quick_validate.py`; `skill-auditor` and `architecture-spine` use stdlib only).

## Why These Skills vs Generic Prompts

| Aspect | Generic Ad-Hoc Prompts | `omp-skills` |
|---|---|---|
| **Verification** | Unchecked prose instructions | **32 stdlib unit tests** verified in CI (`unittest`, Python 3.12) |
| **Discovery & Preflight** | Manual file guessing in chat | **Read-only scout scripts** (`scout_audit.py`, `scout_spine.py`, `quick_validate.py`) returning structured JSON |
| **Portability & Fallback** | Hardcoded paths or silent failures | De-personalized instructions with explicit **degraded fallback** when optional sibling tools are absent |
| **Activation Discipline** | Broad triggers that collide | Scoped `SKILL.md` descriptions with explicit `Not for` exclusions |

## Included Skills (17)

| Skill | Type | Bundled Tests | Purpose |
|---|---|---:|---|
| `skills/skill-creator/` | Script-backed | 20 | Create, validate (`quick_validate.py`), fingerprint, and package skills |
| `skills/skill-auditor/` | Script-backed | 6 | Read-only preflight (`scout_audit.py`) and 4-dimension skill audit framework |
| `skills/architecture-spine/` | Script-backed | 6 | Architecture discovery (`scout_spine.py`), module boundaries, and ADRs |
| `skills/issue-authoring/` | Script-backed | — | Evidence-backed issue drafting and authorized GitHub/GitLab creation (`create-issue.sh`) |
| `skills/auto-reflection/` | Text-only | — | Single bounded reflection pass when direct evidence reveals a substantial flaw |
| `skills/gherkin/` | Text-only | — | Product analysis, conflicting business rules, and English Gherkin scenarios |
| `skills/git-commit-message/` | Text-only | — | Draft or review Git commit messages matching repository conventions |
| `skills/git-context-manager/` | Text-only | — | Strictly read-only Git context inspection (`git://` URIs + bounded CLI fallback) |
| `skills/github-pr-workflow/` | Text-only | — | Deterministic fork/branch workflow for preparing and submitting GitHub PRs |
| `skills/independent-work-review/` | Text-only | — | Skeptical read-only second pass over prior session work with evidence-backed findings |
| `skills/issue-acceptance/` | Text-only | — | Segment-by-segment triage, fact-checking, and disposition of existing tracker issues |
| `skills/karpathy-guidelines/` | Text-only | — | Surgical coding workflow, assumption surfacing, and targeted verification |
| `skills/oss-production-release/` | Text-only | — | Production-first OSS release workflow, trust pack, privacy gate, and post-push CI |
| `skills/project-evolution-advisor/` | Text-only | — | Read-only optimization, reliability, and workflow opportunity scouting |
| `skills/spec-kernel/` | Text-only | — | Compact 4-part implementation mini-spec contract before non-trivial changes |
| `skills/todo-planning/` | Text-only | — | Outcome-driven TODO/backlog slicing, real dependency mapping, and epic audits |
| `skills/verification-rule/` | Text-only | — | Narrowest safe verification protocol for commands, code, configs, and paths |

## Installation

Copy or symlink any skill directory under `skills/<name>` into your OMP skills directory (e.g. `~/.omp/agent/skills/<name>` or `<project>/.pi/skills/<name>`).

## Verification

Run the auto-discovering CI suite (install `pyyaml` for `skill-creator` if not already present):

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/ci_check.py
```

## License

This repository is distributed under the MIT License (see `LICENSE`), unless a specific skill directory specifies its own license (for example, `skills/skill-creator/LICENSE.txt` is Apache-2.0).
