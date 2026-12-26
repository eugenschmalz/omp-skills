# Grill-me memory record format (synthetic prototype)

Canonical, versioned record format (`grill-memory/v1`) for an optional separate
memory-curation skill or prototype helper.

This document defines **structure**, not truth. Nothing here proves that an
answer is correct, useful, applicable or complete, and nothing here proves that
the cited source was read completely.

## Canonical Markdown layout

The memory file is one Markdown document. A fixed preamble is followed by one
`## GM-NNNN` block per record. Field values are single-line; the helper renders
`none` for an empty value and reads `none` back as empty.

```markdown
# Grill-me memory (schema: grill-memory/v1)

SYNTHETIC PROTOTYPE DATA ONLY. Fixture for the Grill-me synthetic prototype;
contains no user data. The project checkpoint document is not this database.

## GM-0001

- answer: Keep the Grill-me prototype helper on the Python standard library only; add no framework.
- applicability: Grill-me synthetic prototype helper and its tests
- conditions: none
- confirmation: user-confirmed
- confirmed_date: 2026-10-11
- source: fixtures/curator-input-01.md#ev-1
- state: active
- gap: none
- supersedes: none
- superseded_by: none
```

## Value rules

A field value must be representable in the canonical single-line form. The
helper rejects any value it cannot round-trip, before anything is written:

- **Single-line only.** A line break is rejected. If it were written, the next
  read would truncate the value, and a line that looks like a heading would
  inject an extra record.
- **No leading or trailing whitespace.** It would not survive the read.
- **The literal `none` is reserved** for "no value". It cannot be stored as a
  value, because it would read back as empty. Use different wording.
- **List fields are comma-separated**, so a list item must not contain a comma.

Serialization and re-parsing are part of validation: an accepted memory state
always reads back exactly as it was written.

## Fields

| Field | Required | Meaning |
|---|---|---|
| `answer` | yes, non-empty | One reusable answer or constraint, in one line. |
| `applicability` | yes, non-empty | Where the answer applies. Identical text on two `active` records is a structural conflict signal. |
| `conditions` | present | Conditions, limits or expiry context. May be empty. |
| `confirmation` | yes | `user-confirmed`, `assistant-reported` or `unconfirmed`. |
| `confirmed_date` | only for `user-confirmed` | `YYYY-MM-DD`. Rejected on any other confirmation basis. |
| `source` | yes, non-empty | Point synthetic source: `<relative material path>#<evidence id>`. |
| `state` | yes | `active`, `needs-confirmation`, `superseded` or `revoked`. |
| `gap` | optional | The explicitly recorded unknown part of a partial answer. |
| `supersedes` | optional | Comma-separated record ids this record replaces. |
| `superseded_by` | only for `superseded` | The replacing record id. Rejected on other states. |

## Invariants the helper enforces

1. Record ids match `GM-NNNN`, are unique, and stay stable across updates.
2. Only `user-confirmed` records may be `active`. An `assistant-reported` or
   `unconfirmed` record stays in `needs-confirmation`, or moves to a terminal
   state (`superseded` or `revoked`). It is never `active`, and it never gains a
   `confirmed_date`. Promotion is only possible through an explicit `confirm`
   operation that carries a `user-message` evidence anchor. An assistant
   restatement is never silently promoted.
3. `user-confirmed` requires `confirmed_date` and a declared evidence anchor of
   kind `user-message`.
4. `superseded` requires `superseded_by`; `superseded_by` on any other state is
   an error; `supersedes` and `superseded_by` must reference existing records and
   must not reference the record itself.
5. The source material path must resolve inside the declared synthetic root,
   must not use traversal, hidden segments or symlinks, and its anchor must be
   declared in a loaded `grill-evidence/v1` document.
6. Unknown fields and unrecognized lines inside a record block are errors.

## Structural signals, not semantic verdicts

The helper emits these as warnings. They mark a question for the curator or the
user; they do not decide it.

| Warning | Trigger |
|---|---|
| `duplicate_applicability` | Two `active` records share identical applicability text. |
| `needs_confirmation` | A record is not `user-confirmed`. |
| `partial_answer` | A record carries a non-empty `gap`. |
| `coverage_partial` / `coverage_unknown` | A loaded evidence document declares incomplete coverage. |
| `shared_ancestor` | Several evidence items share one ancestor and therefore count once. |
| `unknown_ancestry` | An evidence item has unknown ancestry and cannot establish independent repetition. |

## States

| State | Meaning |
|---|---|
| `active` | Currently applicable and user-confirmed. |
| `needs-confirmation` | Recorded, but not confirmed by the user; must not be presented as agreed. |
| `superseded` | Replaced by another record; kept for history. Allowed for unconfirmed records too. |
| `revoked` | Withdrawn. Kept for history. Allowed for unconfirmed records too. |

Age alone does not prove a record is outdated. An expired `conditions` value or
a stale `needs-confirmation` record means the record needs a fresh confirmation,
not that it is false.

## Manual editing

Direct manual editing of the memory file is supported outside an application
operation. A manual edit is a structural change only: it does not become a
confirmed fact by itself. A hand-added record needs either a confirmation basis
plus date, or the `needs-confirmation` state.

There is no protection against an arbitrary editor that ignores this
single-writer regime. The lock and the preview digest serialize cooperating
applications only.

## What this format is not

* Not the project checkpoint (`Memory.md`): that document tracks project state,
  not reusable answers.
* Not a transcript archive, not a second specification, not a mirror of
  `AGENTS.md`.
* Not protected storage: the protected mediator and OS-level access control are
  a separate, later stage and are not implemented here.
