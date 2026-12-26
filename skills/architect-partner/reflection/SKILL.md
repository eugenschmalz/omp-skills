---
name: architect-reflection
description: "Use only when the user explicitly requests architect-partner reflection or quote compaction within an active architect-partner episode. Record confirmed lessons in an ordinary project lessons file and compact only specifically approved, embodied, unreferenced quotes."
disable-model-invocation: true
---

# Reflection - confirmed lessons and governed quote compaction

## When to Activate

Use only as a family-only child of an explicitly activated `architect-partner` episode, when
the user explicitly requests reflection or quote compaction. An imminent commit, a full quote
book, a ready TODO, or an earlier request does not activate this workflow. The parent of the
folder containing this file is `PARENT SKILL ROOT`; resolve it from this loaded file, not the
working directory. Use `scripts/quotes.sh`, `scripts/guard.sh`, and `scripts/check-links.sh`
relative to that root, only in a separately authorized target project scope.

## Evidence and authority gates

Only confirmed mistakes enter lessons: the user called the event a mistake, or a quoted canon
rule was demonstrably violated. Identify the actual event and its evidence. Never invent,
extrapolate, pad, or treat a style observation as a locked convention. Only a user-locked,
quote-anchored document pattern may be recorded as a convention. Default lessons and
conventions to an ordinary project lessons file authorized for this work, never an instruction
file. A proposed addition to `AGENTS.md` or another instruction file requires explicit current
owner approval of that exact addition and authorization under host rules; reflection approval,
a quote, or permission for another addition is insufficient. Leave unapproved additions as
proposals. Follow host rules for any permitted writes.

Use the existing authoritative project TODO and stable IDs, with one authorized ledger writer;
do not create or synchronize a second task store. A ready task does not authorize dispatch or
writes. Existing legacy `REF.md` may only be read and cited; separately authorized read-only
link verification is permitted, but REF creation, editing, import, and regeneration and all
SQLite REF operations are unavailable in this slice. No automatic delegation or follow-on run.

## Procedure

1. Within the user's explicit scope, review the relevant supplied session evidence in order:
   user corrections, observed canon violations, failed checks and rejected deliverables. Do not
   inspect private transcripts unless separately authorized. Identify only confirmed mistakes.
2. In the authorized ordinary project lessons file, record each supported mistake as one compact
   entry: `- <problem>. Real fix: <actual resolution>. Prevention: <specific check>.` Compare
   existing lessons first and merge a duplicate into the older entry without losing evidence;
   omit unsupported claims. Remove or reword an existing lesson only with the user's order,
   including any changes beyond the approved duplicate merge.
3. For each user-locked pattern, record a concise quote-anchored convention in that ordinary
   file, deduplicating against existing conventions. Present any instruction-file addition as an
   exact proposed text; do not apply it without the separate exact-addition approval and host
   authorization described above.
4. Compact quotes only when specifically ordered. For each exact ID, show its verbatim entry,
   evidence that its content already exists in a named high-authority artifact, and the explicit
   owner order covering that ID and its removal. Obtain an approval reference tied to that
   operation; an arbitrary nonempty string, generic reflection request, or guard log is not
   evidence of owner authorization. Verify the record and target content yourself before using
   the helper; the helper cannot authenticate the owner or judge embodiment.
5. The helper supports single-line numbered entries only. Before removal verify the exact entry
  and that there is no multiline continuation; otherwise stop. Arrange exclusive project
  quote/guard write custody and immutable REF from the first guard check through final
  acceptance; if this cannot be ensured, stop. The quote lock alone does not cover the
  separate guard approval. Run `scripts/guard.sh check` first with both `QUOTES.md` and
  `REF.md` protected. Use `scripts/quotes.sh DIR remove ID
   APPROVAL_REF` only for that authorized ID. It serializes quote writes, replaces the entry with
   a retired-ID marker, blocks known REF references, checks the candidate links and atomically
   replaces the quote book. The marker must be retained so later `next`/`add` never reuse the
   highest retired ID. Surviving IDs and text remain unchanged. Do not edit REF to make removal
   possible; retain any referenced quote and report it blocked. The helper cannot locate all
   possible semantic references: inspect the whole REF and other applicable anchors before
   removal, and stop if reference status is uncertain.
6. A zero exit from `remove` is **pending**, not acceptance. Immediately run
   `scripts/guard.sh approve DIR QUOTES.md APPROVAL_REF` with the exact operation reference;
   verify its success and that the log entry's old/new hashes match the exact pre-removal
   and post-removal quote book, run `scripts/check-links.sh DIR` and `scripts/guard.sh check
   DIR`, and verify unchanged REF bytes and the intended quote diff.
   Report success only when every step passes. On missing/failed approval or any later failure,
   report an incomplete operation, stop, and preserve evidence; do not claim success or blindly
   roll back over concurrent work. Reconcile under separately authorized scope.
7. Protocol-level observations may be proposed for the parent skill but never written there
   without the exact separate authorization applicable to that file. Leave work uncommitted by
   default. Each commit needs a separate current order covering its intended content; an earlier
   commit authorization or a reflection request does not authorize another commit.

## Quote-book intake

Record only project-important quotes that change a decision, design, or artifact; do not add
session flow commands, superseded questions, or chat noise. Intake discipline is the primary
control; compaction is conditional, not mandatory at every reflection.

## Failure modes and completion

- Unsupported lesson or convention: omit it or ask for evidence; do not invent.
- Duplicate lesson: merge into the older entry within approved scope.
- Referenced, ambiguous, unapproved, or not-yet-embodied quote: retain it and report the blocker.
- Failed link or guard check, missing approval, or interrupted sequence: stop and report pending;
  never describe a partial sequence as successful.
- Before completion, distinguish observed checks from policy judgments, list unapproved proposals,
  and confirm no unauthorized instruction-file write, REF mutation, delegation, or commit.
