---
name: git-commit-message
description: "Use to draft or review a Git commit message, choose a local commit convention, or summarize the specific diff for a commit. Inspect only the relevant changes and recent message style. Not for broad history or session reconstruction; drafting alone does not authorize committing."
---

# Git Commit Message

Draft commit messages from bounded Git evidence, match the repository's established style, and explain why the modification matters. Create a commit only after explicit authorization of the exact staged set.

This skill is self-contained. It has no scripts, assets, or external dependencies.

## Documentation Strategy

This skill is not API-facing. Use the repository's local Git history, staged diff, and project commit policy files as the source of truth.

## When to Activate

Use this skill when:
- the user asks for a commit message draft;
- the user asks to review or improve a commit message;
- the user asks to create a commit and a message is needed;
- staged or unstaged changes need a concise summary;
- a workflow needs to infer whether the repository uses Conventional Commits or another local style.

*Do not activate for broad Git history analysis unless specifically related to commit drafting or review. Use `git-context-manager` for general session restoration when it is available.*

---

## Safety Rules

- Read the applicable host Git, privacy, and data-handling rules before inspecting content or preparing a commit.
- Prefer read-only commands. Never run `git add` or `git commit` without explicit authorization; a commit request never authorizes push, tag, reset, checkout, clean, stash, or history rewriting.
- Confirm the exact staged set before committing. Do not stage inferred, unrelated, wildcard, directory-wide, or bulk paths; never use `git add -A` or `git add .`.
- Inspect filenames and summary metadata before patch content. Do not open or stage credentials, raw sessions, personal data, generated secrets, or other host-protected paths.
- Add `--no-ext-diff --no-textconv` to commands that render patches so repository-configured diff helpers cannot execute.
- Bound status, file lists, stats, and patch output before returning them to context.
- Do not claim tests or validation passed unless they were actually observed.
- After two failures with the same root cause, stop and report the command, relevant error, current hypothesis, and safest next step.

---

## Commit Inspection Flow (Token-Aware)

Follow this sequence without flooding context. Check command exit status; do not interpret empty output as success after an error.

### 1. Verify Repository and Infer Style
```bash
git rev-parse --show-toplevel
commit_count=$(git rev-list --count --all) || exit 1
if git rev-parse --verify HEAD >/dev/null 2>&1; then
  git log --oneline -10
elif [ "$commit_count" -eq 0 ]; then
  echo "Initial repository: no commits"
else
  echo "HEAD has no commit; other refs exist"
  git log --all --oneline -10
fi
```

- If relevant commits exist, match their conventions: Conventional Commits, imperative mood, scopes, or ticket prefixes.
- If no commits exist, use a conservative Conventional Commit such as `chore: scaffold project structure` only after inspecting authorized, non-sensitive evidence.

### 2. Read Bounded Status
```bash
set -o pipefail
git status --porcelain=v2 --branch | sed -n '1,80p'
git status --porcelain=v2 --branch | wc -l
```

Stable porcelain output distinguishes staged, unstaged, and untracked entries across locales. If more than 80 lines exist, report the total and narrow by explicit path.

### 3. Inspect Staged Metadata Before Content
```bash
set -o pipefail
git diff --cached --no-ext-diff --no-textconv --name-status | sed -n '1,80p'
git diff --cached --no-ext-diff --no-textconv --shortstat
```

Apply host privacy rules, then select explicit safe paths. Count each selected patch before reading it:
```bash
set -o pipefail
git diff --cached --no-ext-diff --no-textconv -- path/to/file | wc -l
```

Read a patch under roughly 100 lines directly; retrieve larger patches in bounded chunks. Never open all staged content solely because the aggregate diff is small.

### 4. Unstaged or Untracked Changes (Only when Requested)
For tracked unstaged work, inspect bounded metadata first:
```bash
set -o pipefail
git diff --no-ext-diff --no-textconv --name-status | sed -n '1,80p'
git diff --no-ext-diff --no-textconv --shortstat
```

Git diff does not include untracked-file content. In a fresh or untracked-only repository, use targeted native reads only for exact, task-relevant, non-sensitive files authorized by the request; otherwise state that the message is provisional.

---

## Style & Formatting Rules

### Format Structure
```text
<type>(<scope>): <subject>

<optional body explaining why and what changed>

<optional footer / breaking changes>
```

### Type Selection
- `feat`: new feature or user-visible capability;
- `fix`: bug fix or error correction;
- `refactor`: code restructuring without changing external behavior;
- `docs`: documentation or comment changes;
- `test`: adding or fixing tests;
- `chore`: tooling, dependencies, configs, or maintenance;

### Subject Guidelines
- Imperative mood ("add", "fix", "update", not "added", "fixes", "updating").
- Prefer at most 72 characters; follow a stricter local limit when repository history or policy defines one. Use lowercase start and no trailing period.
- Focus on intent and impact, not just a list of modified filenames.

### Body Guidelines (When Needed)
- Explain **why** the change was made and any non-obvious tradeoffs.
- Mention migration requirements, compatibility notes, or linked issues.
- Keep body lines wrapped under 72 characters.

### Breaking Changes
```text
feat(api)!: change webhook payload contract

BREAKING CHANGE: webhook payload now uses nested event data
```

---

## Safe Execution (When User Requests Commit)

Only after the user explicitly requests a commit:

1. Inspect the bounded status and staged metadata above. If the exact staged set is ambiguous, show the proposed paths and ask for confirmation.
2. If staging is required and the exact paths are authorized, stage only those paths:
```bash
git add -- path/to/file1 path/to/file2
```
3. Repeat the staged filename and short-stat checks. Stop if protected or unrelated paths appear.
4. Record the pre-commit state:
```bash
before_head=$(git rev-parse --verify HEAD 2>/dev/null || printf '%s' '<unborn>')
```
5. Commit headlessly with a unique HEREDOC delimiter that does not occur in the message:
```bash
git commit -F - <<'PI_COMMIT_MESSAGE_EOF'
feat(scope): concise subject

Detailed explanation of why this change was made.
PI_COMMIT_MESSAGE_EOF
```

A commit may execute hooks or invoke configured signing. Use a bounded tool timeout; never bypass policy with `--no-verify` or `--no-gpg-sign`. If a hook, signing prompt, identity check, or permission check blocks or fails, stop and report it instead of retrying blindly.

6. Verify the observable artifact and final repository state:
```bash
after_head=$(git rev-parse --verify HEAD) || exit 1
[ "$after_head" != "$before_head" ] || { echo "Commit did not advance HEAD" >&2; exit 1; }
git show --no-ext-diff --no-textconv --format='%H%n%ad%n%s' --date=short --shortstat "$after_head" --
set -o pipefail
git status --porcelain=v2 --branch | sed -n '1,80p'
git status --porcelain=v2 --branch | wc -l
```

---

## Output Format

For a draft, return:

```text
Suggested commit message:
<message>

Notes:
- Based on staged changes: <list of files or summary>
- Style: Conventional Commits / Matched repo history
```
