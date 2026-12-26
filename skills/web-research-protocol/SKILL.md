---
name: web-research-protocol
description: "Use to resolve disputed or decision-critical claims across multiple web sources, or recover a noisy search with bounded iterations and a claim ledger. Not for a one-off lookup, library/API docs checks (deep-technical-research), a full controlled study (evidence-based-research), or JS-rendered page capture."
---

# Web Research Protocol

Resolve `SKILL_ROOT` to the installed directory containing this `SKILL.md`; use that path for scripts and references.
Deep-mode validator: `$SKILL_ROOT/scripts/scout-research-state.py`.

## When to Activate

Use this skill in Standard/Deep mode when a question needs contested, multi-source, or decision-critical web evidence, earlier searches returned noise, or a research loop must be bounded (numbered iterations, claim ledger, structural validator gate).

Trigger split: **Fast** one-lookup/navigational requests defer to `smart-search-triage` / direct `web_search`/`read` and do not open this skill; JS-rendered-shell capture mechanics defer to `dynamic-web-investigation` (this skill provides no fetch/render machinery). Quick pre-presentation checks stay with `verification-rule`.

Probe temp: set `SEARXNG_HEALTH_RUN_DIR` to an existing directory for temporary response files; the probe removes its own file on exit.

## HARD GATE
- Classify the request, identify essential questions, and finalize a plan before querying.
- A snippet is discovery only. Every accepted claim quotes an opened source, online or offline.
- Every iteration ends with one recorded transition: `continue`, `refine`, `recurse`, or `stop`.
- Recursion caps: depth 2, two child branches per iteration. Budgets: standard 2 iterations and 8 queries; deep 4 iterations and 16 queries. An exhausted budget ends in a report; never extend it silently.
- A refusal, below-floor score, or inconclusive answer is a verdict, not approval and not unavailability. Change evidence or narrow the question; after the attempt limit keep the finding OPEN.
- Record decisions and apply the transition rules consistently.

## Current state and prerequisites
Online work needs a search tool or configured search provider and a full-page reader. Python 3.10+ runs the validator and combined probe; Bash, curl, jq and mktemp run the SearXNG shell probe, which requires an existing `SEARXNG_HEALTH_RUN_DIR`.
Select a provider explicitly; never use an unknown or paid fallback without approval. Optional notes: `$SKILL_ROOT/references/searxng.md` and `$SKILL_ROOT/references/deepseek.md`.

## Decision rules

Prefer dated primary or official sources and independent publishers where needed. Keep
contradictory claims and refine the question if budget remains. Check final claims against
ledger excerpts and report unverified claims. Restart when the owner changes the question.

## Choose the depth
- **Fast** - one navigational lookup or one known document; defer to `smart-search-triage` / use `web_search`/`read` directly and do not open this skill.
- **Standard** - focused multi-source answer; 2 iterations, 8 queries, 2-8 sources, claim table in `synthesis.md`.
- **Deep** - contested or long-form analysis; 4 iterations, 16 queries, depth 2, `research.json`, validator.

## Iterations
State: `research.json` in deep mode; a claim table in `synthesis.md` in standard mode. Root question `R0`; essential questions `Q1..Qn`.

Each iteration `I<n>` runs five steps and then closes:
1. **Plan.** At most 3 queries, one per uncovered essential question; one concept per query. In `I1`, use the first planned query to check that the selected transport returns relevant titles.
2. **Search and status.** Record queries as `useful`, `empty`, or `irrelevant`. For failed transport, record the failure cause separately from the result status; failed transport does not show an absence of evidence.
3. **Admit and read.** Apply source admission rules. Open admitted pages and extract atomic claims with exact quotes and locators.
4. **Update the ledger.** Add sources, claims, contradictions, gaps, and confirmed dead ends. Close criterion: at least one ledger delta and every query has a status. An iteration that adds nothing is a failed iteration.
5. **Transition.** Record the decision: `continue` plans new queries; `refine` rewrites a failed query or switches to an authorized provider; `recurse` opens a child loop; `stop` goes to Termination.

A below-floor transition stops the iteration: report the uncovered question as a gap and keep the transition OPEN. Do not retry the same framing.

## Recursion
Recursion is a child loop for one material sub-question that the root scope requires.
- Spawn only when the recorded transition is `recurse`, depth is below the current cap, and fewer than two children opened in this iteration.
- Child identity `Q<parent>.<k>`, own 2-query share, one iteration, the same control map.
- Child return is exactly one of: a supported claim, an explicit gap, a contradiction. A child never returns `need_more`.
- The parent resumes at its transition with the child result in the ledger. A question cannot recurse twice; use `refine`.
- Depth 2 cannot spawn. Root depth is 0.

## Termination
Stop when any holds: every essential question has a supported claim or a recorded gap; no material sub-question remains; two consecutive iterations add no ledger delta; the budget is exhausted.

`done` requires every essential question supported and, in deep mode, validator `open_gaps: 0`. Otherwise report `need_more` with the exact gaps and the stop reason. A budget stop reports what was not covered and never extends itself.

**Offline or network disallowed.** Use supplied or otherwise authorized local copies only. Record each full document read as `direct` retrieval, retain the original URL when known, and note the local locator and actual coverage. Do not fabricate required ledger fields; if a required original URL is missing, report the structural limit separately from what the local material supports. With no adequate evidence, report `need_more` and name the missing sources. Do not probe providers or submit evidence to external review tools.

## Search discipline
| Rule | Do | Why |
|---|---|---|
| Length | 2-6 significant words | Long queries dilute ranking |
| One concept | One fact per query | Mixed intent returns mixed pages |
| Operators | `site:`, `-site:`, `"exact phrase"`, `after:YYYY`, `lang:en` | Engines parse them; DeepSeek forwards them |
| Escalation | Rewrite one concept or switch provider; do not page deeper | Relevance degrades with depth |

Use search terms appropriate to the topic and source language; add `after:` for prices, releases, and policy; request 10-20 results.

DeepSeek ranking fields are discovery hints, not evidence; a `summary` is a snippet until the page is read. Treat search, fetch and probes as potentially billable.

## Deep ledger
```json
{
  "version": 3,
  "task": {"query": "...", "mode": "deep", "as_of": "YYYY-MM-DD", "success_criteria": "..."},
  "questions": [{"id": "Q1", "text": "...", "essential": true}],
  "queries": [{"id": "R1", "question_id": "Q1", "method": "search", "text": "...", "goal": "...", "status": "useful"}],
  "sources": [{"id": "S1", "url": "https://...", "title": "...", "publisher": "...", "source_type": "primary", "published_at": null, "accessed_at": "YYYY-MM-DD", "query_ids": ["R1"]}],
  "claims": [{"id": "C1", "question_id": "Q1", "text": "...", "material": true, "requires_independent": false, "confidence": "high", "evidence": [{"source_id": "S1", "quote": "exact excerpt", "locator": "section/page"}]}],
  "contradictions": [],
  "gaps": [],
  "verdict": "done"
}
```
Enums: `mode` is `standard|deep`; `method` is `search|direct`; `status` is `useful|empty|irrelevant`; `source_type` is `primary|secondary|reference|community`; `confidence` is `high|medium|low`; `verdict` is `done|need_more`.

## Failure modes
| Symptom | Cause | Fix |
|---|---|---|
| An iteration closes without a recorded transition | The loop is uncontrolled | Record the decision before any further query |
| Recursion goes deeper than 2 | Budget leak | Close the child as a gap and return to the parent |
| A refusal is treated as approval | A verdict was misread | Keep the finding OPEN |
| The transition repeats the same framing | Brute force | Narrow the question or add evidence; stop at the attempt limit |
| Top results are topical noise | Sentence-like query or weak engine | Rewrite with operators or switch provider; mark `irrelevant` |
| Two sources share a publisher | Syndication counted as independence | Add an independent source or lower the claim |

## Session mistakes
None recorded.

## Scripts
| Script | Type | Purpose |
|---|---|---|
| `$SKILL_ROOT/scripts/scout-research-state.py <research.json> [synthesis.md]` | offline | Validate deep-mode artifacts without network access. |
| `$SKILL_ROOT/scripts/scout-web-search-health.py [--role ROLE] [--searxng-endpoint URL] [--probe-deepseek]` | optional | JSON health report; no network by default. `--probe-deepseek` requires `DEEPSEEK_API_KEY` and may bill. |
| `$SKILL_ROOT/scripts/scout-searxng-health.sh [endpoint] [query]` | optional | Probe an unauthenticated SearXNG JSON endpoint. Requires an existing `SEARXNG_HEALTH_RUN_DIR`. |
| `tests/test_web_research_protocol.py` | offline synthetic | Ledger and stubbed health probe regressions. |

## Self-check before yielding
- Triage, requirements, and the final plan precede query 1.
- Every iteration closed with a recorded transition.
- Recursion depth <= 2; each child returned a claim, gap, or contradiction.
- Budget respected; the report names the stop reason.
- Every material claim quotes an opened source.
- Every decision is supported by the recorded evidence.
- Deep mode `done`: validator `ok: true`, `synthesis_checked: true`, `open_gaps: 0`; otherwise report limitations.
