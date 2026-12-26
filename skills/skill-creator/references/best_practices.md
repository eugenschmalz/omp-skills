# Skill Design Best Practices

> Reference guide for creating high-quality, efficient skills.

## Core Principles

### Concise is Key
The context window is a public good. Skills share the context window with everything else the agent needs.
**Default assumption: the agent is already capable.** Only add context the agent does not already have. Challenge each piece of information: "Does the agent really need this explanation?" and "Does this paragraph justify its token cost?"

### Language and Portability
Prefer English for portable skills because it is widely understood across projects and often token-efficient. This is a project recommendation, not a Pi validity requirement. Use another language when the host project or user requires it, and keep frontmatter triggers understandable to the intended agents.

### Degrees of Freedom
Match the level of specificity to the task's fragility:
- **High freedom (text-based instructions)**: When multiple approaches are valid.
- **Medium freedom (pseudocode/scripts with parameters)**: When a preferred pattern exists.
- **Low freedom (specific scripts)**: When operations are fragile and consistency is critical.

### Design For The Quality Gate
Draft the skill so it is likely to pass the quality gate without major rework:
- Add `## When to Activate` early instead of bolting it on later.
- Reconcile the workflow with active runtime instructions and host-project rule files.
- Decide the safety posture up front for writes, deletes, auth, network access, symlinks, and secrets.
- For API-facing skills, document the authoritative docs fallback before you add command examples.
- Mention each bundled file by exact relative path in `SKILL.md`.

### Lifecycle Fit Without False Minimalism
Evaluate a skill across bootstrap, implementation, debugging, maintenance, migration, and scaling rather than only the first runnable milestone. Do not discard inexpensive human-facing development tooling merely because it is not part of the shipped runtime.

When a skill controls an extension, watcher, service, index, or other persistent capability, separate these costs instead of using a vague "overhead" label:
- prompt/discovery context;
- startup latency;
- idle CPU/RAM/processes;
- storage or index growth;
- maintenance burden;
- operator friction and productivity value.

Choose an explicit adoption state: `retain-active`, `retain-disabled/fail-closed`, `defer-nondiscoverable`, or `reject`. Every deferred or disabled capability needs a measurable reactivation trigger such as a milestone, repeated multi-file task, regression threshold, or scaling boundary.

---

## Anatomy of a Skill

```
skill-name/
├── SKILL.md (required): Metadata + Instructions
└── Bundled Resources (optional)
    ├── scripts/          - Executable code (Python/Bash) for reliability
    ├── references/       - Documentation loaded on-demand
    └── assets/           - Output templates/files
```

### What to Not Include
Do NOT create extraneous files like `README.md`, `INSTALLATION.md`, or `CHANGELOG.md`. The skill should only contain the information needed for an AI agent to do the job.
Do NOT keep placeholder files that are not referenced in `SKILL.md`.

---

## Progressive Disclosure Design

Skills use a three-level loading system to manage context efficiently:
1. **Metadata (name + description)** - Always in context
2. **SKILL.md body** - When skill triggers
3. **Bundled resources** - As needed by the agent

### Pattern 1: High-level guide with references
Keep SKILL.md under 500 lines. Link to reference files for details:
- **Form filling**: See `references/forms.md`
- **API reference**: See `references/api_docs.md`

### Pattern 2: Domain-specific organization
Organize content by domain (e.g., `references/finance.md`, `references/sales.md`) so only relevant context is loaded.

### Pattern 3: Conditional details
Show basic content, link to advanced content (e.g., "For tracked changes: See `references/redlining.md`").

---

## Writing Guidelines

- **Frontmatter**: Require `name` and `description`; use only optional fields documented by the active Pi version unless another client needs a declared portability extension. The description is the primary trigger.
- **Triggers**: Add a `## When to Activate` section with concrete trigger conditions.
- **Body**: Use imperative/infinitive form.
- **Scripts**: Include scripts for tasks that require deterministic reliability.
- **References**: Use for schemas, API docs, and large policies.
- **Assets**: Use for templates and files that will be part of the user output.
- **Cross-references**: Reference every bundled file you keep by exact filename.
- **Safety**: For risky operations, say when to confirm and when to use `--dry-run`.
- **Docs strategy**: If the skill touches external APIs, explain which authoritative docs source to consult before guessing.
- **Modernity**: Prefer `python3`, `npx`, and `docker compose`; avoid outdated command forms.
