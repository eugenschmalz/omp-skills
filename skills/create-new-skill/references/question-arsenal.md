# Question Arsenal — 35 Questions Across 7 Decision Readiness Blocks

Agent owns this arsenal. Ask the right question at the right phase; never dump all 35 at once.

Ask strategy (from greenfield & skill-creator):
- Phase 2 (Intake): Blocks A, B, C, G first — they define IKR.
- Phase 3 (Research): Block D when research reveals stack constraints.
- Phase 5 (Distrust Audit): Blocks E, F when audit finds safety/lifecycle gaps.
- One bounded batch per loop, 5-7 questions max. Each answer scored `resolved | delegated-default | blocking-unknown`.

---

## A Mission & User (Q-A1..A5)

- **A1** One-sentence outcome: what changes for the user when the skill succeeds? Who is the primary user (role, not name)?
- **A2** What is the single Ideal End Result sentence? (Function without cost/harm, testable: "user gets X without Y")
- **A3** What existing alternative (manual process, other skill, external tool) does this replace, and what must be strictly better?
- **A4** What language must the skill use (English for portable vs Russian/domain language)? Does IKR wording match it?
- **A5** What proves the skill is NOT needed — which nearby task should explicitly NOT trigger it?

Score `blocking-unknown` if A1 or A2 unanswerable.

## B Activation Contract (Q-B1..B5)

- **B1** Exact trigger phrases / file patterns / intents that must activate the skill (2-4 concrete examples)?
- **B2** Explicit non-triggers: 2-3 similar tasks that must NOT activate it — how to distinguish?
- **B3** Co-activation: which other skills may fire alongside this one? Any contradictory instructions?
- **B4** Discovery cost: should the skill be always discoverable or `disable-model-invocation` (slash-only)?
- **B5** What is the first user utterance that proves activation logic is correct?

Borrowed from skill-creator `## When to Activate` + auditor co-activation deadlock check.

## C Input / Output & Side Effects (Q-C1..C5)

- **C1** Concrete inputs: types, required fields, valid ranges, units, trust level (user-provided vs external)?
- **C2** Concrete outputs: return type, files created/modified, events emitted, observable artifact?
- **C3** State & persistence: does the skill own storage, cache, index, or is it stateless? Where is state stored?
- **C4** Side effects: filesystem / network / process / service behavior? Which are forbidden?
- **C5** Failure output: what does the skill do on invalid input, missing auth, network failure, empty result?

Maps to spec-kernel Boundary (inputs/outputs/out-of-scope).

## D Stack & Constraints (Q-D1..D5)

- **D1** Language/runtime and supported platforms (Linux/Mac/Win, Pi env) — any hard constraint?
- **D2** Dependencies: which libraries/APIs/services are allowed? Is network/install approved or forbidden?
- **D3** Tool assumptions: does host have `python3`, `npx`, `docker compose`, `gh`, `Context7`, `web_search`? What is fallback if missing?
- **D4** Performance/resource limits: expected latency, batch size, context window budget, storage cap?
- **D5** Compatibility: which Pi version / harness (Pi, Claude, Codex) must the skill support? Any portability warning vs hard error?

Escalate to Research Ladder if D2/D3 unknown — verify before drafting.

## E Safety & Privacy (Q-E1..E5)

- **E1** Does the workflow handle secrets, tokens, personal data, or private datasets? Which trust boundary applies?
- **E2** Which operations are destructive, privileged, or irreversible (delete, overwrite, push, deploy, pay)? What approval gate is required?
- **E3** Network egress: does the skill contact external APIs/services? Which domains? Is silent egress forbidden?
- **E4** Scope isolation: which directories are allowed vs forbidden (personal vault, sibling project, `.env`)?
- **E5** Redaction/retention: what must never be logged, stored, or copied (e.g., raw prompt, secrets)?

Any unresolved E1/E2 => `blocking-unknown`; the at-least-95-percent policy-confidence gate is not satisfied.

## F Lifecycle & Scope (Q-F1..F5)

- **F1** MVP v0.1: which 1-3 capabilities are testable now vs explicitly deferred?
- **F2** Who maintains the skill after v0.1 (user, agent, external maintainer) and what is the expected horizon?
- **F3** Debugging/research/scaling need: will the skill need logs, diagnostics, benchmarks, or human-operability aids?
- **F4** Cost-layer decision: prompt/discovery vs startup vs idle/service vs storage/index vs maintenance — retain-active / retain-disabled / defer / reject?
- **F5** Reactivation trigger: if deferred/disabled, what observable event (milestone, repeated task, regression threshold) will revive it?

Borrowed from skill-creator Lifecycle and auditor Cost-Layer Separation — prevents false minimalism.

## G Acceptance & Verification (Q-G1..G5)

- **G1** Observable proof that IKR is achieved: which command output, file, or user-visible result proves success?
- **G2** Edge cases to verify: empty, None/null, invalid, duplicate, boundary values, offline/auth failure?
- **G3** Backward compatibility: what existing behavior must NOT be broken?
- **G4** Primary verification command (targeted test/lint/compile) — what is it? Does runner exist in this project?
- **G5** Fallback verification if primary runner is absent: which lightweight syntax/compile/dry-run check substitutes, and what limitation must be reported?

Maps to spec-kernel Verification Plan + auditor Post-Flight Verification.

---

## Ask-When Guidance

| Phase | Priority blocks | Batch size | Example |
|---|---|---|---|
| 2 Intake | A, B, C, G | 5-7 | "Define IKR and 3 triggers before I research" |
| 3 Research | D | 2-4 | "Which API version should I target — v2 or v3?" |
| 5 Distrust Audit | E, F | 3-5 | "Does this touch secrets? What is deferred?" |
| 6 Fix Loop | Any remaining blocking-unknown | 1-3 | narrow follow-up only |

Rules:
- Offer evidence-backed defaults, label `proposed delegated-default`, never assume silence = approval for architecture/privacy/cost/destructive.
- After each batch, re-score A-G. If any `blocking-unknown` remains, do NOT draft — ask again.
- Stop after 2 identical unanswered questions with same root cause; report diagnostic tri-tuple.

## Integration with IKR Worksheet

Every answer refines the IKR worksheet line. If an answer contradicts the IKR, either narrow the IKR or narrow the scope — never keep both.
