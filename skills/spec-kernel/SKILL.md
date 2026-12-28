---
name: spec-kernel
description: "Use before non-trivial implementation, an under-specified or raw feature request, or domain-standard work (games, protocols, algorithms, new UIs, APIs, schemas, migrations, concurrency, risky refactors) to discover bounded references and pin scope, invariants, failure modes, and measurable acceptance. Not for routine one-line edits or writing the project backlog."
---

# Spec Kernel

A compact specification workflow for non-trivial implementation tasks. It prevents vague requirements, scope creep, hidden assumptions, and untestable completion claims while staying small enough for surgical coding.

## When to Activate

Use this skill before:
- implementing a new module, algorithm, service, adapter, or data transformation;
- changing public APIs, schemas, migrations, persistence, concurrency, security, or build behavior;
- refactoring logic where regressions or edge cases matter;
- adding tests for ambiguous or failure-prone behavior;
- choosing between multiple implementation approaches with different tradeoffs.

Do not use for trivial one-line edits unless the user asks for a mini-spec.

## Documentation Strategy

Use verified sources in priority order:
- active runtime/project instructions and existing README/design docs/specs/tests;
- OMP-native `find`/`grep`/`lsp` or configured bounded indexed retrieval when host rules require it, followed by targeted native `read` before editing;
- domain specifications and standards (RFC, MDN, WCAG, official domain guidelines) whenever the task implements an established domain -- even on a vanilla stack with no third-party libraries;
- Context7 (if mounted) or official documentation for third-party APIs;
- 1-2 high-quality OSS reference implementations or visual/UX references when requirements are under-specified.

Do not assume domain-specific source paths, capability registers, or test layouts exist. Discover the local layout boundedly and adapt to it.

## Priority and Boundaries

This skill is subordinate to system, developer, project, repository, and explicit user instructions.

Hard boundaries:
- Do not create broad architecture documents or project-wide plans unless requested.
- Do not force TDD when the host project lacks a test harness; define a safe fallback verification instead.
- Do not add dependencies, run installs, mutate databases, change global config, or broaden scope without approval.
- Do not edit from cached/indexed lines; verify current disk state with targeted `read` before mutation.
- Stop after 2 failures with the same root cause and report the diagnostic tri-tuple.

## Reference Discovery (Phase 0)

Run this bounded step before locking the mini-spec whenever the prompt is raw/under-specified, creates a new app or UI, or implements an established domain (game rules, protocol, format, algorithm, accessibility/UX pattern, or unfamiliar API).

- **Escape valve:** Skip only for small local edits where existing repository code is the sole authority, and record `no-reference: local-pattern` in the spec. No tag means no exception.
- **Layered search (budget: up to 3 sources; stop once acceptance invariants are clear):**
  1. Local repository patterns, specs, and tests.
  2. Authoritative domain standard or specification (RFC, MDN, WCAG, official domain guideline) -- required even when using vanilla HTML/CSS/JS or stdlib.
  3. Official library/API docs (Context7 if mounted, else targeted official docs via `web_search`/`read`).
  4. 1-2 vetted OSS reference implementations (inspect architecture and edge-case invariants only; never copy code blindly or ignore licenses) or visual/UX references for new UIs.
- **Ground the contract:** Map non-trivial acceptance criteria to their source URL/standard; if no authoritative source is found, label `[from memory]`.
- **Decision fork:** If one dominant standard exists, adopt it directly and name it in one line. Ask the user (`ask`) only when references expose materially different directions (visual style, architecture, scope tradeoff) with 2-3 options and a recommended default.

## The 4-Part Mini-Spec

Before coding, write or internally establish a compact spec of 10-30 lines. Share it when the task is non-trivial, risky, or ambiguous.

```text
1. Boundary
   - Inputs: types, required fields, valid ranges, units, trust level.
   - Outputs: return type, side effects, persistence, emitted events/files.
   - Out of scope: what this change explicitly will not do.

2. Invariants
   - Required correctness properties.
   - Error handling and failure modes.
   - Performance/resource constraints if relevant.
   - Security/privacy constraints if relevant.

3. Acceptance Criteria
   - Happy path behavior.
   - Edge cases: empty, None/null, invalid, duplicate, boundary values, NaN/Inf if numeric.
   - Backward compatibility expectations.
   - Observable artifact or command that proves success.

4. Verification Plan
   - Primary targeted test/check.
   - Lightweight fallback if the runner/tool is absent.
   - What will be reported if verification cannot run safely.
```

## Execution Workflow

```text
1. Preflight -> 2. Draft Mini-Spec -> 3. Surgical Implementation -> 4. Verify Acceptance
```

### 1. Preflight

- Identify the smallest file/module surface likely affected.
- Use bounded search/retrieval before broad reads.
- Inspect existing tests, nearby code style, and public interfaces.
- Ask the user if scope, destructive impact, external services, credentials, or ownership are unclear.

### 2. Draft Mini-Spec

- Keep it compact: 10-30 lines for normal tasks, up to 50 only for high-risk work.
- Prefer measurable statements over prose.
- Include explicit out-of-scope items to prevent overengineering.
- If third-party APIs are involved, verify signatures/docs before locking the spec.

### 3. Surgical Implementation

- Implement the smallest change that satisfies the spec.
- Prefer editing existing cohesive locations over inventing new abstractions.
- Add or update targeted tests only when appropriate for the repository and task.
- Preserve unrelated behavior and local user changes.

### 4. Verify Acceptance

Use the narrowest meaningful check:

| Situation | Primary check | Fallback |
|---|---|---|
| Python module | `pytest -q <targeted-test>` | `python3 -m py_compile <file.py>` |
| Node/TS module | existing targeted test or `npx --no-install vitest run <target>` | `node --check <file.js>` / `npx --no-install tsc --noEmit` |
| Rust/Go | targeted `cargo test` / `go test ./<pkg>` | `cargo check` / `go vet ./<pkg>` |
| Config/Markdown | project validator/schema check | targeted readback/manual structural check |
| No harness | direct minimal sanity check | explain limitation |

Do not install missing tools automatically. If verification is unsafe or unavailable, report exactly what was and was not verified.

## Context Economy Rules

- Do not paste large specs, full diffs, or whole files into the final answer.
- Start with summaries/statistics before deep reads.
- Use `read` with offsets/limits for exact sections.
- Keep acceptance criteria observable and minimal.
- Avoid duplicating the same constraints across spec, code comments, and final response unless needed.

## Output Format

For non-trivial tasks, use:

```text
Spec Kernel:
- References: <standard/source URLs, [from memory], or no-reference: local-pattern>
- Boundary: <inputs/outputs/out-of-scope>
- Invariants: <correctness/failure/resource/security>
- Acceptance: <happy path + edge cases + observable proof>
- Verification: <primary check + fallback>
```

After implementation, summarize:

```text
Done: <result>
Changed:
- <path>: <why>
Verification:
- <command/check>: PASS/FAIL/SKIPPED - <observed result or limitation>
```
