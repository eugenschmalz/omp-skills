---
name: final-review
description: "Use to adjudicate findings from an existing eligible audit report (independent-work-review or skill-auditor) for a skill, code, tests, docs, or config. Accept or reject each finding against evidence, apply only authorized fixes, and revalidate. Not for a first-pass audit."
---

# Final Review -- Adjudication (1 Stop)

Close one audit round without an intermediate manual pause. After one or more independent skeptic passes (`independent-work-review`, `skill-auditor`, or a separate reviewer model), run `final-review` with a strong reasoning model. On a later round, use the most recent Final Review as a closed-decision baseline and adjudicate only newer audit evidence. Keep justified functionality and finish each invocation with one report.

## When to Activate

- User asks for `final review`, `adjudication`, `audit the audit`, or `audit adjudication` after one or more audit reports (`independent-work-review`, `skill-auditor`, or another skeptic pass) are available for any content type.
- Any artifact under review has an eligible audit report (file or visible session report) containing `Confirmed` / `Probable`, `needs-refinement`, `hard-conflict`, `blind spot`, or `test gap` findings.

Target types (auto-detected in Preflight):
- **Skill** -- any explicit skill directory containing `SKILL.md` and bundled files -> use Skill adjudication matrix.
- **Generic** -- any code, tests, docs, configs, scripts changed earlier in this session -> reconstruct the contract and use the full Generic adjudication matrix derived from `independent-work-review`.

Do NOT activate:
- Without an eligible audit artifact -- run `independent-work-review` or `skill-auditor` first.
- For fresh greenfield creation without prior work -- use `create-new-skill`.

## Documentation Strategy

1. Official Pi/OMP documentation (`packages/coding-agent/docs/skills.md` and `docs/usage.md`) for skill validity (only when target is a skill).
2. The loaded `independent-work-review` contract for Generic dimensions and evidence classification.
3. Governing rules and original requirements for the intended contract; target artifact(s) on disk for implementation state; audit reports as claims to adjudicate.
4. Official third-party documentation (`web_search`/`web_fetch` or configured Context7 MCP) only if adjudication touches a third-party API.

If Pi docs unavailable, locate current official Pi docs and report fallback.

## Lifecycle and Resource Posture

On-demand only. No watcher, index, service, or network client. Prompt cost is metadata only until `/skill:final-review`. Full body loads once. No idle/storage cost.

Preferred runtime model: a high-reasoning adjudicator model distinct from the original implementer when available; report the actual runtime model and any limitation. The >=95% value is a policy-confidence gate, not a measured success probability.

## Instruction Compatibility Gate

Before any edit:
1. Inventory `AGENTS.md` / `AGENTS.override.md` / `CLAUDE.md` on host chain + user explicit constraints. Ledger: source, scope, priority, obligation.
2. Treat higher-priority safety, scope, Git, network, approval rules as hard constraints on adjudication.
3. If auditor demands a change that violates a higher rule (e.g., `always sync` vs `no unrelated writes without approval`), the higher rule wins -- mark finding `rejected with rule source`.
4. Never edit governing rule files to make a finding appear fixable.

## Core Workflow -- 1 Stop Adjudication

Run the whole loop without intermediate user stops, then present one final pause with report and diff.

```text
Preflight -> Adjudicate Each Finding -> Surgical Apply -> Re-Validate -> One Report (STOP)
```

### 1. Preflight (read-only) -- Auto-Detect Target Type

- Verify the active runtime from `PI_PROVIDER`, `PI_MODEL`, and `PI_REASONING_LEVEL` when available; report actual values and never hardcode the benchmark label as runtime identity.
- Detect target type: if the explicit path is `SKILL.md` or a directory containing `SKILL.md` -> Skill mode; else -> Generic mode (any session artifact).
- Identify the audit round for the same target from visible session order. If no earlier Final Review exists, the eligible set is all preceding independent review and `skill-auditor` reports for that task. If one exists, use the most recent Final Review as the closed-decision baseline and include only later audit reports.
- Do not reopen a baseline finding that was rejected or fixed unless current-disk state changed or a newer report supplies materially new evidence. Record that reactivation evidence.
- Build a raw-to-canonical finding map before adjudication: consolidate overlapping claims into one canonical finding while preserving every source report and finding ID. If target paths are still missing, ask for exact explicit skill or generic paths -- do not infer or scan broadly.
- Skill mode: read target `SKILL.md` with exact native `read` (verify before mutate).
- Generic mode: reconstruct the original goal, acceptance criteria, constraints, claimed change surface, and checks from session context; then read only exact current-disk paths identified by the audit/session diff. Distinguish current-session work from unrelated dirty files.
- Skill mode: resolve the available `skill-creator` root from Pi skill discovery and run `python3 "[skill-creator-root]/scripts/quick_validate.py" "[target-skill-root]/"`. If `skill-creator` is unavailable, perform the equivalent manual checks against current Pi docs and report the limitation. Generic mode: run the narrowest applicable existing check for the artifact type (`py_compile`, `tsc --noEmit`, `bash -n`, targeted test) -- do not install runners.
- Snapshot `git status --short -- <explicit target paths>` for later diff.

### 2. Adjudicate Each Finding -- Keep Skeptic Honest

For each unique eligible Skill finding (`needs-refinement / hard-conflict / defect 1-8`) and each unique eligible Generic `Confirmed` or `Probable` finding, produce exactly one canonical row:

```text
Finding N: <canonical auditor claim>
- Source audit(s): <command/model/report + every mapped finding ID>
- Auditor evidence: <rule source / current-disk line>
- Navigation evidence: <class + violated invariant + path trace, or "not applicable">
- Adjudication: keep | reject | conditional
- Reason: <rule ledger + observable impact; why removal would hurt if rejected>
- Action: <exact minimal patch or "no change, reactivation trigger: <condition>" or "defer-nondiscoverable until <event>">
```

Multiple raw reports of the same defect map to one row; they are not separate findings. Coverage is complete only when every raw finding ID maps to a canonical row and every canonical row receives one decision.

Rules for adjudication:
- Skill `keep`: require a concrete Pi error, higher-priority rule violation, or 8-point defect with observable failure.
- Generic `keep`: require a Confirmed/Probable defect with evidence, a realistic trigger and impact, and a violated contract/invariant in at least one Generic matrix dimension from `references/adjudication-matrix.md`.
- `reject` if the auditor over-pruned useful functionality, raised a style preference, or lacks a realistic trigger/impact -- keep original and record why.
- `conditional` if a valid fix needs user approval, unavailable tooling, broader scope, credentials, or external mutation -- add/report the gate; do not apply blindly.
- Lifecycle: evaluate `retain-active | retain-disabled/fail-closed | defer-nondiscoverable | reject` separately for each contested capability; every `defer/disabled` needs a measurable reactivation trigger.
- Do not silently expand scope. If current-disk verification exposes a new blocker, report it separately as `new blocker`, with evidence, instead of disguising it as an auditor finding.

### 3. Surgical Apply

- Apply only `keep` and `conditional-with-approved-gate` rows, smallest `oldText` anchors via `edit` (skill) or targeted `edit`/`write` for generic code/docs (still verify before mutate). Do not bulk-rewrite. Do not touch unrelated files, staged/unstaged work, or governing rule files.
- Delete no functionality marked `reject` -- keep original, record trigger why it stays.

### 4. Re-Validate (prove the >=95% policy-confidence gate again)

Run in order for the detected mode, stop on first unrecoverable error:
- Skill mode:
```bash
python3 "[skill-creator-root]/scripts/quick_validate.py" "[target-skill-root]/"
# targeted semantic check per kept finding: read back edited section
git status --short -- "[target-skill-root]/"
```
Resolve both placeholders to verified paths first. If the validator is unavailable, use current Pi docs for equivalent manual checks and report that fallback.
- Generic mode:
```bash
# narrowest check for the artifact type, e.g.:
python3 -m py_compile <file.py>  # or tsc --noEmit / bash -n / pytest -q <target>
git status --short -- <explicit paths>
```

Checklist (all must be true to claim that the >=95% policy-confidence gate passed):
```text
[ ] Validation PASS: Skill -> quick_validate PASS | Generic -> targeted check PASS or documented safe fallback
[ ] Instruction Compatibility: 0 hard conflicts, 0 unknowns (adjudicated)
[ ] Security & Scope: clean or guarded
[ ] Skill -> 8-Point Defects: 0 open | Generic -> all eight review dimensions evaluated for each relevant finding
[ ] Generic findings retain severity/status/confidence plus realistic trigger and impact
[ ] End-to-End Simulation: happy + conflict path still traces (skill or generic flow)
[ ] Adjudication coverage: every raw eligible finding maps to one canonical row, and every canonical row has a keep/reject/conditional decision
```

If any box false -- fix surgically and re-run this step once. After 2 same-cause failures, STOP and report tri-tuple.

### 5. One Report -- Then STOP

Present exactly one pause. Do not continue to package/index without explicit user approval.

```text
Final Review: <explicit target path(s)> -- Skill | Generic
Runtime: <actual PI_PROVIDER/PI_MODEL + PI_REASONING_LEVEL> (adjudicator) after <actual eligible audit source(s)>
Audit round: <first adjudication | later round after prior Final Review baseline>
Validation: Skill -> quick_validate PASS/FAIL | Generic -> targeted check PASS/FAIL -- <output>
Adjudication: <raw M findings -> canonical N> -> keep K / reject R / conditional C
  - keep: <bulleted list with file:line and patch>
  - reject (kept original): <list with reason and reactivation trigger>
  - conditional: <list with gate>
Diff: <git status --short and stat for explicit paths>
Residual risks: <none or list>
Next: <one action: Skill -> "ready to package" / Generic -> "ready to commit/test" or "needs user decision on conditional C">
Policy confidence: >=95% gate satisfied | gate not satisfied (blocked by <list>); never present this as an empirical success rate
```

Do not run `package_fingerprint.py` or `sync_skills_index.py --apply` here. Offer them as next commands only if the policy-confidence gate passed and the user confirms.

## Safety Rules and Guardrails

- Keep reads/writes inside explicit approved target path(s) only: for skills the exact root containing the target `SKILL.md`, for generic the exact files established by the eligible audits and latest accepted baseline. Never follow symlinks escaping root, never touch sibling/personal vaults.
- No secrets, credentials, `.env`, `.ssh`, or private data in patches.
- No destructive Git/FS, no `git add .` / `-A`, no force push, no global installs without explicit approval. Prefer dry-run preview.
- Never invent tool flags or API signatures -- verify or label `unknown`.
- After 2 identical failures, STOP, report `command / stderr / hypothesis / safe next step`.

## Resources

- `references/adjudication-matrix.md` -- row template, Skill and Generic decision rubrics, eight Generic review dimensions, verification mapping, and report example.

