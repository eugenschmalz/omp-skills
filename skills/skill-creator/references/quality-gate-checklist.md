# Quality Gate Checklist

Use this checklist while drafting a skill so it is already close to passing a manual Pi/project audit.

Before repeating an audit on an existing skill, first check whether the current package state has already been reviewed in this project context.

## Gate 1: Instruction Compatibility and Security

- Inventory applicable runtime instructions and host-project rule files before evaluating the workflow.
- Record hard conflicts, conditional approval gates, scope mismatches, and unavailable tools.
- Do not hardcode secrets, tokens, passwords, or API keys.
- Reject package symlinks, special files, secret-like files, and paths escaping the approved root.
- Do not include destructive commands without all authorization required by higher-priority rules.
- Prefer `--dry-run` or equivalent before risky mutations.
- Avoid unnecessary privilege escalation or opaque shell one-liners.

## Gate 2: Structure And Compliance

- Start `SKILL.md` with YAML frontmatter.
- Include `name` and `description`.
- Add a clear `## When to Activate` section.
- Keep `SKILL.md` under 500 lines.
- Prefer English for portable skills, but do not treat language choice as Pi structural validity.
- Distinguish official Pi errors from portability warnings and local quality policy.
- Mention every bundled file by exact relative path so there are no orphan resources.

## Gate 3: Deep Audit and Lifecycle Fit

- Use modern commands such as `python3`, `npx`, and `docker compose`.
- Keep the skill concise; move large details into `references/`.
- Make the workflow logically complete with no missing steps or stale paths.
- For API-facing skills, include a documentation recovery path.
- Evaluate bootstrap, implementation, debugging, maintenance, migration, and scaling value; do not optimize only for the first runnable milestone.
- Do not remove low-cost human-facing development tooling merely because it is absent from the shipped runtime.
- For extensions, watchers, services, indexes, or other persistent capabilities, assess prompt/discovery, startup, idle process, storage/index, maintenance, and operator-friction costs separately.
- Classify adoption as `retain-active`, `retain-disabled/fail-closed`, `defer-nondiscoverable`, or `reject` when portfolio placement is in scope.
- Require a measurable milestone, regression, repeated-task, or scaling trigger for every deferred or disabled capability.

## Documentation Recovery Path

If a skill works with an external API, define the first source of truth the agent should use when local help, schema inspection, or the first attempt is not enough.

- Google Workspace skills: prefer `google-workspace-developer` for fast official docs.
- Other API skills: name the authoritative docs source explicitly.
- If the skill is self-contained and does not need external docs, say that directly.

## Registry Discipline

- Preview generated index targets before any write.
- Update only explicit approved local targets; never infer sibling projects or personal vaults.
- Keep generated indexes separate from manually curated registries where practical.
- Never replace a curated registry without separate exact authorization for full-file replacement.
- Record the final audited state, UTC timestamp, and deterministic package fingerprint after the quality gate passes.
- Compute the fingerprint with `scripts/package_fingerprint.py` from the skill-creator package.
- If the package fingerprint changed, treat the old audit entry as stale until the package is reviewed again.
