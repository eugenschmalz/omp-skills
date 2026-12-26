# Adjudication Matrix — Template for Final Review

Use one canonical row per unique eligible finding. Source audits may come from `independent-work-review`, `skill-auditor`, or another independent reviewer pass. On later rounds, the most recent Final Review is the closed-decision baseline. This matrix works for Skill and Generic targets.

## Row Template

```text
Finding N: <canonical auditor claim, e.g. "remove references/research-ladder.md as bloat">
- Source audit(s): <command/model/report + every mapped raw finding ID>
- Source location: <file:line or audit report section>
- Auditor evidence: <Pi rule / AGENTS.md clause / 8-point defect # / current-disk evidence>
- Navigation evidence: <class + violated invariant + path trace, or "not applicable">
- Adjudication: keep | reject | conditional
- Reason: <violated contract/invariant and observable impact, or why the auditor finding is not justified; cite higher-priority rule if any>
- Higher rule wins: <none or "AGENTS.md Safety: no auto-network > auditor demand">
- Action: <exact patch: "edit SKILL.md: replace oldText X with Y" / "no change" / "add guard: require --dry-run before install">
- Cost layer: <prompt / startup / idle / storage / maintenance / operator> — <retain-active | retain-disabled | defer> + trigger: <measurable event>
- Verification: <quick_validate line / readback check>
```

## Decision Rubric

- Skill `keep` — auditor proved a Pi error (naming, frontmatter, description >1024, relative path), a hard instruction conflict, or a defect 1-8 with observable failure. Fix is smallest possible.
- Generic `keep` — auditor supplied a Confirmed/Probable defect with current-disk evidence, realistic trigger and impact, and a violated contract/invariant from the Generic matrix below.
- `reject` — finding is speculative, style-only, lacks a realistic trigger/impact, or would remove lifecycle-justified functionality. Keep original and explain why.
- `conditional` — finding is valid but the fix depends on approval, unavailable tooling, broader scope, credentials, confidential data, or external mutation. Report/add the gate; do not apply blindly.

## Example (2 findings)

```text
Finding 1: "SKILL.md description exceeds 1024 characters"
- Source audit(s): independent-work-review Finding 3
- Source location: target/SKILL.md:3
- Auditor evidence: Pi skills.md frontmatter limit
- Navigation evidence: not applicable
- Adjudication: keep
- Reason: structural validity blocks enable
- Higher rule wins: none
- Action: edit SKILL.md: shorten description to 870 characters
- Cost layer: prompt — retain-active; trigger not needed
- Verification: quick_validate PASS

Finding 2: "Remove research-ladder references as bloat"
- Source audit(s): skill-auditor Finding 7; second-pass review Finding 2
- Source location: audit report sections only
- Auditor evidence: token-density concern; no current-disk failure
- Navigation evidence: no reachable path failure; not applicable
- Adjudication: reject
- Reason: The reference is loaded on demand and supports the accepted research workflow; removal would reduce required functionality without observable benefit.
- Higher rule wins: none
- Action: no change
- Cost layer: prompt — retain-active; re-evaluate if measured context cost becomes material
- Verification: read references/research-ladder.md exists and is mentioned in SKILL.md Resources
```

## Skill vs Generic Branching

### Skill Mode

- `Cost layer`: prompt/startup/idle/storage/maintenance/operator.
- Required evidence: Pi validity, instruction ledger, security/scope, lifecycle state, defect 1-8, end-to-end simulation.
- Verification: `quick_validate` plus targeted readback/simulation; reactivation trigger for every deferred/disabled capability.

### Generic Mode — Full Independent-Review Matrix

First reconstruct the original request, acceptance criteria, constraints, claimed paths, and checks. Establish the exact current-session change surface without attributing unrelated dirty files. For each auditor finding, evaluate only relevant dimensions; do not force artificial findings:

| Dimension | Keep the finding only when evidence shows... |
|---|---|
| Contract completeness | a requested requirement, non-goal, or compatibility condition is missed or contradicted |
| Correctness and invariants | a realistic branch, state transition, boundary, ordering, or data invariant fails |
| Inputs and failures | empty/malformed/stale/partial input, timeout, retry, cleanup, or partial failure is unsafe or incorrect |
| Security and privacy | authorization, traversal, injection, secret exposure, permissions, defaults, or logging creates concrete risk |
| Performance and resources | a plausible workload triggers repeated I/O, unbounded growth, leak, race, blocking, or missing backpressure |
| Integration and compatibility | callers, schemas, migrations, platforms, dependencies, error contracts, or backward compatibility break |
| Verification quality | tests cannot fail meaningfully, miss the regression path, or mocks hide the defect |
| Operational clarity | docs/config/examples/diagnostics materially mislead safe use or recovery |

Evidence rules:
- Preserve auditor `severity`, `Confirmed | Probable` status, and confidence separately.
- Preserve navigation class, violated invariant, and path trace when supplied by a source audit; verify them rather than treating them as proof.
- Require current-disk evidence plus a realistic trigger and impact; reject style preferences and speculative refactors.
- Challenge one expected case and one counterexample for each retained high-risk finding.
- Treat prior rejected/fixed decisions as closed unless current-disk state changed or materially new evidence supplies an explicit reactivation trigger.
- If adjudication discovers a new blocker, report it separately; do not attribute it to a source audit.

Verification mapping:
- Python: targeted test, else `python3 -m py_compile <file.py>`.
- TypeScript/JavaScript: existing targeted test or `npx --no-install tsc --noEmit`; JS fallback `node --check`.
- Shell: targeted safe/dry run, else `bash -n`.
- Markdown/config: project validator/schema check, else targeted structural readback.
- Missing runner: do not install; report the fallback and residual gap.

`AGENTS.md` and higher-priority safety rules always win over an auditor-requested mutation.

## Report Checklist Before STOP

Every raw eligible finding ID must map to one canonical row, and every canonical row must receive one decision. If either mapping is incomplete, the >=95% policy-confidence gate is not satisfied. This label is not an empirical success probability.

```text
Adjudication coverage: raw M findings -> canonical N rows -> keep K / reject R / conditional C = N
```
