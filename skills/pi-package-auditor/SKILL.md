---
name: pi-package-auditor
description: "Use when triaging, comparing, auditing, or following up on a concrete third-party Pi package from pi.dev, npm, git, URL, or local path. Covers discovery triage, static pre-install audit, targeted deep review, and upstream follow-up without executing packages. Not for skill audits (skill-auditor), MCP setup (mcp-server-onboarding), or GitHub PRs (github-pr-workflow)."
compatibility: Requires a POSIX/Bash audit environment and Python 3.10+ for the bundled offline npm artifact guard; npm and git are needed only for matching source types. Local Pi docs and scanners are optional and must fall back to verified installed or official equivalents.
---

# Pi Package Auditor

Produce enough evidence for the user's package decision, not an exhaustive security certification. Apply the same behavior-based rules to every package; never add brand, popularity, or version-specific exemptions.

## When to Activate

- The user wants to compare, assess, install, or try a concrete Pi package from pi.dev, npm, Git, URL, or a local path.
- The user asks about that package's safety, usefulness, maintenance, compatibility, or effective resource exposure.
- The user wants to follow up on a previously completed, evidence-linked audit of a concrete package against upstream issues, discussions, commits, pull requests, or releases.
- Do not turn a general Pi question, a command mention, or discussion of this auditor into a package audit.
- Comparing candidates selects triage; it does not authorize auditing every candidate or executing any package.
- Generic GitHub monitoring, repository polling, or issue tracking without a prior package audit baseline does not activate this skill.
- Requests to create, patch, fork, branch, commit, push, or submit a Pull Request belong exclusively to `github-pr-workflow`, not this auditor.
- When an upstream follow-up request lacks a usable exact baseline, route to the standard package audit workflow instead of guessing delta history.

## Choose Review Depth

| Depth | Use when | Work and stopping point |
|---|---|---|
| `triage` | Discover, compare, or explain suitability | Bounded public metadata/docs and resource claims; finish with `not-assessed`, not an installation/security verdict. |
| `standard` | Audit a selected package before installation or trial | Exact artifact, effective exposure, install behavior, reachable code/dependencies and relevant compatibility; stop when the decision is supported. |
| `deep` | A named material uncertainty, concrete unsafe path, or explicit deep-audit request requires it | Extend only affected paths/checks first; do not restart the whole audit or require every optional scanner/metric. |

State the selected depth and intended action briefly. Do not ask the user to choose a depth when their intent is clear. Depth is independent of report length: even a deep review can end in a compact report.

## Safety Rules

- No `pi install`, `pi -e`, package code, npm/package scripts, or extension entrypoint execution during initial static inspection. Installation and diagnostic execution require explicit user approval; the pilot gate is described below, not an automatic follow-up.
- Treat `npm install --package-lock-only` as an install command. If the user forbids all `npm install` operations, skip it even when an optional scanner workflow would otherwise use it.
- A requested human review pause ends the current agent run: return control without `sleep`, polling, or further tool calls.
- Keep acquisition and extraction inside one dedicated temporary audit root; never write package artifacts into the project or user configuration.
- Treat metadata/artifact retrieval as network egress. Confirm the public host; within the requested scope and host rules, do not ask repeatedly for public read-only retrieval. Ask before private/custom hosts, authentication, or credential use.
- Tie audit verdicts to exact npm versions plus checked artifacts, Git commits, or fingerprinted local files. Triage may leave identity unresolved explicitly; never imply a floating reference was audited.
- Pi extensions execute code with full user access. This is a platform capability, not a package-specific vulnerability. `pi -e` is temporary use, not a sandbox; a temporary `HOME` alone does not enforce isolation.
- Do not expose, print, copy, or persist API keys, OAuth tokens, refresh tokens, cookies, private credentials, or unredacted secret-scanner findings.
- Ask before any mutation outside temporary audit directories, and set a bounded tool timeout for every network command.
- Inspect OAuth, credential storage, processes, and servers according to their actual data flows and exposure. Their presence alone is not a defect or automatic deep-review trigger.
- Stop after 2 failures with the same root cause; report the command, relevant error, and current hypothesis instead of retrying.

## Instruction Compatibility Gate

Reconcile the intended action with effective runtime instructions, the user request, and loaded host rules. Record only material constraints and existing approvals, in context by default. Higher-priority rules win; narrow conflicting optional steps and report their effect on the decision. Never edit governing rules or another skill to enable an audit, and never treat a report/handoff as authorization. Ask one bounded question only when an unresolved requirement or permission changes the next action.

## Materiality and Evidence

A blocking claim needs: **reachable behavior -> realistic trigger -> material harm or hard-requirement violation -> smallest check or mitigation**. Full system access, shell/network use, hooks, install scripts, native code, age, or popularity alone do not establish a vulnerability or safety. Repository stars and open source are context, not proof.

- `Confirmed`: directly supported by inspected evidence; `Probable`: a strong reachable path with an unverified precondition. Give each finding its trigger, impact, existing controls, source reference, and high/medium/low confidence.
- Severity: P0 immediate critical compromise/loss; P1 realistic major failure; P2 meaningful bounded defect; P3 minor concrete defect. Style preferences are not security findings.
- An unknown is **Blocking** only when the intended action depends on it and a realistic material consequence cannot be bounded. Examples: unresolved identity/integrity, reachable credential egress, opaque install execution, or required loadability.
- Otherwise label it **Non-blocking** with the reason. Missing optional scans, publisher attestations, runtime metrics, or unrelated inactive-file inspection do not automatically prevent a verdict. A host/user requirement can make the same evidence mandatory.
- Keep security, compatibility/product fit, performance, and operating permission distinct. Conflicting skills require overlapping activation and incompatible concrete obligations, not merely different philosophies.
- Record costs as measured, estimated, or unknown; no invented savings or certainty. Integrity is not publisher authenticity. Compact evidence states only what was actually checked; detailed provenance vocabulary is in `references/evidence-and-report-gates.md`.

## Documentation Strategy

Use documentation from the active Pi installation as the first reference when package behavior is unclear, relative to its source root:

- `packages/coding-agent/docs/packages.md`
- `packages/coding-agent/docs/extensions.md`
- `packages/coding-agent/docs/skills.md`
- `packages/coding-agent/docs/prompt-templates.md`
- `packages/coding-agent/docs/themes.md`

Follow relevant cross-references before recommending installation. If these paths are unavailable, use current official Pi documentation, report the fallback, and do not guess.

## Audit Workflow

### 1. Identify the Package

Record:

- package source: npm, git, URL, local path, or pi.dev link;
- package name and exact version or git ref;
- package type if known: extension, skill, prompt, theme, mixed;
- user goal: install permanently, try temporarily, compare alternatives, or inspect only.

For pi.dev links, use an approved static reader (`read` or `web_fetch`) to identify the underlying source and final public host; a title/slug is not package identity. An unresolved source limits triage and blocks a positive audit verdict. Resolve a floating release to an exact version/commit through bounded metadata rather than asking unnecessarily.

For discovery/comparison, use `evaluate_multiple_packages` when available with the user's hard constraints and no private content/credentials. Its ranking is triage, not a security verdict. Audit selected candidates when the user requests or delegates that audit/installation decision; do not expand a pure shortlist into multiple full audits or ask again for an already delegated selection. If the tool is unavailable, use bounded public metadata and report the limitation.

### 2. Acquire Safely

Read the matching source subsection of `references/acquisition.md` before acquisition. Preserve clean unauthenticated npm/Git environments, exact identity, registry integrity checks, bounded link-free extraction, and local scope boundaries. The unchanged `scripts/verify_and_extract_npm_pack.py` is the npm guard; never replace it with unchecked archive extraction.

Triage can stop after metadata. Standard/deep audits inspect the actual artifact; metadata alone is not source evidence. Do not install tools, execute package scripts, or read personal settings to complete acquisition. Known toolchain differences stay unknown until verified, blocking only when relevant to the chosen action.

### 2.1 Inspect Progressively

Start with bounded inventory, manifest, effective entrypoints, then reachable local imports and runtime dependencies. Inventory all supplied resources; do not equate inventory with line-by-line reading of every inactive example, document, or bundled file. Inspect an inactive artifact deeply only if it becomes reachable or a concrete finding/hard requirement makes it material.

Use OMP-native `find`/`grep`/`lsp` (or configured approved indexed retrieval when host rules require it). Never index temporary packages or broaden a corpus without separate approval. Store large outputs only in the audit root when needed, and read selected ranges. Follow an explicit user budget. Without one, use bounded calls and finish one standard pass rather than asking for an arbitrary time/token budget. Before any further pass name the unresolved material question and how its answer could change the decision. Budget exhaustion means incomplete evidence, not danger or safety.

### 2.2 Keep Only Necessary State

Keep a concise in-context record by default. Read the ledger/handoff sections of `references/evidence-and-report-gates.md` when evidence must survive a transition or is too large to retain reliably. Then keep one `evidence-ledger.md` in the permitted audit root; update changed decisions/evidence at milestones and before a planned transition, not mechanically after every phase. Do not create a directory or multiple reports just to satisfy formatting.

For no-write work, state any recovery limitation rather than creating a ledger. On resume verify artifact/scope freshness, reuse evidence-linked closed decisions, and revisit only changed or unsupported material claims. A pause stops tools immediately; a ledger never grants authority.

### 3. Inspect Package Metadata

Review `package.json` for:

- `name`, `version`, `description`, `license`, `author`, `repository`, `homepage`, `bugs`;
- `pi` manifest entries: `extensions`, `skills`, `prompts`, `themes`;
- `main`, `exports`, `files`, `bin`, `type`, `engines`, `os`, `cpu`, `libc`, `packageManager`;
- `scripts`, especially `preinstall`, `install`, `postinstall`, `prepare`, `prepack`;
- `dependencies`, `devDependencies`, `peerDependencies`, `peerDependenciesMeta`, `optionalDependencies`, `bundledDependencies`;
- native addons (`.node`), WebAssembly, vendored executables, prebuilt binaries, nested archives, build tooling, telemetry packages, network clients, and OAuth/auth libraries.

Record missing source links, broad file inclusion, or lifecycle scripts and determine their relevance. They are investigation signals, not automatic vulnerability findings; inspect the actual executable path and consequences.

### 3.1 Check Pi Core Compatibility

For resources that use the Pi SDK, compare actual imports and peer dependencies against the intended local Pi distribution:

- inspect local Pi package names and versions from `packages/*/package.json` relative to the active Pi installation's source root when available;
- compare imported/peer core packages such as `@earendil-works/pi-coding-agent`, `@earendil-works/pi-ai`, `@earendil-works/pi-tui`, `typebox`, and any legacy/forked namespaces such as `@mariozechner/*`;
- treat `"*"` peer ranges on the bundled core packages documented by Pi (`@earendil-works/pi-ai`, `@earendil-works/pi-agent-core`, `@earendil-works/pi-coding-agent`, `@earendil-works/pi-tui`, `typebox`) as the documented norm, not a defect;
- inspect legacy/forked namespaces, incorrectly bundled/missing peers, and older SDK assumptions for an actual resolution or API mismatch; a type-only import or namespace spelling alone does not prove runtime failure;
- check whether npm peer resolution would install a second Pi core stack instead of using the local Pi runtime;
- unresolved compatibility blocks when the requested capability depends on it; absence of an irrelevant SDK check does not block a theme or prompt-only package.

For a real mismatch, report exact imports/symbols, affected capability, and one concise resolution option. Do not automatically research every release/branch/fork or design a replacement. Broader repair research, patching, forks, dependency installs, and runtime validation are separate user-directed work. A proposed shim is not verified compatibility. Do not execute the affected extension until a safe compatible path is established.

### 3.2 Reconcile Runtime Dependencies and Platform Constraints

From each effective extension entrypoint and reachable local import, inventory static imports/exports, `require()` calls, and literal dynamic imports. Classify each specifier as a local file, Node built-in, Pi bundled core peer, or third-party runtime dependency.

- Pi bundled core imports belong in `peerDependencies` with the documented `"*"` range.
- Other runtime imports belong in `dependencies`; bundled Pi package resources belong in both `dependencies` and `bundledDependencies` as documented by Pi.
- An optional dependency is acceptable only when every absence/platform path is explicitly guarded.
- A missing or dev-only dependency on a required reachable runtime path is a compatibility finding: Pi's default package installation omits development dependencies. Unresolved computed imports are verification gaps until a concrete defect is established; block when material. Wrapper-specific Git behavior does not make dev-only runtime coupling portable.
- Compare `engines`, `os`, `cpu`, and `libc` with the intended Pi runtime. Do not infer compatibility from the auditor's machine alone.

If an approved lockfile-only resolution is performed, inspect the resolved tree for non-registry sources, native packages, and transitive lifecycle scripts (`hasInstallScript` when represented). Absence of that marker is not proof that a dependency cannot execute install-time behavior. Unresolved reachable install behavior keeps `needs-review`.

### 3.3 Assess Maintenance and Provenance When Relevant

When the user asks whether a package is maintained or suitable for adoption, record bounded signals: npm deprecation status and exact publish times, repository archived status, release/tag correspondence, maintainer changes when public evidence exists, and relevant open compatibility/security issues. Age or low activity alone is not proof of risk; label unavailable evidence `unknown`.

Keep transport integrity separate from publisher authenticity and artifact/source correspondence. Say `verified` only with the recorded verification operation/result; an SRI or commit hash alone does not authenticate the publisher, and fetched attestation metadata is only `advertised-only`. Use the detailed provenance matrix only when requested or needed to resolve a material provenance question; report absent assurances without inventing guarantees or automatic blockers.

### 4. Map Resources and Effective Exposure

Build separate inventories for:

- loaded Pi resources: extensions, skills, prompts, and themes selected by the manifest/conventions and effective filters;
- bundled inactive artifacts that Pi does not discover under the effective configuration;
- package executables, including `package.json` `bin` and vendored/native executables;
- install/dependency lifecycle behavior.

Resolve loaded Pi resource entries to exact regular files using Pi's documented lexical glob/exclusion behavior, direct dot-path rules, and explicit symlink-resource boundaries. Record unmatched patterns and any boundary that cannot be inspected safely. If no explicit `pi` manifest exists, check conventional package locations and record that fallback explicitly.

If the user intends package filters, report both the full and effective loaded Pi resource sets. Pi filters cover only extensions, skills, prompts, and themes; they do not remove or disable package bins, install scripts, dependencies, or arbitrary bundled files. A strict exclusion of those surfaces requires a different artifact, reviewed fork/vendor subset, or separately verified execution policy.

### 5. Inspect Reachable Extension Behavior

For each effective extension entrypoint and imported local file, identify:

- registrations: `registerTool`, `registerCommand`, `registerProvider`, shortcuts, flags;
- event hooks: session start, agent start, tool calls, provider requests, resource discovery, prompt/system-prompt modification;
- filesystem operations: `writeFile`, `appendFile`, `mkdir`, `rm`, `unlink`, `chmod`, config/state writes;
- process execution: `spawn`, `exec`, `execSync`, shell commands, global installs;
- network operations: `fetch`, `http`, `https`, WebSocket, SSE, local servers, callback ports;
- auth handling: API keys, OAuth, refresh tokens, credential storage, environment variables;
- model/provider behavior: new providers, endpoint changes, request rewriting, tool disabling/overriding;
- persistence: writes under `.pi/`, `.omp/`, user agent home directories (`~/.omp/` or legacy Pi agent dirs), project files, global config, caches, logs.

Trace local imports enough to understand all side effects reachable during extension load and registered commands/tools.

### 5.1 Runtime, Idle, and Context Overhead

For observed hooks/background work, record only applicable costs: startup work, event frequency, prompt/tool injection, child processes/listeners/watchers, persistence frequency/growth, and opt-out controls. Check actual overlap with active host tools/instructions; do not inventory unrelated installed systems. Separate expected functionality from unintended always-on behavior.

An unmeasured cost is not an automatic blocker. Explain whether a concrete availability, storage, privacy, or user-budget requirement depends on it. Static character counts are not measured billed tokens; caching, model, and workload matter. If that uncertainty changes the decision, use the relevant recipe in `references/optional-checks.md`; otherwise disclose it and finish.

A diagnostic pilot requires completed static checks for the paths it exposes, explicit execution approval, and adequate controls for remaining risks. It does not require a positive final installation verdict, but cannot bypass an execution-safety blocker. A successful pilot never guarantees benign behavior; installation remains a separate authorized action.

### 6. Audit Skills, Prompts, and Themes

For bundled skills, apply skill-audit principles:

- clear activation triggers;
- no unsafe default commands;
- no hardcoded secrets;
- scripts are documented and safe before execution;
- stale references to other harnesses are identified.

Report Pi structural validity, cross-harness portability warnings, local project validator/gate results, and actual package loadability separately. Never convert a local quality gate into a universal Pi requirement unless current Pi documentation independently establishes it.

For prompts, flag instructions that encourage secret disclosure, unsafe shell commands, broad file rewrites, or hidden policy changes.

For themes, verify format and scope. Themes are lower risk but still check for unexpected executable files in the package.

### 7. Optional Automated Scanners

Use a scanner only for a named relevant gap or explicit request, after static review. Load `references/optional-checks.md` for its local/egress/approval contract and verified command recipe. Do not install scanners, download rules/databases, send code to external models, or resolve dependencies automatically. A skipped optional scanner does not itself block a verdict; scanner output is evidence, not proof of safety.

### 8. Targeted Escalation

Escalate a specific path when standard inspection cannot bound a material consequence: opaque install/native/dynamic execution; credential access with an unexplained recipient; unexpected automatic egress; uncontrolled destructive/broad writes; hidden tool/provider changes; unbounded sensitive logging; or a concrete dependency/availability failure.

Minification, native modules, OAuth, local servers, lifecycle scripts, and always-on hooks can be legitimate. Evaluate purpose, reachability, input, destination, controls, and user requirements before classifying them. An unexplained material path warrants `needs-review`, not an invented confirmed vulnerability. Reject only a demonstrated hard-requirement violation or unavoidable Confirmed P0/P1 condition on the intended path; do not restrict functionality merely to produce a finding.

### 9. Verify Once, Decide, and Stop

Triage ends with `not-assessed`: state metadata scope and what remains unaudited. Before a positive standard/deep audit verdict, verify:

- exact artifact identity/integrity or fingerprinted local source, successful acquisition, and unchanged relevant files;
- effective Pi resource resolution and reachable imports/dependencies, plus unavoidable install/bin behavior;
- applicable skill/prompt/theme format and SDK/platform compatibility, using non-executing checks when available;
- material network/auth, writes, hooks, persistence, and conflicts; explicitly classified blocking/non-blocking gaps;
- actual permissions respected, and scanner/runtime evidence labelled only if those checks ran.

A supported `reject` or `needs-review` can end earlier: report the established identity/path evidence, decisive condition, and uncovered scope; do not complete unrelated checks merely for a negative report. A missing optional check is not a failed required check. Unresolved loadability, integrity, or execution behavior remains blocking when the intended action depends on it. A broken inactive example need not block unrelated effective resources. Never hide a material gap to meet a budget.

Use one final evidence check. Reopen a claim only for changed source/scope/requirements, missing material evidence after handoff, a substantive contradiction, or a newly proposed P0/P1 claim. A model switch, mixed package, or report rewrite alone does not require another audit. Use the current model; do not require a separate reviewer/provider. Load the relevant aggregation/handoff section of `references/evidence-and-report-gates.md` only when needed.

Stop when the intended decision is supported and remaining uncertainties cannot materially change it. If blocked, return the exact unresolved question and smallest next action; do not silently start another pass, fork search, or benchmark. Lack of install approval is a permission boundary, not a package defect.

### 10. Recommend a Safe Path

Choose the least-privilege option that still satisfies the user's goal. These are alternatives, not mandatory phases; do not remove desired functionality without a concrete reason or implement a replacement unasked:

- do not install;
- inspect only;
- try temporarily with `pi -e` after the relevant static pilot checks and execution approval;
- install only selected package parts via package filters;
- install a pinned package version;
- fork/vendor a reviewed subset;
- create a small local Pi-native replacement skill or extension.

Use package filters only after npm/git dependency and lifecycle risk is independently acceptable. Filters may reduce loaded Pi resources; they do not make an unsafe installation safe.

For a project-local recommendation (`pi install -l`), state that package commands and subsequent project-resource loading are governed by Pi project trust. Never add `--approve` or persist trust without explicit user authorization; non-interactive runs may otherwise ignore the project package.

## Upstream Follow-up

When following up on a previously completed, evidence-linked package audit against upstream lifecycle events:

- Distinguish workflow boundaries:
  - **Ordinary package audit** (`SKILL.md`): evaluates a new package, version, or candidate artifact from scratch.
  - **Upstream follow-up** (`references/upstream-follow-up.md`): evaluates upstream lifecycle changes (issue, discussion, PR, commit, release) against an existing verified audit baseline without re-auditing unrelated scope.
  - **PR implementation** (`github-pr-workflow`): exclusively owns forks, branches, code patches, tests, commits, pushes, and PR creation. Hand off an evidence packet and stop; do not implement PRs here.
- Load `references/upstream-follow-up.md` only when follow-up mode is active.
- Require an exact baseline identity and evidence links. If no usable baseline exists, route to ordinary package audit.
- Track resolution chain (`unresolved`, `WIP`, `partial`, `fixed-in-main`, `released`, `superseded`) and select channels (`wait`, `discussion/comment`, `public Issue`, `private advisory`, `PR handoff`).
- External publication requires explicit approval of exact target and body, freshness preflight, and post-publication readback.

## Output Format

Default to this compact report in the reply; do not create a file solely for validation. Choose one value per field and include only relevant facts, with exact evidence references. The labels below are the machine-checkable saved format; a normal reply may localize the same information without a second duplicate report.

```text
Package: <identity; explicitly mark any unresolved version/artifact>
Source: <npm/git/url/local>
Goal: <user's decision>
Review: <triage|standard|deep>
Scope: <intended exposure, inspected resources/closure, and what was not executed>
Evidence: <identity/integrity/source references and checks actually performed>
Findings:
- None confirmed.
Limitations:
- Non-blocking: <unknown and why it cannot materially change this decision>
Verdict: <not-assessed|safe-to-install|install-with-filters|needs-review|reject>
Recommended next step: <one bounded action; execution/installation only when authorized>
```

Replace `None confirmed.` with supported findings using `[P2][Confirmed][confidence: high]` (choose actual severity/state/confidence), including trigger, impact, controls, and evidence. Limitations use `Blocking:` or `Non-blocking:`; use `None identified.` only when true. Do not combine a none bullet with findings/gaps. A positive audit verdict cannot coexist with a blocking limitation.

Triage uses only `not-assessed`, meaning no security verdict. Standard/deep use one audit verdict: `safe-to-install` for no material blocker in the exact intended exposure (not a guarantee); `install-with-filters` only for verified effective filters with acceptable install/bin behavior; `needs-review` for a material unresolved question; `reject` only under the targeted escalation rule. Explain any component exclusion and trade-off, not merely a verdict token. A known blocker in Findings also precludes a positive verdict even if Limitations is empty.

For a saved compact report, read the checker before its first use after changes, resolve paths, and run:

```bash
python3 "$skill_root/scripts/validate_audit_report.py" "$audit_dir/final-report.md" --profile compact
```

Use the detailed format in `references/evidence-and-report-gates.md` only when requested or complex evidence/dispositions cannot be expressed clearly in the compact report. Existing checker calls without `--profile` keep the detailed contract for compatibility. For reply-only or no-execution work, check the same invariants manually; no extra file or permission round is required. Validator PASS proves structure, not safety, completeness, or authorization.

## Bundled Files

- `references/acquisition.md` - source-specific clean acquisition and unchanged npm guard usage; load only for acquisition.
- `references/optional-checks.md` - scanner/diagnostic pilot recipes and approval/isolation boundaries; load only for a named check.
- `references/evidence-and-report-gates.md` - optional durable state, detailed report/provenance, aggregation, and targeted handoff; read only the needed section.
- `references/upstream-follow-up.md` - bounded upstream resolution tracking, maintainer interaction gates, escalation rules, and handoff to github-pr-workflow; load only for upstream follow-up.
- `references/review-scenarios.md` - neutral workflow acceptance scenarios and efficiency observations; use when maintaining this skill, not on every package audit.
- `scripts/verify_and_extract_npm_pack.py` - offline integrity checks and bounded link-free extraction to a new destination.
- `scripts/validate_audit_report.py` - read-only stdlib validator for saved compact/detailed report structure, not semantic safety.
- `tests/test_verify_and_extract_npm_pack.py` - unchanged archive guard regressions.
- `tests/test_validate_audit_report.py` - backward-compatible detailed-report regressions.
- `tests/test_compact_audit_report.py` - compact output, triage/verdict separation, materiality labels, and input safety.

## Lifecycle

Retain this universal skill active and on-demand. It starts no service, watcher, index, or reviewer process. Revisit its policy only when Pi behavior changes or observed audits show missed material risks, false blockers, repeated unnecessary work, or broken acceptance scenarios. Do not add a new orchestration/configuration system to manage review depths.
