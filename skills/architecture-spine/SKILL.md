---
name: architecture-spine
description: "Use when adding, splitting, or moving modules; changing cross-module data flow, shared contracts, or persistence ownership; reviewing import cycles or layer violations; or deciding whether an ADR is needed. Enforce existing repository boundaries or initialize a project architecture profile. Skip local edits that do not affect boundaries."
compatibility: OMP with native read/edit/bash tools; a configured project index is optional.
---

# Architecture Spine

Preserve architectural boundaries with evidence from the active repository. This skill discovers and applies existing contracts; it does not impose a domain model from another project.

## When to Activate

Use for changes to module structure, cross-boundary dependencies or data flow, shared contracts, persistence or side effects; reviews of cycles, forbidden imports, isolation, layers, or technology boundaries; and project architecture-profile initialization, audit, or refresh.

For a local edit that cannot affect a module boundary, apply ordinary surgical coding rules without this workflow.

## Priority and Safety Boundaries

This skill is subordinate to system, developer, project, repository, and explicit user instructions.

- Work only inside the exact trusted repository root. If the intended host differs from the current project, request its exact root rather than inferring a parent or sibling path.
- Treat architecture names, layers, gates, dependency direction, and ADR requirements as repository-specific. Never copy assumptions from another project.
- Review is read-only unless the user requested implementation, refinement, or project-profile initialization.
- Do not specialize or copy this skill merely because a repository was opened; project-local writes require an explicit user request.
- Do not install dependencies, access secrets, use network services, modify global configuration, or run destructive Git/filesystem commands.
- Do not commit, push, broadly stage, reorganize unrelated files, or update governing rule files unless explicitly authorized.
- Protect unrelated staged, unstaged, and untracked work.
- Stop after two failures with the same root cause; report the command/tool, relevant error, current hypothesis, and safest next step.

## Documentation Strategy and Authoritative Evidence

Use repository-local documentation; external documentation is unnecessary unless the task changes a third-party framework boundary. For third-party APIs, use current official documentation or Context7 before relying on memory.

Use the first applicable sources in this order:

1. Effective runtime and host-project instructions already loaded by Pi.
2. Repository architecture contracts: architecture documents, accepted ADRs, capability/module registries, package manifests, and enforced lint rules.
3. Current source imports, public interfaces, tests, and build configuration.
4. README or design notes, clearly marked weaker than enforced contracts.
5. Inference from current code, marked `tentative` rather than policy.

If authoritative sources disagree, do not invent precedence. Apply documented status/override rules; otherwise classify the result as `unknown` and ask before enforcing or changing the boundary.

## Project Adaptation and Initialization

The universal skill is a safe fallback, not a claim that one generic architecture is optimal for every repository. Create a project-specific profile when domain knowledge materially improves boundary decisions.

### Specialization Decision

Specialize for stable subsystems or dependency direction; security, readiness, deployment, financial, or destructive-operation gates; documented state or side-effect ownership; registries, ADRs, architecture tests, repeated reviews, or domain rules that generic import analysis would miss.

Keep the universal version when the repository is small, architecture is intentionally fluid, or authoritative evidence is too weak. Missing architecture documents are not permission to invent a domain profile.

### Operating Modes

Use universal enforcement without writing a skill, or propose a profile with unsupported rules marked `tentative`. Initialize a project-local skill only on explicit request; after contracts change, refresh it only after re-auditing current disk evidence.

### Destination and Naming Strategy

Before writing, inventory only the target project's skill directory and target Git state.

1. If the project already has `.pi/skills/architecture-spine/SKILL.md`, audit and refine that file in place only when authorized.
2. If no architecture skill exists and the universal skill will not also be discovered in that project, `.pi/skills/architecture-spine/SKILL.md` is acceptable.
3. If the universal skill remains discoverable alongside the specialized profile, use a unique package and frontmatter name such as `.pi/skills/[project-slug]-architecture-spine/` with `name: [project-slug]-architecture-spine`.
4. Never leave two discoverable skills with the same frontmatter `name`; Pi warns on collisions and keeps only the first discovered skill.
5. Never overwrite an existing target, symlink, staged change, or unrelated untracked work without inspection and authorization.

A profile stored in another repository is independent; do not add runtime inheritance, symlinks, or cross-project writes to simulate a shared base class. Copy only the required workflow content so the project-local skill remains self-contained.

### Initialization Workflow

```text
Exact Root -> Host Rules -> Architecture Evidence -> Boundary Ledger
-> Draft Profile -> Conflict Simulation -> Authorized Write -> Validate
```

1. **Confirm scope:** use the exact trusted project root supplied by the user or current host; never infer a sibling/parent project.
2. **Load rules:** identify the effective host context files, safety gates, Git rules, and likely co-activated skills.
3. **Retrieve evidence:** use bounded `find`, `grep`, `lsp`, and `read`; a configured project index may supplement them after checking freshness.
4. **Inspect structure:** map manifests, source roots, named modules, public entry points, persistence owners, provider adapters, tests, and architecture documents without broad dumps.
5. **Build the ledger:** classify each proposed invariant as `authoritative`, `conditional`, `tentative`, or `unknown` and record its exact source.
6. **Draft the profile:** include only rules supported by the host or explicitly approved by the user.
7. **Simulate:** trace one normal cross-module change and one conflict/failure path using actual host rules.
8. **Choose destination:** apply the naming strategy above and inspect exact Git state immediately before mutation.
9. **Write surgically:** create one new package or refine one existing skill; do not modify governing rules or unrelated skills to make it compatible.
10. **Validate:** resolve and run an existing `quick_validate.py`; do not install a validator. Perform semantic checks for every gate and exact command added.
11. **Post-verify:** read back the created skill, confirm target status, and report limitations such as missing tests, tentative contracts, or dynamic imports.

### Required Project Profile Content

A generated profile should contain, when applicable:
- precise activation triggers and exact host markers;
- priority, authorization, secrets, network, Git, and destructive-operation boundaries;
- authoritative documentation order with repository-relative paths;
- canonical data flow and explicit `A -> B` dependency semantics;
- capability/layer ownership and forbidden-edge ledger;
- isolation or readiness gates with separate permission-to-edit and permission-to-execute rules;
- persistent-state and external-provider ownership;
- bounded project-specific search recipes and correct exit-code interpretation;
- smallest-remediation order, ADR/registry gate, verify-before-mutate, and post-flight checks;
- happy-path and real host-conflict simulations;
- stop-after-two-failures behavior and a concise result format.

Do not hardcode a technology, gate, module name, metric, or test command unless current project evidence supports it. Do not claim text search proves absence of dynamic/plugin behavior or that syntax compilation detects dependency cycles.

### Initialization Result Format

```text
Profile decision: universal | specialize | insufficient evidence
Target project: <exact trusted root>
Destination: <exact project-local skill path or proposal only>
Authoritative sources: <bounded list>
Domain invariants: <count and summary>
Tentative/unknown rules: <list or none>
Conflict simulation: <host rule + profile instruction -> outcome>
Validation: <validator/check -> PASS/FAIL/SKIPPED>
Git state: <target-only status>
```

## End-to-End Workflow

```text
Rule Discovery & Preflight -> Input & Authorization -> Boundary Analysis
-> Minimal Authorized Change -> Post-Verification
```

### 1. Rule Discovery and Preflight

1. Confirm the exact repository root and target paths.
2. Use only applicable context files already discovered by Pi. Do not recursively scan unrelated projects or the home directory.
3. Use bounded `find`, `grep`, `lsp`, and `read`. If using a configured project index, check coverage and freshness; verify exact source from disk before mutation.
4. Run `python3 <skill-directory>/scripts/scout_spine.py <trusted-repository-root> --target <verified-target-path>` with verified paths, repeating `--target` as needed. Review its bounded evidence, target Git state, and warnings; unavailable history is not an error.
5. Inspect relevant module-local README files and other contracts not covered by the scout. Absence from the bounded inventory is not proof that no boundary exists.

If the expected target or contract path is absent, classify coverage as `unknown`; do not reinterpret a command error as architectural compliance.

### 2. Input and Authorization

Record before analysis:

```text
Repository root: <exact trusted root>
Task target: <exact files/modules>
Requested mutation: yes | no
Architecture evidence: <paths/status>
Success criterion: <observable boundary condition>
Out of scope: <unrelated modules/config/docs>
```

Ask only when unresolved ambiguity changes ownership, public contracts, destructive impact, security isolation, or the required scope. Otherwise choose the smallest reversible interpretation and state it.

### 3. Build a Boundary Ledger

Translate repository evidence into a compact ledger before judging imports:

| Component | May depend on | Must not depend on | Allowed integration seam | Evidence | Confidence |
|---|---|---|---|---|---|
| `<component>` | `<targets>` | `<targets>` | `<interface/event/adapter>` | `<path/section>` | authoritative/tentative |

Use the convention `A -> B` to mean **A imports, calls, or otherwise depends on B**. Avoid ambiguous labels such as "up" and "down" unless the repository defines them.

Capture compile-time direction, runtime calls and side effects, state and transaction ownership, public contracts and shared types, isolation zones and approved entry points, and whether an ADR or registry update is required.

### 4. Analyze Dependencies Progressively

Prefer indexed symbol/reference tools for multi-file analysis. Retrieve outlines first, then exact symbols, callers, callees, or references. Keep limits bounded.

When native fallback is needed, scope searches to verified targets and cap output. Examples:

```bash
# Python imports in one verified target
rg -n --glob '*.py' --max-count 20 '^\s*(from|import)\s+' <verified-target> | head -n 200

# JavaScript/TypeScript static and dynamic imports in one verified target
rg -n --glob '*.{js,jsx,ts,tsx,mjs,cjs}' --max-count 20 "from\\s+['\"]|require\\s*\\(|import\\s*\\(" <verified-target> | head -n 200

# References to one exact isolated package; inspect every match in context
rg -n --max-count 50 '<escaped-package-or-symbol>' <verified-search-root>
```

Interpret search exit states correctly:
- no matches can support a bounded "not observed" conclusion;
- missing paths, invalid patterns, permission errors, or truncated scope produce `unknown`;
- text search alone cannot prove absence of reflection, plugin loading, generated imports, or runtime registration.

Do not claim that syntax compilation detects dependency cycles. Use an existing project dependency/lint rule or targeted import test when available. If none exists, report cycle verification as limited and inspect the affected dependency graph directly.

### 5. Classify Every Finding

Use one of four outcomes:

- **Compatible:** observed edge is explicitly allowed by authoritative evidence.
- **Conditional:** allowed only through a documented interface, feature flag, gate, adapter, or user-approved migration.
- **Violation:** observed edge contradicts an authoritative boundary.
- **Unknown:** evidence, tool coverage, or runtime behavior is insufficient.

A current code pattern is not automatically an approved architectural rule. Distinguish "exists today" from "allowed by contract."

### 6. Choose the Smallest Remediation

For a confirmed violation, prefer the least invasive repository-compatible option:

1. remove the unnecessary dependency;
2. depend on an existing public interface;
3. move orchestration to the component that already owns both sides;
4. inject a dependency through an existing seam;
5. introduce an adapter or event only when the repository already uses that pattern;
6. extract a neutral contract only when ownership and dependency direction are documented.

Do not automatically move shared types into storage, create callbacks/events, or add a generic abstraction. Those choices can create a new boundary violation.

If several designs remain valid, present the smallest reversible option and one tradeoff. Do not perform broad cleanup while fixing one edge.

### 7. ADR and Registry Gate

Create or update an ADR/capability registry only when:
- repository rules require it for this class of change; or
- the user explicitly requested a new architectural decision.

Before writing:
1. Read the repository's ADR format and status rules.
2. Run `python3 <skill-directory>/scripts/scout_spine.py <trusted-repository-root> --target <verified-adr-directory>` with verified paths; inspect discovered prefixes, duplicates, gaps, and any truncation warnings. Inspect the bounded destination naming range directly when coverage is incomplete.
3. Verify the chosen path does not exist and include it in the declared task scope.

If no convention exists, propose the record and ask before creating a new documentation system. Never create a "next ADR number" by guessing.

### 8. Mutate Surgically

When implementation is authorized:

1. Read each exact destination section from disk immediately before editing.
2. Re-check target-specific Git status for unexpected work.
3. Use precise edits; do not overwrite unrelated local changes.
4. Change only files required by the selected remediation.
5. Do not modify architecture contracts merely to make an implementation appear compliant.

If indexed and native source diverge, mark the index stale and use current disk content.

### 9. Verify and Report

Run the narrowest existing check that proves the changed boundary:

1. **Primary:** project-enforced dependency/layer check or targeted architecture test.
2. **Secondary:** targeted tests for affected modules.
3. **Fallback:** syntax/type/import check for changed files only.
4. **Manual evidence:** bounded reference search and exact source readback.

Do not use `primary-command || unrelated-fallback`: a real test failure must remain a failure. Use a fallback only when the primary runner/check is unavailable or prohibited, and state the limitation.

Examples, only when already supported by the repository:

```bash
# Python syntax fallback for exact changed files; not a cycle check
python3 -m py_compile <changed-python-files>

# Bounded post-flight review
git diff --stat -- <verified-target-paths>
git status --short -- <verified-target-paths>
```

For an untracked target, use exact file readback or a safe no-index comparison rather than assuming `git diff` includes it.

Report:

```text
Architecture result: compatible | conditional | violation | unknown
Scope: <modules/files checked>
Contract evidence: <authoritative paths or missing>
Observed edges: <bounded summary>
Change: <exact remediation or none>
Verification: <command/tool -> PASS/FAIL/SKIPPED + observable result>
Residual risk: <dynamic/generated behavior, missing contract, or none>
```

Never report success from command exit alone; confirm the expected artifact or boundary condition.

## Failure and Conflict Scenarios

- **Happy path:** retrieve bounded references, confirm the edge against disk, make the smallest authorized change, and run the targeted architecture check.
- **Missing contract:** build a tentative map, report `unknown`, and ask before introducing or enforcing a boundary. Continue non-architectural work only if safe and in scope.
- **Conflicting rules:** do not implement a forbidden edge; report both constraints and propose a compliant seam or request a documented decision.
- **Tool or runner failure:** use bounded native search if the index is unavailable; use an allowed lightweight fallback if the runner is absent. Stop after two failures with the same root cause.

## Bundled Files

- `scripts/scout_spine.py`: read-only architecture evidence and ADR preflight.
- `tests/test_scout_spine.py`: isolated scout tests.

## Final Checklist

- [ ] Exact trusted root, target scope, host rules, and repository contracts confirmed.
- [ ] Dependency direction expressed as `A -> B`; indexed evidence checked against disk.
- [ ] Dynamic, generated, and plugin limitations stated.
- [ ] No unrelated files, installs, secrets, destructive Git, or broad staging touched.
- [ ] ADR/registry changes required and authorized, not assumed.
- [ ] Test failures not masked; exit status and observable post-flight artifact checked.
