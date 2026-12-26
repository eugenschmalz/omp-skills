---
name: code-guard
description: "Use after editing existing Python, Shell, Go, Rust, or JS/TS files to run installed linters and format checks without rewriting files by default, reporting findings under karpathy-guidelines and verification-rule. Not for implementing new features or modules (code-craftsman), running tests, or a full second-pass review (independent-work-review)."
---

# code-guard

## When to Activate

Use after editing supported code, as the targeted verification step under `karpathy-guidelines` and `verification-rule`. Follow project checks and LSP diagnostics where applicable; this skill is not a separate completion authority or a substitute for tests.

## Check the changed files

1. Set `SKILL_ROOT` to the absolute directory containing this `SKILL.md`. Run from the trusted project being checked. `scripts/guard.py` uses Python 3 and installed analyzers on PATH; Git is needed for changed-file discovery. Use trusted, non-mutating analyzer configuration; in particular, do not use a Ruff configuration or environment that enables automatic fixes for `ruff check`.
2. Prefer explicit changed file paths, e.g. `python3 "$SKILL_ROOT/scripts/guard.py" --timeout 15 src/a.py deploy.sh`. Without paths, the same command checks Git changes (staged, unstaged, and untracked). Checks cover entire files, not just changed lines. Do not select unrelated files or pass `--all` for a targeted edit.
3. Read the exit status and the notes. For a finding on an unchanged line, compare with the diff and distinguish existing debt from this change. Report skipped files and analyzers; use the narrowest approved check or inspect the diff for uncovered work. Do not present either fallback or a partial check as a clean guard run.
4. Report the actual exit, findings or reason for no verdict, and any unverified areas. Add `--json` when structured evidence is needed.

| Exit | Meaning |
|---|---|
| `0` | No findings from the checks that ran. Notes may identify unchecked files or missing analyzers. |
| `1` | Findings; inspect the file, diagnostic, and any tool-failure notes. |
| `2` | No verdict: for example, no supported input, no analyzer ran, or a tool failed or timed out without a finding. Never report this as clean; name the cause and any fallback check. |

## Approval and execution limits

- Default to check-only. Use `--fix` only with explicit approval to format or apply fixes to the named files; pass those file paths explicitly. Fixers may rewrite entire files. Never combine `--fix` and `--all`.
- `--deep` needs separate approval: it can run compilers, project configuration and project-local binaries (e.g. Cargo, tsc, eslint). The approval for a fast check does not include execution of these checks.
- Use positive, bounded per-tool timeouts. Never pass zero or negative values to `--timeout` or `--deep-timeout`; they mean unlimited. For optional `--dup`, use a bounded `--deep-timeout` as well.
- No implicit provisioning. Installation hints in upstream notes are not commands to run. Missing tools must be reported; package changes need separate authorization.

| Language | Fast checks | Additional checks with approval |
|---|---|---|
| Python | Ruff lint and format | basedpyright or pyright |
| Shell | ShellCheck at style severity with optional rules enabled; shfmt | None |
| Go | gofmt | golangci-lint in a Go module |
| Rust | rustfmt | cargo clippy in a Cargo package |
| JS/TS | Prettier when configured | tsc and eslint when configured |

## Diagnostics and regression

- A shfmt listing can return `0` with filenames on stdout. A shell parse error is a diagnostic, not a request to reformat the file.
- A skipped analyzer, unsupported extension, unwalked directory, or timeout is not evidence that the file is clean. For mixed results, retain both real findings and verification gaps.
- For maintenance, run `python3 -B "$SKILL_ROOT/tests/test_a2.py"` with the provisioned Ruff, ShellCheck and shfmt on PATH, and `TMPDIR` set to owned managed scratch. It runs only the check CLI; missing and timed-out analyzers are exercised separately with a controlled PATH.
