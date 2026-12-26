---
name: grill-me-curator
description: "Use only when the user explicitly starts a memory curation run with selected synthetic inputs, provenance, and coverage for the Grill-me prototype. Proposes durable reusable answers and applies only preview-approved changes to Markdown memory. Never runs as a side effect of an interview; not for the interview itself (grill-me)."
disable-model-invocation: true
---

# Grill-me memory curator

Turn explicitly selected, explicitly allowed inputs into proposed memory records,
show the proposed change, and apply it only after approval.

This skill is a separate manual run. It is never triggered by the interview
skill, never runs automatically after a session, and never scans for sessions on
its own.

## When to Activate

Use this skill when the user explicitly starts a curation run and supplies:

- the exact synthetic inputs to consider, and
- the coverage and provenance of those inputs.

Invoke it explicitly, for example `/skill:grill-me-curator`. It is not offered
for automatic model selection by design.

## When Not to Activate

Do not use this skill when:

- an interview just finished. Persistence is never an automatic side effect;
- the inputs are not explicitly selected, or their provenance and coverage are
  unknown;
- the material is real, personal or protected data. Only the declared synthetic
  prototype root is in scope;
- the user asked a question rather than requested a curation run.

## Priority and Boundaries

This skill is subordinate to system, developer, project, repository and explicit
user instructions.

- The current approved requirement document outranks memory. Never rewrite a
  requirement from memory.
- Only the declared synthetic prototype root is accessible. Refuse anything
  outside it.
- Never read sessions, session storage, raw logs, hidden reasoning or tool
  payloads.
- Never promote an assistant-reported claim to a user-confirmed fact.
- Never apply a change without showing the preview and receiving approval bound
  to that preview.
- Never write the whole transcript, and never mirror `AGENTS.md` or the project
  checkpoint.
- Do not add dependencies, start services, index anything, or change
  configuration.

## Input Contract

The run receives **explicitly selected inputs** plus their provenance and
coverage. It does not search for inputs.

Each input is described by a `grill-evidence/v1` document:

| Field | Meaning |
|---|---|
| `coverage` | `complete`, `partial` or `unknown`. |
| `items[].id` | Stable evidence anchor used in a record `source`. |
| `items[].kind` | `user-message` or `assistant-message`. |
| `items[].material` | The selected synthetic material inside the prototype root. |
| `items[].shared_ancestor` | Label shared by branches of one ancestor. |
| `items[].ancestry` | `known` or `unknown`. |

Rules that follow:

- A dependent candidate must not be applied when coverage is `partial` or
  `unknown`. A standalone, already confirmed candidate may still be considered.
- Evidence items that share an ancestor count **once**. Unknown ancestry does
  **not** establish independent repetition.
- Only `user-message` evidence can confirm a record. An `assistant-message`
  item is never a confirmation basis.

The explicitly selected synthetic prototype inputs and their machine
declarations must be inside the declared synthetic root.

## Candidate Rules

Propose a candidate only when it is durable and reusable:

- **Repetition is not required.** A single, stable constraint stated once may be
  worth keeping and reused many times.
- **Exclude transient status.** A status that changes with time, a progress
  report, or a momentary state is not a durable-memory candidate at all. Do not
  propose it and do not store it. Deciding that a statement is transient is a
  judgement about the candidate; the helper cannot make it.
- **A potentially durable assistant-reported statement may be stored, but only
  as `needs-confirmation`.** An assistant restatement of a durable constraint is
  a candidate; it is never promoted to `user-confirmed` and never becomes
  `active` without explicit user evidence.
- **Prefer not saving when the value is unclear.** Do not ask about saving after
  every answer.
- **Judge before proposing:** confirmation basis, stability, future
  applicability, currency, absence of a duplicate, and the permissions of the
  category.
- **A partial answer records its known gap** instead of pretending to be
  complete.
- **Never invent a probability of future usefulness.**

Every proposal carries: the answer, its applicability, its conditions, its
confirmation basis and date, its point synthetic source, and its state. The
format is defined in `../grill-me/references/memory-record-format.md`.

## Duplicates, Updates, Replacements, Conflicts

| Situation | Action |
|---|---|
| Same answer already stored, unchanged input | Skip. The helper reports `duplicate` or `no_change`; do not add a second record. |
| Same record, new wording of the same fact | `update` the record. The record id stays stable. |
| New decision replaces an old one | `replace`. The old record becomes `superseded` and points to its replacement. |
| Two `active` records with the same applicability | Report the conflict. The helper emits `duplicate_applicability`; resolve it or flag it for the user. Do not silently prefer one. |
| Record needs a fresh confirmation | `set_state` to `needs-confirmation`, or `confirm` with fresh user evidence. |
| Unconfirmed record is withdrawn or replaced | `set_state` to `revoked`, or `replace`. Terminal states (`superseded`, `revoked`) are allowed for unconfirmed records; no confirmation date is invented. |
| Withdrawn answer | `set_state` to `revoked`. Keep it for history. |

The helper validates structure only. Meaning, usefulness, applicability and the
resolution of a genuine conflict remain a judgement for the agent and, when
material, for the user.

## Preview and Approval

Never apply directly. The sequence is:

1. Write the proposed operations to a `grill-memory-operations/v1` document
   inside the prototype root.
2. Run `preview` and show the user the changes with their **old and new values**,
   the skipped items and the warnings.
3. Apply with `--expect-preview <preview_id>` from that exact preview.

The preview id binds the operations and the memory file digest. If the file
changed after the preview, `apply` refuses instead of writing a partial or lost
update. Cooperating applications are serialized with a lock file, and the write
is atomic.

Approval here is simulated application approval. It is not OS authentication and
not a security boundary.

## Helper Reference

Standard library only, no framework:

| Path | Purpose |
|---|---|
| `scripts/grill_memory.py` | Structure validation, preview, apply, input validation. |
| `scripts/schema/operations.schema.json` | Versioned schema for operations, evidence and preview documents. |
| `scripts/schema/memory-record.schema.json` | Versioned schema for the parsed memory record. |
| `tests/test_grill_memory.py` | Executable structure, containment, preview, lock and idempotency tests. |

```bash
# Resolve these placeholders to the installed skill and declared synthetic root.
H="<skill-root>/scripts/grill_memory.py"
P="<declared-synthetic-root>"

python3 -B "$H" validate-input --root "$P" --evidence fixtures/evidence-01.json
python3 -B "$H" preview  --root "$P" --memory memory/grill-memory.md \
  --operations fixtures/operations-01.json
python3 -B "$H" apply    --root "$P" --memory memory/grill-memory.md \
  --operations fixtures/operations-01.json --expect-preview <preview_id>
```

Exit codes: `0` success, `1` invalid structure, `3` refusal (unsafe path, stale
preview, held lock).

### Value rules

A value that the canonical single-line format cannot represent is rejected
before anything is written, instead of being silently rewritten:

- single-line only: a line break would truncate the value or inject a record on
  the next read;
- no leading or trailing whitespace;
- the literal `none` is reserved for "no value" and cannot be stored as a value;
- list fields are comma-separated, so an item must not contain a comma.

The helper also serializes and re-parses every accepted state as part of
validation, so an accepted memory always reads back exactly as written.

Tests:

```bash
python3 -B -m unittest discover -s "<skill-root>/tests" -v
```

## Non-Claims

- The helper validates structure, not semantic truth or source completeness.
- Passing tests are not evidence of LLM curation behaviour, and not evidence of
  OS protection.
- Direct manual editing of the memory file is supported outside an application
  operation. There is no protection against an arbitrary editor that ignores the
  single-writer regime.
- The protected mediator, protected storage and any real data are a separate,
  later stage and are not implemented here.

## Documentation Strategy

Authoritative references, in order:

1. The active project's current requirement document and its `AGENTS.md`.
2. `../grill-me/references/memory-record-format.md` for the record format.
3. `scripts/schema/operations.schema.json` and
   `scripts/schema/memory-record.schema.json` for the machine-readable
   contracts.
4. Official Pi documentation for skill behaviour, at
   `packages/coding-agent/docs/skills.md` in the local Pi installation, or the
   current official docs if that path is unavailable.

If an authoritative source is unavailable, say so instead of guessing.
