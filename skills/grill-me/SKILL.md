---
name: grill-me
description: "Use when the user asks what is still blocking work, or an unresolved or outdated decision materially affects a software, research, or casework task. Resolve facts from current context and authorized sources first; ask only for remaining decisions, with proposed defaults. Not for storing memory automatically or running curation."
---

# Grill-me

Collect the smallest sufficient set of inputs needed to start or resume a
project, without interrogating the user about things that are already known or
that can be read from approved material.

The goal is fewer needless questions and honest visibility of material blockers.
It is not a guarantee that all unknowns are found, and not a claim of measured
efficiency.

## When to Activate

Use this skill when:

- work starts or resumes and required inputs are missing, partial or unclear;
- a request depends on a decision, constraint or condition that is not stated;
- a previous answer may be outdated, expired or contradicted by current material;
- the user asks what is still unknown, missing or blocking.

## When Not to Activate

Do not use this skill when:

- the task is clear and the needed answer is already in the current context;
- the missing fact can be read from an approved document or the repository;
- the user asked for a concrete action that is already fully specified;
- answering would require material outside the user's authorized task scope.

A simple request must not be turned into a mandatory questionnaire.

## Priority and Boundaries

This skill is subordinate to system, developer, project, repository and explicit
user instructions. The current approved requirement document of the active
project outranks anything found in memory.

- Never override a current approved requirement with a memory record.
- Never treat a memory record as a confirmed fact unless its confirmation basis
  and date support that.
- Do not silently resolve a conflict between memory and approved requirements.
- Personal or case-specific material is not prohibited merely because it is
  private. Use only what the user supplies or authorizes for this task, and only
  as needed. Do not repeatedly request an authorization already given.
- Local storage does not imply local model processing. Before retrieving
  sensitive material, respect the agreed provider/disclosure and redaction policy.
- Do not automatically store answers in reusable memory. A project brief may be
  written within an approved write scope; memory updates are a separate request.
- Do not read session storage, raw logs, or any protected source.
- Do not claim that a text rule is a technical protection.

## Resolution Order

Resolve the needed information in this order, and stop at the first sufficient
step:

1. **Current context.** If the answer is present and current, use it. Do not read
   memory again and do not ask.
2. **Approved relevant documents.** Read the smallest relevant approved document
   or verifiable fact. Prefer targeted reads over broad scans.
3. **Optional approved memory, only for a real remaining gap.** Use only a
   specifically authorized, task-relevant source and matching records. If no
   such source is approved, skip this step. Do not search for a memory system or
   use the synthetic prototype as a source of facts about a real project.
4. **A question about the missing material part.** Ask only what remains
   unknown, and only when the answer changes the outcome, the boundaries, the
   correctness, a material tradeoff or a risk.

Dependent questions come after their premises. Independent questions may be
combined. A partial answer leads to a question about the gap, not to a repeat of
the whole interview.

## Applicability, Confirmation, Freshness, Completeness

Before using a memory record, check all five:

| Check | Question | If it fails |
|---|---|---|
| Applicability | Does the record describe this project, task and scope? | Do not use it. |
| Confirmation | Is it `user-confirmed`, or only `assistant-reported` / `unconfirmed`? | Do not present it as agreed; ask. |
| Conditions | Are the recorded conditions still met? | Ask for the current value. |
| Freshness | Has the relevant approved material changed since the record was confirmed? | Re-verify against the current document. |
| Completeness | Does the record answer the whole question, or only part of it? | Ask about the missing part only. |

A similar-looking record does not close a question by itself. Age alone does not
prove a record is outdated. A record in `needs-confirmation`, or one whose
conditions have expired, requires a fresh confirmation before it is reused.

When memory and the current approved requirements conflict, the approved
requirements win, and the conflict is reported rather than asked about as an open
question.

## Asking

- Ask only about material unknowns. Prefer reading over asking.
- Never ask again what is already answered in the current context.
- Usually ask one to three high-impact questions at a time, fewer when enough.
  Do not require a complete questionnaire before the next bounded useful action.
- One question per missing decision; group only independent ones.
- State why the question matters when the reason is not obvious.
- Offer the assumption you would otherwise make, so the user can accept it.
- For environment setup, ask about the purpose, boundaries, location, and tools;
  do not require personal case documents before creating the workspace.

## Interview Budget

The agreed budget of the task bounds questions, rounds and work. It is set per
task, not by this skill.

- Do not ask for a formal interview budget unless the task needs one.
- Respect the budget; do not expand it silently.
- Before reaching the budget, prioritize the questions with the largest material
  impact.
- When the budget is exhausted and a material gap remains, stop and report that
  gap honestly. Do not continue asking, and do not fill the gap with a guess.

## Stop When

Stop as soon as any of these is true, and say which one applies:

1. **Sufficient.** The remaining unknowns cannot change the outcome.
2. **Stopped by the user.** The user declines or interrupts the interview.
3. **Blocked by access.** The missing material needs an access that is not
   available.
4. **Budget exhausted.** The agreed interview budget is used up.

In every case, report the unresolved material gaps instead of hiding them.

## Output

During the interview, output the next few questions and useful proposed defaults.
When sufficient or stopped, briefly state the agreed outcome, any material gap
or assumption, and the next action. Distinguish verified facts from proposals.
No status form, decision ledger, or transcript is required.

Do not produce a full transcript. Do not record every answer. Do not paste the
whole memory file into the answer.

## Memory Records

The existing synthetic memory prototype uses
`references/memory-record-format.md`. Read that reference only when working with
that prototype, not as a prerequisite for an ordinary interview.

Two rules follow from that format:

- A record marked `needs-confirmation` is not an agreed fact.
- A record whose `conditions` have expired needs a fresh confirmation.

Writing or updating reusable memory is not part of this skill. The prototype
curator is not a general-purpose store for real case data.

## Optional Prototype, Not an Interview Dependency

The interview works now with real projects, current conversation, and authorized
documents. It needs no memory helper, mediator, fixture, schema, or code.

Any optional memory-helper prototype remains synthetic-only and lives outside real project data:

- Memory file: `<prototype-root>/memory/grill-memory.md`.
- Synthetic fixtures: `<prototype-root>/fixtures/`.
- Prototype marker: `<prototype-root>/.grill-synthetic.json`.

Protected storage and an OS-level mediator are not implemented by that
prototype. This does not block interviewing; do not claim that this skill or a
Markdown rule provides technical isolation.

## Documentation Strategy

Authoritative references, in order:

1. The active project's current requirement document and its `AGENTS.md`.
2. `references/memory-record-format.md` only for the optional synthetic prototype.
3. Official Pi documentation for skill behaviour, at
   `packages/coding-agent/docs/skills.md` in the local Pi installation, or the
   current official docs if that path is unavailable.

If an authoritative source is unavailable, say so instead of guessing.
