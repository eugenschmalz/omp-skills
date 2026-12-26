---
name: independent-work-review
description: "Use for a read-only second pass over code, tests, migrations, config, or docs completed earlier in the current session, especially after switching models or invoking /review-session. Verify the work and report evidence-backed findings without auto-fixing. For adjudicating an existing audit report use final-review."
---

# Independent Work Review

Perform a skeptical, evidence-based review of work completed earlier in the current active Pi session. Re-derive the contract and inspect the resulting artifacts; do not merely critique the previous model's explanation.

## When to Activate

Use this skill when:
- the user switches models in the same Pi session and asks the new model to review prior work;
- the user asks for an independent second pass over another agent or LLM's implementation;
- recently completed code, tests, configuration, migrations, or technical documentation must be audited before acceptance;
- the user invokes `/skill:independent-work-review` or the project `/review-session` prompt.

Do not use it for:
- implementing a new task with no prior work to review;
- broad, unbounded repository audits unrelated to the current session;
- automatically repairing findings; the review is read-only unless the user makes a separate, explicit implementation request;
- claiming formal penetration-test, compliance, or professional certification.

User-supplied arguments narrow or prioritize the scope. Without arguments, review the most recently completed task and its directly related artifacts on the current active session branch. If multiple tasks are equally plausible, present at most three numbered candidates and ask the user to reply with one number instead of auditing all of them.

## Documentation Strategy

This skill is self-contained. Use governing project rules, the original request, current repository documentation, and current-disk artifacts as primary sources. When a finding depends on a third-party API or library, consult its current authoritative documentation before reporting incompatibility; no external API is required merely to run this review.

## Review Contract

- Act as an independent reviewer, not as the original implementer.
- Treat prior assistant summaries, claims, and rationale as hypotheses, not evidence.
- Use this evidence order: governing instructions and original user request; current on-disk artifacts and diffs; executable verification; repository documentation and contracts; prior model commentary.
- Look for concrete defects and material verification gaps. Do not praise the work or produce checklist-shaped speculation.
- Report only defects introduced, exposed, or left unresolved by the reviewed work and its contract; do not turn unrelated pre-existing issues into findings.
- Keep the audit non-mutating. Do not edit, format, stage, commit, stash, reset, install, migrate, deploy, authenticate to private services, or change external systems. Read public authoritative documentation only when needed and permitted.
- Do not inspect secret stores or expose credentials, private keys, tokens, or unrelated private data.
- Protect unrelated work. Never assume every dirty or untracked file belongs to the reviewed task.
- Follow all higher-priority project rules for retrieval, Git, network access, secrets, and verification.

## Workflow

### 1. Reconstruct the intended contract

From the visible session context, identify:
- the original user goal and acceptance criteria;
- explicit constraints, non-goals, and requested compatibility;
- files or artifacts the prior model claimed to create or change;
- tests or checks it claimed to run;
- unresolved decisions, failed commands, compaction gaps, or assumptions.

Restate only the review scope needed to make findings understandable. If session compaction or missing context prevents certainty, record the limitation and continue from current-disk evidence when safe. Ask a question only when the target cannot be bounded without risking unrelated work.

### 2. Establish the actual change surface

Use bounded, read-only inspection:
- determine whether the reviewed work is unstaged, staged, untracked, already committed, or a combination of these states;
- inspect target-specific Git status plus staged and unstaged diffs;
- account explicitly for relevant untracked files, which normal diffs omit;
- for committed work, prefer exact commit IDs recorded in the session context and inspect their bounded summaries before exact diffs;
- when no exact commit ID is available, inspect only bounded recent commit summaries, match candidates against the task contract and paths, and never assume that `HEAD` belongs to the reviewed task;
- if several commits remain plausible, present at most three numbered candidates and ask the user to choose before attributing them to the task;
- distinguish current-session work from pre-existing changes using the transcript, paths, and task contract;
- if Git history is absent or unsuitable, compare the current artifacts directly against the reconstructed contract rather than failing;
- identify generated files, migrations, public interfaces, callers, tests, and configuration affected by the change.

Start with summaries or narrow paths; do not flood context with an unbounded repository-wide diff. Report scope uncertainty instead of silently attributing unrelated changes to the prior model.

### 3. Inspect current source and contracts

Read exact current-disk content before making a claim. Inspect only the related callers, tests, schemas, configuration, and documentation needed to validate behavior.

When applicable:
- use project-mandated indexed retrieval for multi-file navigation, then verify critical source on disk;
- consult current authoritative documentation before declaring a third-party API or version incompatible;
- compare implementation behavior with tests, not just test names or prior pass claims;
- check whether documentation and configuration describe the behavior actually implemented.

### 4. Run an adversarial defect pass

Prioritize these dimensions according to the change rather than forcing every category into the report:

1. **Contract completeness:** missed requirements, scope drift, incompatible defaults, unfinished paths.
2. **Correctness and invariants:** wrong branching, state transitions, boundary conditions, ordering, numeric assumptions, data corruption, regression risk.
3. **Inputs and failures:** empty, nullish, malformed, oversized, duplicate, partial, stale, or unexpected inputs; timeouts, cancellation, retries, cleanup, and partial failure.
4. **Security and privacy:** injection, authorization, path traversal, unsafe deserialization, secret exposure, overbroad permissions, insecure defaults, and sensitive logging.
5. **Performance and resources:** algorithmic hot paths, repeated I/O, unbounded growth, leaks, blocking work, concurrency races, and missing backpressure. Require a plausible trigger; do not report theoretical micro-optimizations.
6. **Integration and compatibility:** callers, schemas, migrations, platform behavior, dependency versions, error contracts, and backward compatibility.
7. **Verification quality:** missing regression coverage, assertions that cannot fail meaningfully, mocks that hide the defect, or tests that exercise a different path.
8. **Operational clarity:** misleading docs, unsafe examples, ambiguous configuration, or failure diagnostics that prevent safe operation.

For each high-risk path, challenge at least one expected case and one counterexample. Ignore style preferences and speculative refactors unless they create a concrete correctness, safety, operability, or maintenance defect.

### 5. Verify safely

Run the narrowest meaningful existing checks when they are non-destructive and permitted: targeted tests, type checks, linters, compilers, or direct reproductions. Do not install missing tools or dependencies merely to complete the review.

- Record the exact check and observed result.
- A passing suite proves only the behavior it covers.
- If a check cannot run safely, state why and use static evidence or a lightweight allowed fallback.
- After two failures with the same root cause, stop and report the command, relevant error, hypothesis, and safe next step.

### 6. Classify evidence

Keep severity and confidence separate.

Severity:
- **P0 Critical:** immediate release blocker with credible data-loss, security, or system-wide failure impact.
- **P1 High:** likely major correctness, security, compatibility, or availability failure on a realistic path.
- **P2 Medium:** bounded but real defect or missing requirement with meaningful impact.
- **P3 Low:** minor concrete defect worth fixing; never use this category for style-only comments.

Status:
- **Confirmed:** directly demonstrated by source, contract contradiction, or reproduction.
- **Probable:** strong code-path evidence, but runtime confirmation was unavailable.
- **Verification gap:** relevant risk that cannot be established as a defect with available evidence; place it under residual risks, not findings.

Confidence: **high**, **medium**, or **low**, based on evidence quality. Omit a suspected issue when you cannot name a realistic trigger and impact.

## Report Format

Keep the main headings, verdict tokens, and finding field labels exactly as shown for reliable agent parsing. Write explanatory prose in the user's language. Set `CHANGES_REQUIRED` when at least one Confirmed or Probable finding exists, `NO_CONFIRMED_ISSUES` when none exists, and `BLOCKED` only when the target cannot be meaningfully inspected.

```markdown
# Independent review

## Verdict
CHANGES_REQUIRED | NO_CONFIRMED_ISSUES | BLOCKED

## Scope and evidence
- Intended contract: ...
- Reviewed artifacts: ...
- Baseline/change-source limitations: ...

## Findings

### [P1] Short defect title
- Location: `path/to/file.ext:line` or `path/to/file.ext:symbol`
- Status: Confirmed | Probable
- Confidence: high | medium | low
- Evidence: exact observed behavior or contract contradiction
- Trigger and impact: realistic conditions and consequence
- Recommendation: smallest safe correction; include a short proposed patch only when unambiguous, and label it `not applied`
- Verification: reproduction or check that would prove the correction

## Verification performed
- `command or inspection`: PASS | FAIL | SKIPPED - observed result

## Residual risks
- Material verification gaps only, or `None identified within the reviewed scope.`

## Next-step options
1. First materially distinct option in the user's language.
2. Second materially distinct option in the user's language. `(recommended)`
3. Optional third materially distinct option in the user's language.

## Final status
**STATUS:** `NO_CHANGES_REQUIRED | CHANGES_REQUIRED | REVIEW_BLOCKED` | **DURING AUDIT:** `NO FILES CHANGED` | **NEXT STEP:** one concrete recommendation | **REPLY:** `yes | no | 1, 2, or 3 | no reply needed`
```

Order findings by severity, then confidence. Use current-disk line references. Do not require a code excerpt or patch when it adds noise or would be speculative.

### Human follow-up protocol

The **Final status** line must be the last non-empty line of every report (written in the user's language when non-English) and must answer four questions without requiring the user to interpret the technical sections. Replace every pipe-separated placeholder with exactly one selected value; never copy the alternative list literally.
- use `CHANGES_REQUIRED` when at least one Confirmed or Probable finding exists;
- use `NO_CHANGES_REQUIRED` when the review completed without such findings;
- use `REVIEW_BLOCKED` when meaningful review was impossible;
- always state `DURING AUDIT: NO FILES CHANGED`, because this skill is review-only;
- state one best next action in plain language.

When there is one clearly best next action, omit **Next-step options** and ask for the shortest unambiguous reply:
- use `REPLY: yes` only when `yes` authorizes the exact safe action named in the same final line;
- use `REPLY: yes or no` for a genuine binary decision;
- use `REPLY: no reply needed` when no further action is needed.

Use **Next-step options** only when two or three materially different paths require a real user choice about scope, behavior, compatibility, cost, or risk:
- provide at most three numbered, mutually exclusive options;
- describe each option and its main consequence in one concise line;
- mark exactly one option as `(recommended)` when evidence supports a preference;
- finish with `REPLY: 1, 2, or 3` using only the numbers actually offered;
- never create artificial choices when one action is clearly superior.

A short reply authorizes only the exact next action stated in the report. It never bypasses higher-priority approval requirements for destructive operations, commit, push, installs, migrations, credentials, external writes, or broader scope.

If neither a Confirmed nor Probable finding exists, write `No confirmed findings.` under **Findings** and still report verification and residual risks. Do not substitute `LGTM`, praise, or unsupported assurance. If the audit is blocked, state the exact missing evidence and the smallest safe next step.

## Operational Posture

This skill bundles and launches no dedicated persistent service, watcher, index, or network client. It may conditionally invoke host-approved retrieval, verification, or public-documentation tools; their per-run latency, process, network, and index costs belong to the host environment and remain unknown. The skill itself has no dedicated idle process or storage and writes no review artifacts. Any project-level review prompt alias is optional and host-local; it is not bundled with this skill. Retain the skill as active while cross-model same-session reviews remain a repeated workflow.
