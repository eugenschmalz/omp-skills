---
name: greenfield-project-bootstrap
description: "Use to bootstrap a Pi project or task workspace from an idea, empty or partially scaffolded repository, or selected capability extracted into a standalone project. Set up minimal rules, skills, and tools for the scope. For a legal or administrative case workspace use administrative-case-workspace; not for ordinary work in an established project."
license: MIT
compatibility: OMP/Pi with native read/edit/bash/find/grep/lsp tools. Third-party APIs and libraries require current official documentation before implementation; optional code/doc indexing, Obsidian, network retrieval, and package installation are separately approval-gated.
---

# Greenfield Project Bootstrap

Create the smallest reviewable project that preserves the user's intent, constraints, provenance, and future maintainability. A bootstrap request authorizes only the approved project canvas and exact target root; it does not authorize unrelated projects, dependencies, indexes, plugins, services, commits, or domain assumptions.

## When to Activate

Use this skill when:
- creating a new project from an idea or concept note;
- creating a focused task environment, even without code, Git, or a predefined
  folder structure;
- formalizing a zero-state or partially scaffolded repository;
- extracting an explicitly selected capability from legacy local code;
- creating a standalone project from an explicitly selected upstream feature;
- establishing project governance, architecture, capability gates, and a minimal Pi skill portfolio.

Do not use it for ordinary feature work in an established project or for broad repository migration without a separately approved scope.

## Priority and Hard Safety Boundaries

This skill is subordinate to system, developer, current host rules, target-project rules once created, and explicit user instructions.

- Confirm one exact target root before writes. If it differs from the current trusted project, require the user-supplied exact path; never infer a parent or sibling destination.
- Inspect target existence, symlinks, Git state, and unexpected content before mutation. Never overwrite a non-empty target or existing file without exact review and authorization.
- Do not seek, copy, or preserve secrets, credentials, `.env`, `.ssh`, keychains,
  or plugin credential/config data. Do not inspect unrelated personal sessions,
  private datasets, or production payloads. Task-relevant private documents may
  be used when supplied or authorized by the user; do not ingest them merely to
  initialize an environment.
- Do not execute imported legacy/upstream scripts, install their dependencies, run services, contact APIs, or grant network access during intake.
- Do not use destructive Git/filesystem commands, broad staging, commits, pushes, force operations, or directory replacement.
- Protect unrelated staged, unstaged, and untracked work in both source and target repositories.
- Package installation, network retrieval, optional code/doc index onboarding, Obsidian provisioning, plugin copying, and skills-index writes are separate optional operations with their own approvals.
- Stop after two failures with the same root cause; report the command/tool, relevant error, hypothesis, and safest next step.

## Documentation Strategy

Use evidence relevant to the target, not another project's architecture:

1. effective runtime and current/target host rules;
2. user-approved project canvas and source material;
3. current Pi documentation:
   - `packages/coding-agent/docs/skills.md` (in your Pi/OMP installation or official docs);
   - `packages/coding-agent/docs/configuration.md`;
4. current official documentation or Context7 for selected third-party libraries/APIs;
5. licenses, security advisories, and upstream documentation for extracted code.

A successful project is not an authoritative template for a different domain. Reuse workflow patterns only after re-validating stack, privacy, architecture, gates, and ownership.

## Compact Path: Small Projects and Task Environments

Use this path by default for a small, bounded workspace. A project may be a
case, investigation, document workflow, software project, or a mixture. Its
directory structure is a decision, not a prerequisite or a fixed template.

For this path, the steps below replace the expanded canvas, architecture
paperwork, skill ledger, software scaffold, report, and checklist later in this
skill. Shared safety boundaries and applicable tooling approvals still apply.
Use the expanded process only when actual complexity justifies it.

1. **Resolve only material gaps.** Use `grill-me` when available, otherwise the
   same focused interview: use current context first, offer defaults, ask only
   what changes the next action. Do not require source documents to create an
   environment or repeat decisions the user already made.
2. **Verify one exact root.** Obtain the user-supplied target path, check
   existence, symlinks, applicable rules, existing content, and Git state when
   relevant. An approved absent target is normal; do not overwrite existing work.
3. **Agree a short brief and write set.** Purpose/result; exact root; needed
   rules, tools and data boundaries; proposed files; completion check. Reuse
   explicit approval already given for that exact scope; ask only for missing
   authorization. No separate canvas file or approval of every routine step.
4. **Create only what the work needs.** Usually a short `AGENTS.md` plus one
   working note is enough. Add folders, `.pi` settings, skills, scripts, or
   extensions only for an identified need. Git, manifests, architecture files,
   ADRs, indexes, and a new custom skill are not prerequisites.
5. **Reuse capabilities selectively.** Prefer approved existing global/shared
   tools and scripts over copies. A short selection and reason suffice; do not
   inventory the whole skill collection or create a lifecycle ledger. Do not
   call, probe, or repeatedly propose a tool the user excluded.
6. **Verify and report briefly.** Check created content, references, skill/config
   validity where applicable, and bounded target state. Report changed paths,
   actual checks, and any remaining blocker. Distinguish available, configured,
   and actually tested integrations.

Keep global rules global. Use the current `AGENTS.md` as a source of relevant
clauses, not as a file to clone wholesale into unrelated projects. A case's
local rules should define its purpose and boundaries, not inherit another
project's compiler, coding stack, delegation process, or document corpus.

For document work, keep original ownership and source IDs explicit. An empty
archive does not prevent workspace creation; population and OCR are later tasks
unless requested. Select the intended Obsidian vault explicitly before vault
access; an automatically selected open vault is not proof of the right target.
Local storage does not imply local model processing: unresolved disclosure
policy blocks sensitive reads, not creation of an empty workspace.

## Intake Modes

| Mode | Allowed input | Additional gate |
|---|---|---|
| **Pure Greenfield** | user idea, approved concept text | resolve architecture-impacting unknowns before writes |
| **Zero-State Formalization** | existing sparse target with no history or implementation | inventory and preserve every existing file |
| **Legacy Harvest** | exact local source root and selected capability | static audit, license/provenance, secrets and dependency review before copying |
| **Upstream Extraction** | exact repository/URL and selected capability | explicit network/retrieval approval, license and provenance review; no percentage-based stripping claims |

Legacy/upstream modes do not authorize bulk copying. Copy only identified files/contracts after reviewing imports, licenses, generated artifacts, build scripts, install hooks, and secret-like paths.

## Decision Readiness Gate

Do not use an invented numeric clarity score. Record each decision as `resolved`, `delegated default`, or `blocking unknown`.

For the expanded path, resolve the applicable decisions before scaffolding.
Do not require a software stack, runtime, or release plan for non-software work.

| Decision block | Required evidence |
|---|---|
| Mission and user | one-sentence outcome and primary user |
| Input/output contract | concrete inputs, outputs, data sensitivity, failure behavior |
| Runtime/workspace kind | casework, research, documents, CLI, library, desktop, service, web, data/ML, embedded, or mixed |
| Stack constraints | language/runtime, supported platforms, dependency/network policy |
| State and side effects | storage ownership, filesystem/network/process behavior |
| Security/privacy | secrets, personal data, trust boundaries, retention/redaction |
| MVP and exclusions | testable v0.1 capabilities and explicit deferred work |
| Lifecycle and support | expected maintenance, research, debugging, scaling horizon, and human-operability needs after v0.1 |
| Acceptance | observable checks proving bootstrap completion |

Ask one bounded batch of focused questions only for blocking unknowns. Offer evidence-backed defaults, but label them as proposals and never treat silence as approval for architecture, privacy, cost, destructive, or external-system decisions.

## End-to-End Lifecycle

```text
Preflight -> Intake & Evidence -> Project Canvas Approval -> Architecture
-> Skill Portfolio Decision -> Minimal Scaffold -> Optional Tooling Gates -> Post-Verification
```

### 1. Preflight: Root, State, and Authorization

Before writes:

1. resolve the exact target root without following unsafe symlinks;
2. determine whether it is absent, empty, sparse, or established;
3. inspect only bounded top-level metadata and applicable context files;
4. detect Git state, including zero-history repositories;
5. record source roots separately for legacy/upstream modes;
6. define exact allowed write paths and out-of-scope paths.

Safe recipes after replacing placeholders with verified values:

```bash
# Bounded target inventory
find <verified-target-root> -mindepth 1 -maxdepth 2 \
  -not -path '*/.git/*' -not -path '*/node_modules/*' -not -path '*/.venv/*' \
  -print | head -n 160

# Zero-state-safe Git check
git -C <verified-target-root> rev-parse --is-inside-work-tree 2>/dev/null || echo "Not a Git worktree"
git -C <verified-target-root> log --oneline -10 2>/dev/null || echo "Initial repository: no history"
```

An absent approved greenfield target is expected, not a failure. A missing
required source, permission error, symlink ambiguity, or unexpected existing
content blocks the affected mutation until resolved.

### 2. Intake and Safe Provenance

Capture source provenance only after the canvas authorizes project-local documentation.

- Preserve a safe reference, source identifier, license, retrieval date when relevant, and hash of an explicitly approved non-secret artifact.
- Do not copy a raw prompt, repository dump, personal path, or source document byte-exact when it may contain sensitive content.
- Prefer a redacted summary plus a hash/reference to the approved source.
- Do not claim filesystem immutability. Governance labels such as `Status: Source record` are documentation, not access control.
- Claims use `verified`, `hypothesis`, `rejected`, or `unknown`, with exact evidence and date where freshness matters.

Third-party facts are verified through current official documentation or Context7 before code/configuration that depends on them. Web retrieval is read-only and separately authorized when not already part of the user's request.

### 3. Project Canvas and Explicit Approval

Present a compact canvas before creating project files:

```text
Project: <name>
Exact root: <path and current state>
Mode: greenfield | zero-state | legacy | upstream
Mission/user: <outcome and user>
Input -> transformation -> output: <contract>
Runtime/archetype: <evidence-backed choice>
Stack/dependency policy: <languages, package manager, network/install constraints>
State/side effects: <storage and external behavior>
Privacy/security: <trust boundaries and forbidden retention>
MVP v0.1: <testable capabilities>
Lifecycle/support horizon: <maintenance, research, debugging, scaling, and human tooling>
Deferred/out of scope: <explicit list>
Acceptance checks: <observable checks>
Proposed write set: <bounded paths>
Blocking unknowns: <none or list>
```

Require explicit canvas approval before scaffolding. If the target already contains user work, approval must also cover each existing file to be edited.

### 4. Architecture and Governance

Create only artifacts justified by the canvas:

- `AGENTS.md` with scope, language, safety, data/tool boundaries, and verification
  rules; coding and Git rules only when applicable;
- `architecture/system-context.md` with system/trust boundary and explicit dependency direction;
- `architecture/capability-register.md` with capabilities, owners, gates, and acceptance evidence;
- `decisions/ADR-001-*.md` only for an actual foundational decision;
- capability specs for the immediate implementation boundary, not every imagined feature.

Do not impose fixed Gate 1..4 semantics. Define gates only when useful and name their actual exit criteria. Do not copy another project's module graph, stack, metrics, or safety model.

For non-trivial software architecture, apply `spec-kernel` and the universal `architecture-spine`; after contracts stabilize, decide whether a project-specific architecture profile is justified.

### 5. Skill Selection

For the expanded path, inventory only relevant source and existing target
skills. For the compact path, a short selection is sufficient. Before copying
or enabling a candidate, read its `SKILL.md`; inspect bundled scripts statically
before execution. Do not duplicate a globally available skill without a reason.

Classify each candidate:

| Classification | Meaning | Default action |
|---|---|---|
| **Universal core** | compatible workflow with no foreign domain assumptions | consider copying if activated by project work |
| **Project-specific template** | useful method requiring target contracts | adapt after architecture is approved |
| **Domain-specific** | embeds another product's stack, gates, paths, metrics, or data | reject unchanged; adapt or omit |
| **Phase-optional** | useful for an accepted later lifecycle phase, maintenance, research, or operations need | compare progressive-disclosure cost and reactivation risk; retain, disable, or defer explicitly |
| **Unaudited/incompatible** | unknown scripts, conflicts, unavailable tools, unsafe behavior | do not copy or enable |

Produce a Skills Decision Ledger:

```text
Skill | Classification | State now | Lifecycle trigger | Discovery/activation cost | Evidence and reason
```

Rules:

1. Minimal does not mean arbitrary: include every skill required by accepted near-term or lifecycle work and omit unrelated capabilities.
2. Never bulk-copy `.pi/skills/` or assume every workspace skill belongs in the target.
3. Never copy a domain-specific skill unchanged into another domain.
4. For coding projects, evaluate at least surgical coding, verification, specification, architecture, research/API, domain/UI, maintenance, debugging, and scaling needs; selection remains evidence-based.
5. After architecture contracts stabilize, consider project-specific profiles such as `[project-slug]-architecture-spine` and `[project-slug]-evolution-advisor`.
6. If universal and specialized versions remain discoverable together, use unique folder/frontmatter names; never leave duplicate names.
7. Update `AGENTS.md` references to exact selected paths and verify every referenced skill exists.
8. Validate every copied/created skill with an already-installed `quick_validate.py`; install no validator.
9. Do not execute bundled scripts until static audit and governing approval permit it.
10. Do not park an unrelated optional skill inside discoverable `.pi/skills/`. An explicitly approved lifecycle skill may remain discoverable when progressive-disclosure overhead is bounded, its activation trigger is concrete, and the ledger explains why forgetting it is riskier than retaining it.
11. Record a reactivation trigger for capabilities actually accepted for a later
    phase; do not catalogue unrelated skills for hypothetical future work.

### 6. Minimal Scaffold

Create only directories and files required by the approved MVP and selected stack:

- one canonical manifest/package-manager configuration;
- source/package skeleton for the immediate capabilities;
- targeted unit/integration test locations when justified;
- `.gitignore`, README, and minimal configuration contracts;
- research/docs folders only when the project workflow requires them.

Do not create duplicate dependency sources such as both `requirements.txt` and `pyproject.toml` unless the approved toolchain requires both. Do not add dependencies or lockfiles without approval and current documentation. Avoid empty speculative modules, services, migrations, Docker files, data trees, or CI workflows.

Before each edit, read the exact current target. Use precise writes/edits and preserve unrelated content.

### 7. Git Gate

If the target is not a Git repository, initialize Git only when canvas approval explicitly includes it:

```bash
git -C <verified-target-root> init
```

Do not stage or commit. After scaffolding, report the working tree as `reviewable with expected untracked/modified files`, not clean. Use target-specific `git status --short -- <paths>` and never broad staging.

### 8. Optional Tooling Gates

#### Lifecycle and Resource Decision

Do not infer that tooling should be deleted merely because it is not required to execute the MVP today. Before retaining, disabling, deferring, or rejecting a skill, extension, service, index, or human-operability aid, distinguish its actual cost layer:

- **Progressive skill:** name/description discovery cost versus full body loaded only on demand.
- **Extension:** source footprint, startup hooks, active tool schemas/prompt guidance, event handlers, and trust surface.
- **External service/process:** idle memory/CPU/PIDs, network behavior, version pinning, and lifecycle ownership; removing an extension may not stop its service.
- **Index/corpus:** approval scope, build CPU/disk, freshness, sensitive content, and watcher behavior.
- **Human tooling:** notifications, diagnostics, and other ergonomics whose value is user productivity rather than application runtime.

Use observed measurements when available and otherwise label cost `unknown`; do not invent token, latency, or savings numbers. Evaluate repository bytes, always-on provider context, startup/idle/invocation work, network/process side effects, maintenance/provenance burden, reversibility, and the cost of the agent forgetting the capability.

Record one explicit state:

```text
retain-active | retain-disabled/fail-closed | defer-nondiscoverable | reject
```

A retained-disabled tool still requires explicit approval, an observable disabled default, no unauthorized process/network/index action, an exact activation trigger, and rollback instructions. A deferred tool needs an agent-visible reactivation trigger. Keep application runtime constraints separate from developer research/tooling behavior; an offline application may still use separately approved on-demand developer research tools.

#### Optional Code/Doc Indexing

An optional local code/doc index is not a bootstrap completion requirement. If the user excludes
it, skip it without probes, onboarding, or repeated approval requests, subject
to higher-priority host routing rules.

- Activate project-index onboarding only after explicit onboarding approval.
- Initialize policies/watchers disabled and propose the smallest exact code/docs scope.
- Do not index, adopt, broaden, add data, or enable watchers automatically.
- If approval is absent, continue with bounded native tools and record either `installed/configured-disabled` or `deferred-nondiscoverable` according to the approved lifecycle/resource decision. Never report configured-disabled as indexed or ready.

#### Research and Web Extraction

Context7 is preferred for versioned third-party library APIs, but it does not replace current pricing, product pages, release announcements, issue trackers, or guarded dynamic extraction. Evaluate search/fetch tooling through the lifecycle/resource decision above.

- Prefer a bounded escalation ladder: project evidence -> Context7 -> web search -> static page extraction -> guarded dynamic extraction -> empirical check.
- Retained research extensions must perform no startup network request unless separately approved; network occurs only for an authorized research task.
- Dynamic JavaScript, service changes, credentials, login, and state-changing browsing remain separate approval gates.
- Record external service ownership and measured idle cost separately from the small repository extension that calls it.

#### Obsidian

Obsidian project-vault provisioning is optional and requires explicit approval of exact copied settings/plugins and write targets.

- Never run any vault-provisioning helper script automatically.
- Inspect the current script statically before use. If it can replace existing directories, copy plugin data/configuration, or lacks dry-run, require a dedicated safer plan or do not run it.
- Never use or modify a personal vault unless explicitly requested.
- Default auto-open, auto-write, and destructive workflows to disabled.

#### Skills Index

A skills index is optional metadata.

- Run `sync_skills_index.py` without `--apply` for preview only after the portfolio is validated.
- Inspect exact output targets and target Git state.
- Use `--apply` only with explicit authorization; never write indexes to inferred sibling projects or personal vaults.

#### Dependencies and Services

Do not install dependencies, start containers/services, or run migrations during bootstrap unless separately approved. Prefer manifest/schema validation and document exact next commands instead.

### 9. Post-Verification

Verify the observable artifact, not just command exit:

1. read back `AGENTS.md`, architecture contracts, manifests, and each created skill;
2. run `quick_validate.py` for every selected skill;
3. verify unique skill names and exact `AGENTS.md` references;
4. run syntax/config checks that require no installation;
5. confirm forbidden secrets/raw inputs were not copied;
6. inspect target-specific Git status and bounded file inventory;
7. report skipped tests/tools and why;
8. verify the tooling ledger distinguishes active, disabled, deferred, service, and index states;
9. list lifecycle triggers, measured/unknown overhead, deferred skills/tooling, and the approval needed later.

Do not claim tests passed when no implementation/tests exist, that an index is equipped before adoption, or that the worktree is clean when bootstrap files are untracked.

## End-to-End Simulations

### Compact Path: Empty Case Workspace

The user wants one administrative case environment with Paperless and Obsidian,
but no documents yet. Ask only for unresolved location, purpose, and material
tool/data choices; propose minimal rules and a working note. Confirm the exact
write scope, create only those artifacts, and verify references and content.
Do not import case files, run OCR, require software architecture, create a new
extension, or probe an excluded index. If the wrong vault is auto-detected,
defer vault access until the intended target is selected; do not block safe
creation of the approved non-vault files.

### Happy Path: Pi-Ready Local Application

The user approves one exact empty root and canvas. The bootstrap creates minimal governance/architecture/manifest/source/test artifacts, evaluates the base skill inventory, keeps only evidence-backed near-term or lifecycle skills, adapts domain profiles after contracts exist, validates names/references, records optional tooling as active, configured-disabled, or deferred with exact triggers, leaves indexing/Obsidian mutation separately approval-gated, and reports expected untracked files.

### Conflict Path: Foreign Domain Skill

A source skill recommends another project's stack, gates, paths, or metrics. Classify it `domain-specific`; do not copy unchanged. Either omit it or create a uniquely named project profile from accepted target evidence, then validate and update exact `AGENTS.md` references.

### Zero-State Path

A Git repository has no commits and all bootstrap artifacts are untracked. History checks degrade safely; verification uses exact readback and target status rather than `git diff` or a false clean-worktree claim.

### Existing Target Path

Unexpected files or a symlink are present. Stop before writing, inventory bounded metadata, and ask for exact preservation/overwrite scope.

### Missing Tool or Runner

Do not install it automatically. Use an allowed lightweight validation fallback and report the limitation. After two failures with the same root cause, stop.

## Bootstrap Report

For the compact path, use only changed paths, checks, and remaining blockers or
the next action. The detailed format and checklist below are for the expanded
path; neither requires creating additional report files.

```text
Bootstrap result: complete | partial | blocked
Project/root/mode: <exact values>
Canvas approval: <evidence/state>
Created/changed paths: <bounded list>
Architecture/capabilities: <artifacts and gates>
Skills Decision Ledger: <retained/adapted/disabled/deferred/rejected summary plus triggers>
Skill validation/name/reference checks: <PASS/FAIL/SKIPPED>
Git state: <zero-history/history; expected target changes>
Developer tooling: <active/disabled/deferred states; prompt/startup/idle/invocation cost; service ownership>
Index / Obsidian / dependencies: <enabled with approval | configured-disabled | deferred | not applicable>
Verification: <checks and observable results>
Residual risks/blockers: <list or none>
Next task: <one scoped implementation/spec action>
```

## Final Checklist

- [ ] Exact root, current state, allowed writes, and canvas were approved.
- [ ] No secrets, sensitive raw inputs, unrelated files, or foreign project assumptions were copied.
- [ ] Architecture, privacy, state, side effects, MVP, exclusions, and acceptance are explicit.
- [ ] Skills Decision Ledger covers required candidates, lifecycle value, overhead, activation state, and reactivation triggers.
- [ ] Domain skills were adapted/renamed or rejected, never copied blindly.
- [ ] Every selected skill validates; names are unique; `AGENTS.md` references exist.
- [ ] Skills, extensions, external services, indexes, and human tooling were costed separately rather than treated as one optional-tooling category.
- [ ] Optional indexes, Obsidian, research tools, dependencies, services, and Git actions followed separate gates.
- [ ] Current disk state was verified before writes and after bootstrap.
- [ ] Zero-history, missing tools, and failed commands degraded safely.
- [ ] Final report distinguishes complete, partial, blocked, and deferred work truthfully.
