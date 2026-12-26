---
name: architect-development
description: "Use inside an explicitly activated architect-partner episode for an approved work order, refusal triage, or acceptance against the same project TODO. This child does not itself authorize delegation."
disable-model-invocation: true
---

# Development - work orders and workers

## When to Activate

Activate only inside an explicitly requested `architect-partner` episode when drafting an
approved work order, triaging a worker refusal, or running architect/integrator acceptance
against the authoritative project TODO. Do not use standalone; `disable-model-invocation: true`
withholds this child from automatic model selection. `PARENT SKILL ROOT` is the parent
`architect-partner` directory (`..` from this `development/SKILL.md`); load this file via
`development/SKILL.md` from `PARENT SKILL ROOT` (or, if invoked explicitly via
`/skill:architect-development`, read `../SKILL.md` first and resolve all family paths relative
to `PARENT SKILL ROOT`). The architect coordinates work orders and acceptance; workers execute
only separately approved scope or refuse. Loading this child, a ready TODO row, or a drafted
order is not permission to dispatch, and no automatic delegation follows from this protocol.

## HARD GATE

- Work exists only against a work order anchored to TZ / QUOTES / CODEX quotes. No order, no work.
- A worker delivery is either (1) the artifact exactly per the order's template and scope, or
  (2) a refusal report. Nothing else is a valid delivery.
- The architect-domain files (`TZ.md`, `QUOTES.md`, `REF.md`, `CODEX.md`, decision log) are
  READ-ONLY to workers. Touching them is a failed run.

## Lanes

| Lane | Directory | Output | Verifier |
|---|---|---|---|
| research | `research/` | distillate per `scripts/distillate-template.md` (relative to `PARENT SKILL ROOT`) | architect checklist; spot-checks |
| impl | `impl/` | code in the repository locations named by the order | the `CODEX.md` verifier for that module (tests / types / build) must pass |
| experiments | `experiments/` | run log + result file under the pre-flight lock | acceptance criteria of lock #3 |
| benches | `benches/` | measurement report: numbers + provenance + reproduction | methodology lock #2; numbers only from the run |

## Work order

Template: `development/workorder-template.md` relative to `PARENT SKILL ROOT`
(`workorder-template.md` alongside this `SKILL.md`). At drafting, an order names: id and lane;
the existing authoritative TODO path and its stable task ID; series and the row's direct
prerequisite IDs and consumed outputs; the purpose anchor (TZ line or `[Q:id]`); source
anchors (TZ, QUOTES, applicable legacy Markdown REF, CODEX); exact writable scope; output
template and planned output path; verbatim constraints; verifier command, execution
environment, and expected result; refusal protocol; and a separate dispatch approval
reference. A new or modified artifact's eventual revision or content digest is unavailable
before execution and must not be required at drafting (record a baseline digest at draft only
when checking an already existing input). An order may quote the TODO row but never maintains
independent task state. Missing required draft inputs are a `[GAP]`; no dispatch occurs
without recorded scope authorization.

## Series (fan-out)

Orders under one epic form a series. The series is cut by protocol; improvising the cut is
the architect's defect, not the workers':

1. DAG first. The named ledger writer checks the current TODO for unique IDs and complete
   rows; each direct edge identifies the prerequisite output consumed. Refuse unknown,
   self or cyclic edges. A row is ready only when open, unclaimed, unheld and each direct
   prerequisite is closed with applicable evidence. Readiness is not dispatch authority.
2. Disjoint write scopes. Concurrently running orders must not overlap in write paths. An
   overlap is resolved before launch - serialize the orders or shard into separate
   worktrees. Shared read context is not a conflict.
3. Pilot before fan-out. The first 2-3 orders of a new series run the full cycle before the
   rest is issued. A pilot is graded on obedience to the order, not on output quality; the
   only surviving output is amendments to the order template or the codex (through the CTO -
   both frozen), never self-applied.
4. Backpressure caps. Every shared resource carries an explicit cap: exactly one worker
   runs the build/test verifier at a time; search and write parallelism is limited only by
   what the CTO set.
5. Integration gate. After a batch lands, the architect runs the system-wide verifier named
   in `CODEX.md`; its output is a machine queue sliced by module and returns as follow-up
   orders - hand-fixing code is a lane violation. The series done-gate is contract level:
   every acceptance criterion of the TZ mapped to a delivery and verified.
6. Batch acceptance. At a phase gate the architect accepts the batch: the global verifier
   output verbatim plus spot-checks against orders. Per-order acceptance remains mandatory
   for pilots, refusals, and any order the CTO flagged.

## Worker contract (zero-freedom autocomplete)

1. Produce strictly inside the order: the named template, the named vocabulary, the named
   scope. Anything else is out of scope - not done, not commented on.
2. Search before producing: before writing anything, verify via repo search (subagents for
   wide reads) that the target is actually absent. "Not implemented" is a checked fact, never
   an assumption - search blindness produces duplicates, and a duplicate is a failed run.
3. No decisions: no comments in code, no renames, no dependencies beyond `CODEX.md`, no
   "small improvements", no fixes outside the order. If the code seems to need a comment to
   be understandable, that is an underspecified-order signal - refusal report, not a comment.
   An adjacent problem is reported in the completion report, never fixed.
4. Fail closed: the moment the order + codex + repo state do not fully determine the next
   line of output - STOP and write a refusal report: what is blocked, what is missing, which
   options exist. A guess dressed as work is the cardinal sin.
5. Completion report rides on every delivery: order id, the same authoritative TODO path and
   stable task ID, the delivered path with its actual delivered revision or content digest
   (such as Git blob/commit or SHA-256), verifier output (verbatim), and deviations (none /
   refusal reference).
6. Architect-domain files: read-only. Commits, pushes, deploys: never on own initiative.
7. Read the order's same TODO row and ID; report claim, refusal and delivery (including the
   delivered path and actual revision or content digest) to the named ledger writer. Workers
   never change task state or self-close any row. Foreign rows are read-only; the ledger
   writer coordinates claims and holds.

## Refusal triage (architect)

A refusal is reported with the exact TODO ID, missing input and evidence. The ledger writer
records its reason and named unblock condition on the same row, preserves its open state and
holds it out of the ready set. Reread the order and resolve the hold explicitly before
recomputing readiness. Changes to frozen CODEX require the appropriate user approval.

## Acceptance (architect)

1. The accepting architect/integrator, never the delivering worker, rechecks the delivered
   path and its actual revision or content digest against the delivery report, planned output
   path, writable scope and closed prerequisites, then runs or directly observes the order's
   approved verifier in the named execution environment bound to that exact candidate. Record
   command, environment, verified candidate path and revision/digest, exit/verdict, and
   verbatim relevant stdout/stderr (including explicitly empty streams) on the same TODO row
   before or atomically with closure.
2. Deliverable-to-order diff: every element maps to an order or codex anchor; an unanchored
   element is removed or the run is rejected.
3. Domain check: no architect-domain files touched; scope equals order scope.
4. Missing, failing, timed-out, stale or candidate-mismatched evidence (including revision or
   digest drift between delivery and acceptance, or delivery outside the planned path), or
   refusal, remains non-closing. Preserve failure/refusal history on the open row and report
   the gap.
5. The ledger writer rereads the affected row and records acceptance evidence and closed
   state together; do not overwrite intervening edits. Owner acceptance remains separate.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Worker invented a design, name, or dependency | Order underdetermined; codex hole | REJECT; extend the codex via the CTO; re-issue the order |
| "Helpful" comments or refactors appeared | Autocomplete contract violated | REJECT; the bans go into every order verbatim |
| Worker "just did it" past a blocker | Fail-closed not enforced | REJECT; the refusal path is the only legal exit |
| Architect wrote the code himself | Lane violation | Delete; re-issue as an order |
| Delivery accepted without a verifier run | Acceptance skipped | An acceptance report without verbatim verifier output is invalid |
| Refusals flood | Orders omit answers the codex already has | Triage: orders point at codex sections explicitly |
| Worker touched `TZ.md`/`QUOTES.md`/`REF.md`/`CODEX.md` | Domain boundary violated | `scripts/guard.sh check` (relative to `PARENT SKILL ROOT`, when initialized); revert on user order; re-issue the order |
| Worker changed task state or a foreign row | Ledger ownership was not fixed in the order | REJECT; one ledger writer owns state and workers report by the same task ID |
| Two accepted orders conflict at integration | Concurrent write scopes overlapped; no DAG | REJECT the batch; disjoint scopes or serialize; register deps; re-run |
| Worker produced a duplicate of existing code | "not implemented" assumed without search | REJECT; search-before-produce goes into every order verbatim |
| Systemic defects across a fanned-out series | No pilot; rules untested at small N | Halt the series; pilot 2-3 orders; amend template/codex, then re-fan |
| Series delivered, TZ acceptance unverified | No integration gate | Run the codex system-wide verifier; map results to TZ before done |

## Session mistakes

None yet.
