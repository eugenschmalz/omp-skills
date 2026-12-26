---
name: verification-rule
description: "Use when validating a technical result or change, or before giving commands, URLs, code, config, paths, or technical instructions. Choose the narrowest safe check, such as a dry run, syntax check, or targeted test; say what was not executed or could not be verified."
---

# Verification Rule

Verify technical answers before presenting them, but never make verification more dangerous than the original task. Prefer bounded, non-destructive, headless checks; when safe verification is impossible, say so explicitly and provide the safest validated alternative.

## Documentation Strategy

This skill is self-contained. For tool flags, package commands, or service-specific verification modes, use local help, project documentation, Context7, or official documentation before recommending execution.

## When to Activate

Use this skill when:
- providing CLI commands, code snippets, URLs, ports, file paths, or configuration instructions;
- creating, modifying, debugging, reviewing, or refactoring artifacts;
- recommending dependency, service, database, Git, deployment, or environment changes;
- explaining how to reproduce, test, or validate a technical result.

Do not use heavy ceremony for trivial facts, but still avoid unverifiable claims.

## Priority and Safety Boundaries

This skill is subordinate to system, developer, project, repository, and explicit user instructions.

Hard boundaries:
- Do not execute destructive, mutating, privileged, credential-touching, network-install, global-config, or irreversible commands merely to verify them.
- Do not use `--yes`, `--force`, `--delete`, `--reset`, broad staging, or equivalent flags as generic verification helpers.
- Do not read secrets such as `.env`, `.ssh/`, `.npmrc`, cloud credentials, tokens, or keychains unless the user explicitly requests a safe, bounded secret-management task and governing rules allow it.
- Do not start/restart services, install packages, modify databases, run migrations, or change external systems without explicit approval.
- Stop after 2 failures with the same root cause; report the diagnostic tri-tuple instead of looping.

## Verification Decision Tree

Before sharing a technical instruction, classify it:

```text
1. Safe to execute locally?       -> run bounded headless check.
2. Mutating but has dry-run/check?-> run dry-run/check only.
3. Risky/destructive/external?    -> do not execute; verify syntax/docs/preconditions and label unexecuted.
4. User-environment specific?     -> verify local assumptions only; state what user must confirm.
```

Use the narrowest check that proves the claim.

## Safe Verification Protocol

### 1. Commands and Scripts

Prefer non-destructive checks:
- syntax/help/version: `<cmd> --help`, `<cmd> --version`, `bash -n <script.sh>`;
- dry-run/check modes: `--dry-run`, `--check`, `--plan`, `--validate`, when documented and non-mutating;
- bounded output: use targeted flags, tool limits, `--stat`, or short excerpts.

Avoid generic `--yes`. It often authorizes mutation rather than verification.

If a command would modify files, services, repos, databases, cloud resources, or remote systems, do not execute it unless the user explicitly asked for that operation and the active project rules allow it.

### 2. Code and Syntax

Prefer targeted checks for touched files:
- Python: `python3 -m py_compile <file.py>` or targeted `pytest -q <test>`;
- JavaScript: `node --check <file.js>`;
- TypeScript: `npx --no-install tsc --noEmit` or targeted existing test command;
- Rust: `cargo check` or targeted `cargo test`;
- Go: `go test ./<pkg>`;
- Shell: `bash -n <script.sh>`.

Do not install missing test runners automatically. If the runner is absent, use the safest local fallback and report the limitation.

### 3. Configurations, URLs, and Ports

Verify only local, public, or explicitly approved targets:
- local port availability: `nc -z 127.0.0.1 <port>` or a safe HTTP HEAD/GET if appropriate;
- config syntax/schema with project validators when available;
- URLs with web tools or safe HEAD/reader checks, avoiding authenticated or personal data flows.

If the target is on the user's machine, private network, production, or requires credentials, state what was locally verified and what the user must verify in their environment.

### 4. File Paths and Artifacts

- Before mutating a local file, perform targeted native `read` or existence check.
- Before claiming a generated artifact exists, verify it with a targeted read/status/listing.
- Do not recursively scan broad directories just to verify one path.
- Do not infer that paths outside the trusted project are safe without explicit user direction.

## Handling Unsafe or Unverifiable Instructions

When direct execution is unsafe, provide a verified-safe form:

```text
I did not execute this because it would <mutate/delete/install/contact external system>.
Verified instead:
- syntax/preconditions/docs: <evidence>
To run it safely, use: <dry-run/check command or explicit next step>
```

For destructive examples, verify syntax or documentation only and clearly label as **not executed**.

## Failure Mode Protocol

If verification fails:
1. Read the relevant error/stderr.
2. Attempt at most one surgical fix only if it is safe and within scope.
3. If it still fails, stop and report:
   - `command/tool`;
   - relevant `stderr/result`;
   - current `hypothesis`;
   - safe next step or question.

## Post-Flight Reporting

Every final technical answer should include either:
- a concise verification line with the command/tool and observed result; or
- an explicit limitation: `Not executed because ...`, plus the safer validation performed.

Recommended format:

```text
Verification:
- <check>: PASS/FAIL/SKIPPED - <observed result or reason>
```

## Examples

### Unsafe Verification Avoided

```text
Command: rm -rf build/
Do not verify by executing it.
Safe verification: confirm the path exists and explain a dry-run/listing alternative if the tool supports one.
```

### Verified Local Alternative

```text
User: How do I view Redis?
Checks:
1. command -v redis-cli -> not found
2. local web UI HEAD http://127.0.0.1:8001 -> 200 OK
Answer: Redis CLI is not installed here, but RedisInsight appears reachable locally at http://127.0.0.1:8001.
```

### Runner Missing

```text
pytest not installed.
Fallback used: python3 -m py_compile src/module.py -> PASS.
Limitation: unit tests were not run because the test runner is unavailable and installs were not approved.
```
