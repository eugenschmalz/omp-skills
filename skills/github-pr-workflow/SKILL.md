---
name: github-pr-workflow
description: "Use when asked to prepare, open, or submit a GitHub pull request or an upstream contribution intended for review, including fork-and-PR. Handle the scoped patch, validation, direct/fork path, and authorized publication. Not for an ordinary local fix or a non-GitHub merge request."
---

# GitHub PR Workflow

End-to-end, deterministic, and safe workflow for creating and submitting GitHub Pull Requests.

## When to Activate

Use this skill when the user asks to:
- create, prepare, submit, or open a GitHub Pull Request (or "Merge Request" for GitHub);
- fork a repository and send a PR upstream;
- prepare a bug fix, security patch, compatibility fix, documentation update, or test for upstream review;
- propose changes to someone else's GitHub repository.

## Scope & Related Skills

- Use `git-context-manager` to inspect diffs, history, and working tree state.
- Use `git-commit-message` to draft clean, Conventional Commit messages matching the repo style.

## Documentation Strategy

This skill is not API-facing. Use local repository files (`CONTRIBUTING.md`, `.github/PULL_REQUEST_TEMPLATE.md`) and `gh help <command>` as the source of truth. External documentation is not needed for normal operation.

---

## Safety Rules & Permissions Gate

Always require explicit user confirmation before:
- creating a fork (`gh repo fork`);
- committing changes (`git commit`);
- pushing a branch to remote (`git push`);
- opening a Pull Request (`gh pr create`);
- running build/test scripts that execute unreviewed third-party code.

**NEVER** run without separate explicit user approval:
```bash
git reset --hard
git clean -fd
git push --force / git push --force-with-lease
git branch -D
gh repo delete
```

**Forbidden Actions:**
- Never output or commit GitHub tokens, API keys, `.env` files, or secrets.
- Never push directly to the upstream default branch (`main` / `master`).
- Never run interactive CLI tools that prompt for input without headless flags.

---

## End-to-End Workflow Execution Loop

```text
+--------------+     +--------------+     +--------------+     +--------------+     +--------------+
| 1. PREFLIGHT | --> | 2. FORK/SYNC | --> | 3. PATCH/TEST| --> | 4. COMMIT/PSH| --> | 5. CREATE PR |
+--------------+     +--------------+     +--------------+     +--------------+     +--------------+
```

### 1. Preflight & Discovery Phase

#### Check CLI Authentication & Permissions
```bash
gh auth status 2>/dev/null || echo "GH_CLI_UNAUTHENTICATED"
```
- *Fallback if unauthenticated / no `gh` tool:* Use standard git remotes and provide the direct browser comparison URL (`https://github.com/OWNER/REPO/pull/new/BRANCH`).

#### Detect Upstream Repository & Permissions
```bash
gh repo view --json nameWithOwner,defaultBranchRef,viewerPermission,url
```
- **Permission `WRITE` / `ADMIN`:** Direct branch mode (no fork needed; branch directly on `origin`).
- **Permission `READ` / `NONE`:** Fork mode (must create/use fork on user's account).

#### Check for PR Templates
```bash
ls -la .github/PULL_REQUEST_TEMPLATE.md .github/pull_request_template.md .github/PULL_REQUEST_TEMPLATE/ 2>/dev/null || true
```
*If a template exists, read it and follow its sections.*

---

### 2. Fork & Branch Synchronization Phase

#### A. In Fork Mode (Collaborator lacks write access):
1. Create or link fork:
```bash
gh repo fork --clone=false --remote=true
```
2. Fetch fresh upstream state:
```bash
git fetch upstream <default-branch>
```
3. Create focused feature branch from fresh upstream:
```bash
git checkout -b <type>/<short-topic> upstream/<default-branch>
```

#### B. In Direct Branch Mode (Collaborator has write access):
```bash
git fetch origin <default-branch>
git checkout -b <type>/<short-topic> origin/<default-branch>
```

*Branch naming conventions:* `fix/<topic>`, `feat/<topic>`, `docs/<topic>`, `test/<topic>`, `compat/<topic>`, `security/<topic>`.

---

### 3. Patch & Validation Phase

- Apply surgical edits matching project style.
- Inspect diff to ensure zero unintended files or formatting noise:
```bash
git status --short
git diff --stat
```
- Run project-specific test / typecheck validation:
  - **TypeScript/Node:** `npm run typecheck` / `npm test` (or `pnpm` / `bun`)
  - **Python:** `pytest` (or `python3 -m py_compile <file>` fallback)
  - **Rust / Go:** `cargo test` / `go test ./...`

---

### 4. Safe Commit & Push Phase

#### Stage Explicit Files (No `git add .` / `git add -A`)
```bash
git add path/to/changed/file1 path/to/changed/file2
```

#### Commit with Conventional Message
```bash
git commit -F - << 'EOF'
<type>(<optional-scope>): <concise-subject>

<optional-body explaining why>
EOF
```

#### Push to Remote (Prompt User First)
- Fork mode: `git push -u origin <branch-name>`
- Direct mode: `git push -u origin <branch-name>`

---

### 5. PR Creation Phase (Non-Interactive)

To prevent the agent harness from hanging on interactive prompts, **always use non-interactive flags** with `--title` and `--body`:

```bash
gh pr create \
  --title "<type>(<scope>): <concise subject>" \
  --body "$(cat << 'EOF'
## Summary
- <What changed and why>

## Validation
- <Exact test/check commands run and observable results>

## Notes
- <Any risks, backward compatibility notes, or linked issues>
EOF
)" \
  --base <default-branch>
```

*For Draft PRs, append `--draft`.*

---

### 6. Post-PR Verification & Summary

Inspect created PR status and active CI checks:
```bash
gh pr view --json url,number,state,title
gh pr checks 2>/dev/null || true
```

Report to the user:
```text
PR Successfully Created:
- URL: <pr-url>
- Branch: <branch-name> -> <upstream-repo>:<default-branch>
- Commit: <commit-hash>
- Validation: <tests-run>
```
