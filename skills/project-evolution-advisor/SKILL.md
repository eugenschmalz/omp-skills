---
name: project-evolution-advisor
description: "Use for optimization reviews, milestone retrospectives, repeated friction, measurable bottlenecks, or a user-requested scout to find product, architecture, performance, reliability, privacy, and workflow opportunities. Discovery is advisory only, never authorizing implementation. Not for module boundaries/ADRs (architecture-spine), implementation (code-craftsman), or unprompted refactoring."
license: MIT
compatibility: OMP/Pi with native read/edit/bash/find/grep/lsp tools; project-local code/doc indexing is optional and approval-gated. Third-party documentation research requires current official sources when relevant.
---

# Project Evolution Advisor

Find worthwhile improvements without inventing work, crossing project boundaries, or presenting unmeasured claims as facts. This is an advisory workflow: discovery does not authorize implementation.

## When to Activate

Use this skill when:
- the user asks for opportunities, optimization, performance, reliability, cost, architecture, or workflow recommendations;
- reviewing a milestone, incident, recurring defect, or development session;
- an observed pattern has a concrete potential bottleneck, such as repeated I/O, excessive allocation, unbatched requests, slow queries, large context retrieval, flaky tests, or manual repetition;
- an existing architecture decision, capability gate, or constraint may block a valuable next step.

Do not activate unprompted during a focused bug fix, narrow review, or routine edit. At most, make the host-approved minimal opportunity capture after the primary task is complete; never start an optimization or broaden the task autonomously.

## Priority and Safety Boundaries

This skill is subordinate to system, developer, project, repository, and explicit user instructions.

- Operate only inside the exact trusted project root. Do not inspect, write to, index, or synchronize a parent, sibling, private workspace, or unrelated project.
- Discovery is read-only. Implement, benchmark, dependency, configuration, migration, service, network, or Git changes require separate explicit user approval and the host workflow.
- Respect architecture, readiness gates, privacy/data handling, API/network restrictions, budget limits, and external-system controls before proposing an experiment.
- Do not read credentials, raw sensitive data, `.env`, `.ssh`, keychains, personal documents, or production payloads to find opportunities.
- Do not install packages, enable watchers, start services, call external endpoints, or create background processes as part of discovery.
- Use configured project-local code/doc indexing only when explicitly approved. Never index, reindex, broaden a root, add a corpus, or enable watchers without explicit approval.
- Protect unrelated staged, unstaged, and untracked work. Do not commit, push, broadly stage, or run destructive Git/filesystem commands.
- Stop after two failures with the same root cause; report the command/tool, relevant error, hypothesis, and safest next step.

## Evidence and Scope Protocol

### 1. Establish the Constraint Ledger

Before judging an opportunity, identify only the relevant current evidence:

1. effective host rules and explicit user scope;
2. architecture documents, accepted ADRs, capability/register/specification files;
3. current code, tests, manifests, metrics, logs that are safe to inspect, and reproducible local behavior;
4. current official documentation or Context7 for third-party claims.

Record:

```text
Target: <exact subsystem or workflow>
Observed evidence: <path, command result, metric, or reproduced behavior>
Constraints: <privacy/gate/API/budget/scope>
Baseline: <measured value, or absent>
Hypothesis: <causal mechanism, not a promised improvement>
```

If the project has no authoritative contract or baseline, classify the idea as `hypothesis` or `unknown`; do not turn a current coding pattern into policy.

### 2. Retrieve Progressively

For multi-file exploration, follow host retrieval policy first:
- use OMP-native `find`/`grep`/`lsp` (or probe configured approved project-local index tools and coverage/freshness when host rules require it);
- retrieve outlines and exact symbols/sections before broad native reads;
- verify exact current disk state before proposing a code change;
- if retrieval is unavailable, use bounded native `rg`, `find`, and targeted `read`.

Start with metadata, summary, or bounded searches. Avoid full recursive dumps, unconstrained diffs, or whole-file reads when a narrow section proves the point.

### 3. Separate Findings from Actions

Classify every candidate:

- **Observed opportunity:** a measured/reproduced bottleneck with a safe candidate remedy.
- **Validated opportunity:** a measured comparison or authoritative source supports the remedy in this context.
- **Hypothesis:** plausible but lacks a baseline, applicability proof, or accepted experiment.
- **Rejected:** conflicts with constraints, has insufficient expected value, or is already covered.

A recommendation to adopt a library, tool, index, background worker, cache, network API, or service is never self-executing.

## Opportunity Areas

Assess only areas relevant to the host project:

| Area | Evidence examples | Safe candidate directions |
|---|---|---|
| Product / architecture | repeated boundary violations, duplicated ownership | clarify contract, move orchestration to owner, ADR-backed seam |
| Compute / memory | profiler result, allocation count, reproducible slow path | algorithm/data-structure change, streaming, bounded batching |
| Storage / I/O | query plan, file count, cache miss rate, measured reads | indexes, query shape, incremental work, format only if justified |
| Network / external APIs | request count, latency, rate-limit evidence | batching, backoff, caching, provider feature; only if host permits network |
| Reliability / testing | flaky failure, absent regression test, error rate | deterministic fixture, focused test, validation gate |
| Privacy / security | unnecessary retention, unsafe diagnostics, excessive access | minimization, redaction, explicit ownership; never inspect secrets to prove it |
| UX / workflow | measured UI latency, repeated manual step, support evidence | async boundary, clearer contract, automation only with approval |
| Context / tooling | repeated bounded search friction, stale index evidence | approved local retrieval/index proposal, targeted scripts, documentation improvements |

Do not prescribe a technology from an example. The project's accepted stack, constraints, and actual measurement decide whether a direction is applicable.

## Quantification and Confidence Gate

Never fabricate percentages, cost savings, benchmarks, or causal certainty.

- **Measured:** report the baseline, method, sample/workload, environment, and observed delta.
- **Derived:** show the formula and inputs, such as `requests_before - requests_after` or `bytes_read_before / bytes_read_after`.
- **Documented:** cite the exact official source and state why it may apply.
- **Hypothesis:** give no numeric gain; state the test required to validate it.

Confidence is evidence quality, not optimism:

| Confidence | Minimum support |
|---|---|
| High | reproducible local measurement or directly applicable authoritative evidence |
| Medium | sound mechanism plus bounded experiment plan; no local measurement yet |
| Low | incomplete evidence, changing external conditions, or untested assumption |

Do not average confidence values or convert weak evidence into a precise percentage.

## Read-Only Scouting Workflow

```text
Preflight -> Bounded Observation -> Constraint Check -> Triage -> Opportunity Card -> User Decision
```

### 1. Preflight

Confirm exact root, task scope, active constraints, and whether the user requested discovery only or also an approved experiment/implementation.

### 2. Bounded Observation

Inspect the smallest relevant code, test, documentation, metric, or workflow section. Use synthetic/redacted fixtures for sensitive-data systems. Capture current state before suggesting a change.

### 3. Constraint Check

Reject or defer candidates that require prohibited network access, sensitive data, new dependencies, privilege, background services, unapproved state changes, or an architecture/gate transition outside scope.

### 4. Triage

Rate:
- **Impact:** high / medium / low, grounded in the affected metric or risk;
- **Effort:** quick win / targeted task / architectural change;
- **Reversibility:** easy / bounded migration / hard-to-reverse;
- **Confidence:** high / medium / low under the evidence gate.

### 5. Opportunity Card

```text
[Opportunity] <short title>
- Area: <relevant area>
- State: observed | validated | hypothesis | rejected
- Evidence: <bounded source/measurement>
- Constraint check: <applicable safety/architecture result>
- Recommendation: <smallest safe next step>
- Expected effect: <measured/derived result, or validation metric>
- Effort / reversibility / confidence: <values>
- Risk / trade-off: <specific downside>
- Decision: record | run approved experiment | implement as separate task | skip
```

### 6. Capture and Handoff

Do not write during discovery unless an applicable host rule explicitly requires a lightweight capture or the user asks to record it. When capture is authorized:
- write only a concise, redacted opportunity summary to the existing project-designated note;
- never include secrets, raw user data, internal prompts, credentials, or unverified numerical claims;
- do not create folders, templates, indexes, or a new knowledge system just to store an idea.

An approved implementation must become a separate scoped task and follow the host's spec, coding, architecture, research, and verification rules.

## Approved Experiment Protocol

Only after explicit approval and constraint review:

1. define the baseline, acceptance threshold, workload/fixture, and stop condition;
2. use the smallest isolated, reversible experiment under an approved project location;
3. use synthetic or redacted input where data may be sensitive;
4. measure the same metric before and after under comparable conditions;
5. preserve the result, including a negative outcome;
6. propose an ADR only when the measured change alters an accepted architecture/technology decision.

Never use a benchmark to contact production, mutate personal data, bypass rate limits, or enable a deferred feature.

## Failure Scenarios

### No Baseline

State `hypothesis`; propose the smallest safe measurement. Do not claim an improvement.

### Missing/Unapproved Index

Use bounded native retrieval and, if valuable, propose the smallest exact optional index scope. Do not index it.

### Proposal Conflicts with Host Rules

Reject it with the governing constraint and offer a compliant alternative or defer it.

### Measurement Fails

Try one changed hypothesis if safe. After the same root cause fails twice, stop and report the diagnostic tri-tuple.

## Final Checklist

- [ ] Exact project and task scope confirmed.
- [ ] Evidence and constraints recorded before recommendations.
- [ ] No sensitive data, secrets, prohibited network/service, or unrelated project was accessed.
- [ ] Claims are measured, derived, documented, or explicitly hypotheses.
- [ ] No optimization was implemented, installed, indexed, or enabled without approval.
- [ ] Capture, if any, was authorized, redacted, and project-local.
- [ ] Approved work is handed off as a separate scoped task with a verification plan.
