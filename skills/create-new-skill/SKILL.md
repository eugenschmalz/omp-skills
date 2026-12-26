---
name: create-new-skill
description: "Use to create a new OMP/Pi skill from scratch (greenfield) when no proven workflow, prior runs, or examples exist: research the domain, define a measurable result, and iterate through audit and readiness gates. Not for formalizing existing practice or updating a skill (skill-creator), or auditing an existing skill (skill-auditor)."
---

# Create New Skill -- Zero-History Skill Forge

Forge new Pi skills from scratch without relying on prior project history. Research externally, synthesize logically, define a measurable Ideal End Result, and pass an at-least-95-percent policy confidence gate before declaring done. This is a deterministic readiness policy, not a measured real-world success probability.

## When to Activate

- User wants a new skill for a capability with no prior project history, or says "create_new_skill", "new skill from scratch", "skill with no history", "greenfield skill", "/create_new_skill".
- User describes a task/domain but provides no examples, no prior runs, and expects the agent to research best practices externally.
- User asks to turn an idea, tool, API, or method into a reusable Pi skill that passes the at-least-95-percent policy confidence gate.

Do NOT activate for:
- Extracting a skill from an existing successful workflow/history -- use `skill-creator` instead.
- Auditing or refining an existing skill without creating a new one -- use `skill-auditor`.
- Ordinary feature work inside an established project -- use `greenfield-project-bootstrap` or `karpathy-guidelines`.

## Documentation Strategy

Authoritative sources in priority order:
1. Official Pi/OMP documentation (`packages/coding-agent/docs/skills.md` and `docs/usage.md`) for skill validity.
2. Current official docs (or Context7 MCP when mounted, else `web_search` / `web_fetch`) for any third-party API/library the target skill will wrap.
3. Bounded web research via `web_search` / `web_fetch` / `read` for domain best practices -- never invent tool behavior.

If Pi docs paths are unavailable, locate current official Pi docs and report the fallback.

## Lifecycle and Resource Posture

On-demand only. Launches no watcher, index, service, or network client. Helper scripts write only to explicit approved targets after preview/validation. Prompt cost is metadata-only until activation; full body loads on demand; references load selectively. No idle/storage cost. Re-evaluate if Pi skill format changes.

## Instruction Compatibility Gate

Before any writes:
1. Inventory applicable runtime instructions, `AGENTS.md` / `AGENTS.override.md` / `CLAUDE.md` on the host ancestor chain, and explicit user constraints. Record ledger: source, scope, priority, obligation.
2. Check the target skill workflow against safety, scope, Git, network, auth, and approval rules.
3. If simultaneous compliance is impossible -- stop, report exact conflict (target clause -> rule source -> incompatible outcome), and ask.
4. Never weaken governing rules to make the skill possible. Add a condition, scope boundary, or approval gate to the target skill instead.

## Core Principle: IKR Policy Confidence Gate >=95%

Every skill created by this forge must declare one **Ideal End Result (IKR)**: a single observable sentence describing what "perfect" looks like from the user's perspective (TRIZ-style: desired function without cost/harm). Derived from `references/ikr-worksheet.md`.

Declare the skill DONE only when every mandatory gate in `## 6. Fix & Re-Validate Loop` passes. The **>=95%** label is a conservative policy-confidence designation, not a calibrated probability or observed success rate. Never present it as empirical reliability until repeated independent trials provide that evidence.

## Workflow -- 7 Phases

```text
1 Intake & IKR -> 2 Decision Readiness Gate (Question Arsenal) -> 3 Research Ladder
-> 4 Synthesis & Draft -> 5 First-Pass Distrust Audit -> 6 Fix & Re-Validate Loop (at-least-95-percent policy gate)
-> 7 Package & Report
```

### 1. Intake & IKR Definition

Capture in 5-10 lines, then get explicit approval:

```text
Target capability: <verb + object, e.g. "transcribe meeting audio locally">
Primary user: <who>
IKR: <ideal end result sentence, measurable, no harm>
Trigger phrasing: <when the skill should fire, 1-2 sentences>
Non-trigger: <when it must NOT fire>
Input -> transform -> output: <contract>
Failure mode: <what happens on invalid/auth/network failure>
Excluded scope: <explicit out-of-scope>
Observable proof of IKR: <command/artifact/user-visible check>
```

Use `references/ikr-worksheet.md` template. Do not proceed if IKR is vague or untestable.

### 2. Decision Readiness Gate -- Question Arsenal

Do NOT invent a numeric clarity score. For each block, mark `resolved | delegated-default | blocking-unknown`. Any `blocking-unknown` means the at-least-95-percent policy gate is not satisfied.

Borrowed and merged from `greenfield-project-bootstrap` Decision Blocks + `skill-creator` Planning + `spec-kernel` Boundaries. Full arsenal in `references/question-arsenal.md` (35 questions across 7 blocks):

| Block | Resolved when... | If unknown, ask |
|---|---|---|
| A Mission & User | one-sentence outcome + primary user | Q-A1..A5 |
| B Activation Contract | concrete triggers, non-triggers, co-activation | Q-B1..B5 |
| C I/O & Side Effects | inputs/outputs, state, files/network/process | Q-C1..C5 |
| D Stack & Constraints | language/runtime, deps, platform, network policy | Q-D1..D5 |
| E Safety & Privacy | secrets, personal data, trust boundaries, destructive ops | Q-E1..E5 |
| F Lifecycle & Scope | MVP v0.1 vs deferred, maintenance/debugging/scaling value | Q-F1..F5 |
| G Acceptance & Verification | observable checks, fallback when runner missing | Q-G1..G5 |

Rules:
- Ask one bounded batch only for `blocking-unknown` items. Offer evidence-backed defaults but label them `proposed delegated-default` -- never treat silence as approval for architecture, privacy, cost, or destructive decisions.
- After answers, re-evaluate readiness. If any block remains `blocking-unknown`, the policy gate is not satisfied -- do not draft. Ask again.
- Reuse the brainstorming questionnaire shape from `references/question-arsenal.md`: open question -> evidence check -> default proposal -> explicit confirmation.

### 3. Research Ladder (Zero-History Synthesis)

Start at the lowest sufficient level, escalate only when incomplete. Borrowed from `deep-technical-research`:

```text
L1 Local & Context7 -> L2 Bounded Search -> L3 Clean Read -> L4 Guarded Dynamic -> L5 Empirical Probe
```

- **L1**: Official library/API docs (via Context7 MCP if mounted, else local docs via `find`/`read` or targeted `web_search`) before drafting any usage example.
- **L2**: `web_search` with `combine:true`, 6-8 results, site-scoped queries (`site:docs.<domain>` or `site:github.com/<org>/<repo>`).
- **L3**: `read` (for static URLs) or `web_fetch` (`fit` or `bm25`+query) for top 2-3 URLs.
- **L4**: only if static fetch returns SPA shell -- try `web_fetch_html`, then check your host JS-execution policy before any `web_execute_js`; require user approval to enable JS.
- **L5**: local runtime probe with timeout and sanitized identifiers, only for behavior the target skill must depend on.

Record for each finding: `verified | hypothesis | rejected | unknown` + evidence (docRef/URL/output hash) -- as in `greenfield` provenance rule. Do not copy secrets or personal data.

Required outcome: >=2 independent verified artifacts supporting the chosen approach, or mark research `insufficient` and loop with narrower queries.

### 4. Synthesis & Draft

Scaffold the target skill via the canonical initializer (never hand-craft frontmatter):

```bash
python3 ".pi/skills/skill-creator/scripts/init_skill.py" <kebab-name> --path .pi/skills --dry-run
python3 ".pi/skills/skill-creator/scripts/init_skill.py" <kebab-name> --path .pi/skills
# add --with-examples only if bundled scripts/assets are justified
```

Then edit `SKILL.md`:
- Keep under 500 lines; move detail to `references/` and mention every bundled file by exact relative path.
- Add `## When to Activate` with concrete triggers AND explicit non-triggers.
- Define documentation strategy (first-choice authoritative source).
- Write imperative workflows (sequential or conditional) with concrete CLI commands and expected outputs.
- Separate lifecycle costs (prompt/discovery, startup, idle, storage/index, maintenance, operator friction) and choose `retain-active | retain-disabled/fail-closed | defer-nondiscoverable | reject` with a measurable reactivation trigger.
- Apply progressive disclosure: metadata always, body on demand, references on demand.

For non-trivial target skills, draft a 10-30 line mini-spec inline (from `spec-kernel`): Boundary (inputs/outputs/out-of-scope), Invariants, Acceptance (happy + edge cases), Verification (primary + fallback).

### 5. First-Pass Distrust Audit (Mandatory)

Treat the first draft as **untrusted**. Run the read-only preflight scout (`python3 ".pi/skills/skill-auditor/scripts/scout_audit.py" .pi/skills/<name>/`) and the full `skill-auditor` matrix before any success claim:

1. **Pi Compatibility** -- frontmatter, naming (kebab, <=64, no edge/consecutive hyphens), description <=1024 no angle brackets, relative paths, `quick_validate.py` structural PASS.
2. **Instruction Compatibility** -- ledger from Instruction Gate, classify each target clause vs rule as compatible/conditional/hard-conflict/unknown; no hard conflicts allowed.
3. **Hard Security & Scope** -- no destructive Git/FS without guard, no secrets exposure, no blind network egress, no privilege escalation, no scope traversal, no domain leakage.
4. **Productivity & Lifecycle** -- concrete workflows, tool leverage (`read`/`edit`/`bash`/`find`/`grep`/`lsp`/`web_*` via bounded ladder), token density, modern CLI (`python3`, `npx`, `docker compose`), lifecycle horizon beyond MVP, cost layers separated.
5. **End-to-End Simulation** -- trace `Rule Discovery & Preflight -> Input & Auth -> Execution -> Post-Verification` for happy path AND one rule-conflict/failure path.
6. **8-Point Defect Sweep** (from `skill-auditor`): interactive hang, zero-state blindness, context flooding, stale index divergence, verification gap, infinite error loop, permission/fork blindness, post-flight verification absence. See `references/validation-loop.md`.

Any open finding means the at-least-95-percent policy gate is not satisfied.

### 6. Fix & Re-Validate Loop -- The At-Least-95-Percent Policy Gate

Iterate until ALL true:

```text
[ ] quick_validate.py: PASS (no errors; warnings reviewed)
[ ] Instruction Compatibility: 0 hard conflicts, 0 unknowns
[ ] Security & Scope: clean or guarded with explicit approval gate
[ ] 8-Point Defects: 0 open (each verified or remediated)
[ ] End-to-End Simulation: happy + conflict path traced with observable artifact
[ ] Research: >=2 verified artifacts supporting core decisions
[ ] Decision Readiness: 0 blocking-unknown (all A-G resolved or delegated-default)
[ ] IKR Acceptance: observable check defined and manually/or automatically verified
```

Policy-confidence rubric:
- All 8 boxes true -> **policy gate >=95% satisfied** (ship); this is not an empirical success-rate claim.
- Any box false -> **policy gate not satisfied** -> apply the smallest surgical fix (from `skill-auditor` Mandatory Refinement Policy: change only the target, add guard/fallback/scope), re-run `quick_validate.py` + targeted semantic check, loop.

Failure Mode Protocol: after 2 failures with same root cause, STOP, report `command/tool`, `stderr/result`, `hypothesis`, safe next question.

### 7. Package & Report

Only after the at-least-95-percent policy gate passes (all 8 boxes true):

```bash
python3 ".pi/skills/skill-creator/scripts/quick_validate.py" .pi/skills/<name>/
python3 ".pi/skills/skill-auditor/scripts/scout_audit.py" .pi/skills/<name>/
python3 ".pi/skills/skill-creator/scripts/package_fingerprint.py" .pi/skills/<name>/
# preview index, never auto-sync:
python3 ".pi/skills/skill-creator/scripts/sync_skills_index.py" --skills-dir .pi/skills
# with explicit user approval only:
python3 ".pi/skills/skill-creator/scripts/sync_skills_index.py" --skills-dir .pi/skills --apply
```

Report:

```text
Created: .pi/skills/<name>/SKILL.md (lines: <n>, validates: PASS)
IKR: <sentence>
Policy confidence: >=95% gate satisfied | gate not satisfied (blocked by <list>)
Decision Readiness: A-G resolved/delegated/blocking list
Research: Level reached + verified artifacts (docRefs/URLs)
Audit: Pi/Instruction/Safety/Productivity/Simulation - PASS/REME
Defects 1-8: none | remediated list
Verification: quick_validate + artifact check
Residual risks: <list or none>
Next: <one scoped action or "ready to use via /skill:<name>">
```

## Question Arsenal -- Quick Reference

Full 35-question arsenal in `references/question-arsenal.md`. Agent must own the arsenal and ask the right question at the right phase:

- **Phase 2** asks blocks A, B, C, G first (mission, triggers, I/O, acceptance) -- they define IKR.
- **Phase 3** asks block D if research reveals stack constraints.
- **Phase 5** asks blocks E, F if audit finds safety/lifecycle gaps.
- Never ask all 35 at once. Ask one bounded batch per loop, max 5-7 questions.

## Safety Rules and Guardrails

- Keep all reads/writes inside the explicitly approved skill root (`.pi/skills/<name>/`). Never follow symlinks escaping the root.
- No secrets, credentials, `.env`, `.ssh`, keychains, or private datasets in any skill content.
- No global installs, service restarts, or config changes without explicit approval; prefer dry-run/preview.
- No destructive Git/FS commands; no broad staging (`git add .`/`-A`); no force pushes.
- Never invent tool flags, API signatures, or package behavior -- verify via Context7/official docs or label as `unknown`.
- Stop after 2 identical failures; do not brute-force.

## Resources

- `references/question-arsenal.md` -- 35-question arsenal across 7 Decision Readiness blocks with ask-when guidance.
- `references/ikr-worksheet.md` -- IKR definition worksheet and policy-confidence rubric.
- `references/research-ladder.md` -- 5-level escalation ladder adapted for skill domain research with recipes.
- `references/validation-loop.md` -- audit matrix, 8-point defect taxonomy, and fix loop checklist.

Delete unused references only if the skill is trimmed, and update this list to match.
