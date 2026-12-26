---
name: karpathy-guidelines
description: "Use when writing, modifying, debugging, reviewing, or refactoring code for careful surgical changes: surface assumptions, avoid overengineering, protect unrelated work, and verify with targeted checks. Not for full TDD module design (code-craftsman) or standalone post-session review (independent-work-review)."
license: MIT
---

# Karpathy Guidelines

Compact engineering guardrail for coding tasks. It prevents common agent failures: hidden assumptions, broad rewrites, speculative abstractions, stale cached edits, destructive Git use, dependency drift, and unverified completion.

## When to Activate

Use this skill when:
- writing, modifying, debugging, reviewing, or refactoring code;
- the user asks for careful, minimal, surgical, or low-risk implementation;
- requirements are ambiguous or architectural tradeoffs exist;
- a change touches tests, public APIs, schemas, configs, migrations, or build behavior;
- verification with tests, linters, compilation, or direct execution is needed.

For trivial typo/format-only edits, apply the same safety rules without ceremony.

## Priority and Boundaries

This skill is subordinate to system, developer, project, repository, and explicit user instructions.

Hard boundaries:
- Do not modify governing instructions, project settings, CI config, package manager config, or lockfiles unless the task requires it and the user/project rules allow it.
- Do not add third-party dependencies, run installs, change global config, or start/restart services without explicit approval.
- Do not use destructive Git/filesystem operations. Never run `git reset --hard`, `git checkout .`, `git clean -fd`, broad `git add .`, or equivalent destructive/bulk commands.
- Do not commit, push, rename/move files broadly, or reorganize directories unless explicitly requested.
- Protect unrelated staged, unstaged, and untracked work.
- Stop after 2 failures with the same root cause; report the command, stderr, hypothesis, and next safe option.

## The 4-Step Surgical Coding Loop

```text
1. Scope -> 2. Design Small -> 3. Edit Surgically -> 4. Verify & Report
```

### 1. Scope: Make the Problem Observable

Before editing, identify:
- **User goal:** the exact behavior to change or bug to fix.
- **Blast radius:** files, APIs, schemas, configs, migrations, generated assets, or docs likely affected.
- **Success criteria:** the smallest observable proof that the task is done.
- **Uncertainty:** ask before acting if requirements, ownership, destructive impact, or secrets are involved.

For multi-file/local architecture exploration, follow the active host retrieval rules first: use OMP-native `find`/`grep`/`lsp` or other configured bounded index tools when available, then verify exact files with native `read` before editing.

For third-party library APIs, fetch current docs first with Context7 or official documentation instead of relying on model memory. Respect tool restrictions; if retrieval is prohibited or unavailable, inspect permitted authoritative local documentation/source and state the limitation.

**Contract-first API check:** Before writing dependent implementation or mock fixtures, verify the smallest contract actually needed:
- For a local SDK/library, confirm the exact installed package/version and resolved entry point, then inspect the relevant exports/re-export chain and required signatures/return shapes in current declarations/source. Upstream docs alone do not establish the installed contract; do not assume internal paths are public API.
- For a remote API, establish the intended API version and relevant documented request/response schema. Reading the contract does not authorize a live request.
- Prefer existing static inspection over a new checker, driver, or test harness. If a required contract is absent, mismatched, or unverifiable, report the blocker/uncertainty before proceeding with code that assumes it; do not invent a mock to fill the gap.
- Use a minimal local smoke check only when execution and its side effects are permitted. Imports can execute code; network access, credentials, service starts, and mutations remain separately gated. When runtime checks are prohibited, report static evidence and explicitly mark runtime compatibility unverified.

### 2. Design Small: Prefer the Minimum Correct Change

- Apply YAGNI only after understanding the affected flow: solve the requested need, skip speculative features, and do not scaffold "for later."
- Prefer, in order: reuse existing project code; standard-library or native platform capabilities; an already-present dependency; then the minimum clear new code. Do not add a dependency for a few maintainable lines.
- Prefer clear direct code over generic frameworks, factories, dynamic registries, or speculative abstractions.
- Optimize for the smallest correct, maintainable solution, not the fewest lines or files. Preserve repository boundaries, readability, type contracts, required validation and error handling, and tests proportional to non-trivial risk.
- Match existing repository style, naming, error handling, and file layout.
- Keep new code local to the most relevant module unless the existing architecture clearly requires another location.
- Refactor only the code needed for this task. Avoid drive-by cleanup, import reordering, formatting churn, and unrelated renames.
- If multiple approaches are valid, choose the lowest-risk reversible option and mention the tradeoff briefly.

### 3. Edit Surgically: Verify Before Mutate

Use the smallest safe mutation path:
1. Locate the target with bounded search or indexed retrieval.
2. Read the exact current file/section before editing.
3. Use `edit` for precise changes with the smallest unique `oldText` anchor.
4. Use `write` only for new files or intentional full-file rewrites.
5. Remove only imports, variables, or helpers made obsolete by your own change.
6. Do not overwrite unrelated local changes. If the file has unexpected content, pause and reassess.

Patch hygiene:
- Keep diffs narrow and reviewable.
- Preserve public behavior except for the requested change.
- Avoid touching generated files unless the repository workflow requires regeneration and the user/project rules allow it.

### 4. Verify: Targeted Checks Before Reporting Done

Use the narrowest meaningful check permitted by the task for the touched artifact. Prefer existing project commands when execution is allowed. If unavailable or prohibited, use an allowed lightweight fallback and state the limitation; text-only work can use targeted readback. The commands below are options, not permission to execute them.

| Stack | Primary check | Lightweight fallback |
|---|---|---|
| Python | `pytest -q <targeted-test>` | `python3 -m py_compile <file.py>` or direct script sanity check |
| Node/TypeScript | `npm test -- --run <target>` / `npx --no-install vitest run <target>` | `node --check <file.js>` / `npx --no-install tsc --noEmit` |
| Rust | `cargo test <target>` | `cargo check` |
| Go | `go test ./<pkg>` | `go test ./<pkg> -run TestName` or `go vet ./<pkg>` |
| Shell | targeted command in dry-run/safe mode | `bash -n <script.sh>` |
| Markdown/config | project validator if present | syntax/schema check or targeted readback |

Post-flight checks:
- Confirm the command exit status and observable artifact/result, or the exact current content for read-only verification.
- For SDK/API changes, distinguish mock/unit checks, current-contract inspection, and runtime/integration checks. Passing mocked tests, syntax checks, or helper suites does not prove the real SDK exports or live API behavior; do not report integration complete while a required runtime acceptance check remains unverified.
- Use bounded diff/status inspection when practical, e.g. `git status --short` and a targeted diff/stat, not broad context dumps.
- If verification cannot run, explain exactly why and what was verified instead.

## Failure Mode Protocol

If a command, test, build, or tool fails twice for the same apparent reason:
1. Stop; do not retry blindly.
2. Report:
   - command/tool;
   - relevant stderr/result;
   - current hypothesis;
   - one safe next step or question.
3. Ask for guidance when the next step requires broader scope, installs, credentials, destructive changes, or policy approval.

## Review Checklist

Before final response, check:
- [ ] Did I answer the user's actual request, not a broader imagined task?
- [ ] Did I avoid unrelated files and drive-by refactors?
- [ ] Did I verify current disk state before mutation?
- [ ] Did I avoid unapproved installs, secrets, global config, destructive Git, and broad staging?
- [ ] For SDK/API work, did I verify the relevant current contract before dependent implementation and distinguish mocks from real integration evidence?
- [ ] Did I run the narrowest permitted useful verification or explain why not?
- [ ] Did I leave a concise, reproducible summary?

## Output Style

Keep the final answer concise and technical. Omit unrequested alternatives, feature tours, and design narration; retain material assumptions, trade-offs, verification, limitations, and any detail the user requested:

```text
Done: <one-line result>
Changed:
- <path>: <why>
Verification:
- <command/check>: <PASS/FAIL/SKIPPED and observed result>
Notes:
- <limitation or follow-up, if any>
```
