---
name: git-context-manager
description: "Use Git read-only to answer what changed, inspect working-tree scope, understand a past decision, or restore or wrap up a repository session. Covers status, diffs, and history. For a commit message itself use git-commit-message; for a standalone resume package use session-handoff."
---

# Git Context Manager

Use Git metadata, history, and diffs as a low-overhead evidence source between sessions. Git is not the sole authority for untracked work, executed verification, or task intent.

This skill performs read-only inspection only. If the user requests a Git mutation, collect the bounded context needed by the applicable host-approved Git workflow; do not perform the mutation from this skill.

This skill is self-contained. It has no scripts, assets, or external dependencies.

## Documentation Strategy

This skill is not API-facing. Use local Git command output and repository files as the source of truth.

## When to Activate

Use this skill when:
- the user asks what changed recently or what was completed in prior sessions;
- starting, restoring, or orienting context in a repository;
- preparing an end-of-session summary or handoff checkpoint;
- checking whether staged, unstaged, or untracked files match the intended task;
- inspecting Git history to understand why previous architectural decisions were made;
- drafting, reviewing, or matching commit message styles.

*Do not activate for unrelated file editing unless Git context is requested.*

---

## Safety Rules

- Keep this skill **strictly read-only**. Never run `git add`, `git commit`, `git tag`, `git reset`, `git checkout`, `git clean`, `git push`, or history-rewriting commands from this workflow.
- Apply host privacy and data-handling rules before reading patch content. Inspect filenames and summary metadata first; do not open diffs for credentials, raw sessions, personal data, generated secrets, or other protected paths.
- Add `--no-ext-diff --no-textconv` to commands that render patches so repository-configured diff helpers cannot execute.
- Bound status, file lists, stats, and patches before returning them to context.
- If the repository contains unrelated dirty files, mention them and leave them untouched.
- Do not create unrequested journal files (`JOURNAL.md`, `MEMORY.md`) unless the repo already uses them.
- After two failures with the same root cause, stop and report the command, relevant error, current hypothesis, and safest next step.

---

## 1. Quick Context Snapshot (Session Onboarding)

In OMP, prefer native read-only internal URIs first (`read git://`, `git://status`, `git://log`, `git://diff`, `git://commit/<rev>`, `git://show/<rev>:<path>`). Fall back to the bounded shell sequence below when `git://` is unavailable or when `--porcelain=v2` / mid-operation markers are required.

Run this sequence to orient within a repository without flooding context. Check each command's exit status; do not interpret an empty result as success after an error.

### Verify Repository and Read Bounded Status
```bash
git rev-parse --show-toplevel
set -o pipefail
git status --porcelain=v2 --branch | sed -n '1,80p'
git status --porcelain=v2 --branch | wc -l
```

`--porcelain=v2` keeps status output stable across locales. If more than 80 lines exist, report the total and narrow by explicit path instead of dumping the remainder.

### Check Mid-Operation State
Do not infer merge/rebase state from localized prose. Check Git state markers:
```bash
for marker in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply; do
  marker_path=$(git rev-parse --git-path "$marker") || exit 1
  [ -e "$marker_path" ] && printf '%s\n' "$marker"
done
```

Surface any in-progress operation or unresolved status entries before reading files.

### Inspect Recent History (with Zero-Commit Fallback)
```bash
commit_count=$(git rev-list --count --all) || exit 1
if git rev-parse --verify HEAD >/dev/null 2>&1; then
  git log --oneline -10 --date=short --pretty=format:"%h %ad | %s"
elif [ "$commit_count" -eq 0 ]; then
  echo "Initial repository: no commits"
else
  echo "HEAD has no commit; other refs exist"
  git log --all --oneline -10 --date=short --pretty=format:"%h %ad | %s"
fi
```

The repository check must already have succeeded. Do not convert an arbitrary Git failure into a no-history result.

### Summarize Current Changes
```bash
git diff --no-ext-diff --no-textconv --shortstat
git diff --cached --no-ext-diff --no-textconv --shortstat
```

Status includes untracked paths; diffs do not. In an untracked-only repository, report that completed work is unknown until the task authorizes targeted, non-sensitive file reads.

---

## 2. Deep File & Decision Investigation

When investigating why a specific component was built or changed:

### File Modification History
```bash
git log --follow --oneline -5 -- path/to/file
```

### Exact Commit Investigation
Start with bounded metadata:
```bash
git show --no-ext-diff --no-textconv --format=fuller --shortstat <commit-hash> --
```

If the touched-file list is needed, request a bounded stat separately:
```bash
git show --no-ext-diff --no-textconv --format=oneline --stat --stat-count=50 <commit-hash> --
```

### Targeted Patch Inspection
First apply the host privacy rules and select one explicit path. Count output before reading it:
```bash
set -o pipefail
git show --no-ext-diff --no-textconv <commit-hash> -- path/to/specific/file | wc -l
```

Read a small patch directly; for a larger patch, retrieve bounded line ranges instead of dumping the whole commit.

---

## 3. Review Work Before Commit

Before drafting a commit message or handing context to an authorized commit workflow:

1. **Inspect staged filenames and size:**
```bash
set -o pipefail
git diff --cached --no-ext-diff --no-textconv --name-status | sed -n '1,80p'
git diff --cached --no-ext-diff --no-textconv --shortstat
```
2. **Apply privacy rules before content reads.** Never open a protected file merely because its diff is small.
3. **Inspect selected content:** for each explicit safe path, count patch lines first:
```bash
set -o pipefail
git diff --cached --no-ext-diff --no-textconv -- path/to/file | wc -l
```
Read patches under roughly 100 lines directly; retrieve larger patches in bounded chunks.
4. **Verify clean separation:** use bounded status output to identify untracked or unrelated edits that must remain untouched.

---

## 4. End-of-Session Wrap-Up & Summary

When the user asks to conclude a session or summarize progress:

1. Repeat the bounded status and short-stat checks from section 1. If `HEAD` exists, add:
```bash
git log --oneline -5
```
2. Compare the final status with the onboarding snapshot. If it changed during inspection, report the divergence and use the final state.
3. Return a concise, evidence-based report:

```text
Session Summary:
- Completed Tasks: <changes proven by commits, diffs, or authorized targeted reads; otherwise "Unknown">
- Repository State: <branch, clean/dirty, staged/untracked summary>
- Verification Performed: <checks actually observed in this session; otherwise "Not observed">
- Suggested Next Commit: <draft based on inspected safe changes, or "None">
- Next Immediate Steps: <1-2 prioritized follow-up actions>
```

Do not claim tests passed, infer untracked-file contents, or report a mutation as successful without an observable result from the applicable workflow.
