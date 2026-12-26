---
description: "{{ONE_LINE_RESUME_DESCRIPTION}}"
argument-hint: "[optional focus or constraint]"
---

# {{PROJECT_OR_WORKFLOW}} — standalone session handoff

Optional user focus: ${ARGUMENTS:-{{DEFAULT_NEXT_OBJECTIVE}}}

This prompt is self-contained. Do not assume access to the previous chat, hidden memory, or unrecorded command output. Treat historical observations as snapshots until their stated freshness trigger requires revalidation.

<!-- handoff:objective -->
## Objective

- Root or bounded scope: `{{EXACT_ROOT_OR_SCOPE}}`
- Primary outcome: {{PRIMARY_OUTCOME}}
- Stop condition: {{STOP_CONDITION}}
- Explicitly out of scope: {{OUT_OF_SCOPE}}

<!-- handoff:authority -->
## Authority and rule discovery

1. Follow current system/developer instructions and explicit user constraints.
2. Read the exact host rule files: {{RULE_FILES}}.
3. Verify current disk state before mutation; this handoff never overrides fresher evidence.
4. Use {{RELEVANT_SKILLS_OR_WORKFLOWS}} when their activation conditions match.

<!-- handoff:constraints -->
## Safety, privacy, and scope constraints

- Protected inputs/data: {{PROTECTED_INPUTS}}
- Allowed reads/writes: {{APPROVED_SCOPE}}
- Approval-gated actions: {{APPROVAL_GATES}}
- Forbidden or deferred actions: {{FORBIDDEN_ACTIONS}}
- Failure protocol: stop after {{FAILURE_LIMIT}} failures with the same root cause and report command, error, hypothesis, and safe next step.

<!-- handoff:snapshot -->
## Verified snapshot

Snapshot captured at {{SNAPSHOT_UTC}}. Recheck only according to the final column.

| Claim | Evidence class | Source or command | Fingerprint/time | Revalidate when |
|---|---|---|---|---|
| {{CLAIM_1}} | {{CLASS_1}} | {{SOURCE_1}} | {{STAMP_1}} | {{TRIGGER_1}} |
| {{CLAIM_2}} | {{CLASS_2}} | {{SOURCE_2}} | {{STAMP_2}} | {{TRIGGER_2}} |

Allowed evidence classes: `durable-rule`, `accepted-decision`, `artifact-fingerprint`, `session-observation`, `volatile-state`, `user-intent`, `unknown`.

<!-- handoff:completed -->
## Completed — do not repeat without a trigger

| Completed item | Evidence | Repeat only when |
|---|---|---|
| {{COMPLETED_1}} | {{COMPLETED_EVIDENCE_1}} | {{REPEAT_TRIGGER_1}} |
| {{COMPLETED_2}} | {{COMPLETED_EVIDENCE_2}} | {{REPEAT_TRIGGER_2}} |

Do not reopen settled decisions merely to reconstruct context. If the evidence fingerprint still matches and no trigger fired, reuse the recorded result.

<!-- handoff:open-work -->
## Open work in execution order

1. {{OPEN_STEP_1}}
   - Acceptance: {{ACCEPTANCE_1}}
   - Verification: {{VERIFICATION_1}}
2. {{OPEN_STEP_2}}
   - Acceptance: {{ACCEPTANCE_2}}
   - Verification: {{VERIFICATION_2}}

Known blockers or unresolved questions:
- {{BLOCKER_OR_QUESTION}}

<!-- handoff:freshness -->
## Freshness and bounded revalidation policy

Always recheck before mutation:
- effective host rule files and exact target content;
- bounded Git/worktree state and in-progress operations;
- authorization for destructive, external, install, credential, index, or commit actions.

Recheck only when its trigger fired:
- full audits with a matching package/content fingerprint;
- accepted decisions whose source files are unchanged;
- previously passing tests when neither relevant source, environment, nor dependency state changed and no current-pass claim is needed.

Treat tool availability, running services, external facts, prices, APIs, generated indexes, and dirty worktree state as volatile. Start with metadata/summary evidence; do not flood context with broad reads.

<!-- handoff:approvals -->
## User decisions and approval boundaries

Already decided:
- {{USER_DECISION_1}}

Still requires user input or exact approval:
- {{USER_APPROVAL_1}}

Do not ask the user for facts recoverable safely from current project files or tools. Ask one concise grouped question only for material intent, ownership, destination, destructive impact, or permission that cannot be inferred safely.

<!-- handoff:verification -->
## Verification plan

- Primary checks: {{PRIMARY_CHECKS}}
- Safe fallbacks: {{FALLBACK_CHECKS}}
- Manual-only checks: {{MANUAL_CHECKS}}
- Unavailable checks must be reported as `BLOCKED`, never silently treated as passed.
- Record observable outputs without copying sensitive payloads into the handoff.

<!-- handoff:done -->
## Definition of Done

The transition task is complete only when:
- {{DONE_CRITERION_1}}
- {{DONE_CRITERION_2}}
- final privacy/scope checks pass;
- remaining approvals and blockers are explicit;
- exactly one next bounded scope is named.

<!-- handoff:output -->
## Required final report

```text
Verdict: READY | READY WITH EXPLICIT BLOCKERS | NOT READY
Completed:
- <change and evidence>
Verification:
- <check>: PASS | FAIL | BLOCKED — <observable result>
Privacy/scope:
- <bounded result>
Open approvals/blockers:
- <exact user action or missing prerequisite>
Next exact scope:
- <one bounded next step>
Git/state:
- <branch/history/staged/untracked summary; mutations not implied>
```
