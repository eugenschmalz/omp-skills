# Evidence and Report Gates

Read only the section needed for durable evidence, mixed-component decisions, a transition, or a requested detailed report. This reference does not add mandatory phases to `SKILL.md`; its materiality and stopping rules apply throughout. Higher-priority runtime and host rules govern every action.

## 1. Optional Durable Evidence Ledger

Default to a compact in-context record. Create `evidence-ledger.md` only when a planned handoff/compaction, long-running evidence collection, or user-requested record needs durable recovery. Use the existing permitted temporary audit root after identity is established. Update changed evidence/decisions at useful milestones and before a planned transition, not after every tool or phase. An unexpected pause stops tools immediately; update only on resume.

If writes are forbidden, keep the bounded record in context and state any loss-of-recovery limitation. Do not request write permission solely for ledger compliance or claim that compaction preserves missing primary evidence.

Use only the necessary parts of this optional template; no empty matrices are required:

```markdown
# Audit Evidence Ledger

## Identity and Scope
- Exact source/version/ref:
- Audit root:
- User goal and hard constraints:
- Allowed and forbidden actions:
- Applicable host rules:

## Phase State
| Phase | State | Evidence | Open question / repeat trigger |
|---|---|---|---|

## Resource and Exposure Matrix
| Component | Class | Loaded/executed when | Filterable by Pi | Evidence |
|---|---|---|---|---|

## Claim Ledger
| ID | Component | Claim | State | Severity | Confidence | Trigger and impact | Mitigations | Evidence | Static/runtime boundary |
|---|---|---|---|---|---|---|---|---|---|

## Provenance Matrix
| Dimension | State | Evidence | Limitation |
|---|---|---|---|

## Decisions
- Current decision and evidence-backed closed findings:
- Component dispositions:
- Rejected hypotheses and reason:

## Next Exact Action
- ...
```

Rules:

- Use exact file/symbol/line, command result, digest, or authoritative documentation references; do not paste large raw outputs.
- Never store secrets, credentials, raw session payloads, hidden prompts, or unredacted scanner findings.
- Mark volatile observations with a repeat trigger. A timestamp alone is not freshness evidence.
- A bare prior model claim is not primary evidence. Reuse evidence-linked closed findings after checking artifact, exposure, requirements, and relevant host/toolchain freshness; do not re-prove unchanged facts solely because the author/model changed.
- Record the artifact digest/commit, effective filters, checked file closure, and relevant dependencies/toolchain. A local Git HEAD alone does not cover dirty/untracked files; changing dependencies or local content may invalidate prior conclusions.
- After transition, re-read available compact evidence/ledger and current rules. Read primary files again only for changed, unsupported, contradictory, or unresolved material claims and their dependent reachability.
- A requested human pause means return control immediately. Do not call `sleep`, poll, or continue tools.

## 2. Finding Classification

Keep evidence state, severity, and confidence separate.

### Evidence state

- **Confirmed**: directly established by inspected source, metadata, authoritative contract contradiction, or a safe reproduction.
- **Probable**: a strong reachable path exists, but runtime or an external precondition was not verified.
- **Verification gap**: material unknown that cannot yet be called a defect. Put it under residual risk, not confirmed findings.

### Severity

- **P0 Critical**: credible immediate compromise, destructive loss, or system-wide failure on an unavoidable path.
- **P1 High**: likely major security, correctness, compatibility, or availability failure on a realistic path.
- **P2 Medium**: bounded but real defect or missing control with meaningful impact.
- **P3 Low**: minor concrete defect; never use this for style-only concerns.

For every Confirmed or Probable finding record:

- affected component and reachable path;
- realistic actor/input/precondition;
- trigger and observable impact;
- existing mitigating controls;
- static or runtime evidence boundary;
- confidence: `high`, `medium`, or `low`.

Do not label ordinary process inheritance, shell execution, network access, or destructive cleanup as a vulnerability without a concrete trust boundary and unsafe trigger. Record runtime/resource values as `measured`, `estimated`, or `unknown`; static inspection does not produce a measured runtime result.

## 3. Resource and Exposure Classes

Classify package contents by effective behavior rather than directory name alone:

1. **Loaded Pi resources**: extensions, skills, prompts, and themes selected by the Pi manifest/conventions and effective package filters.
2. **Bundled inactive artifacts**: files shipped in the artifact but not discovered by the effective Pi resource configuration. Record how they could become active, such as explicit settings or manual invocation.
3. **Package executables**: `package.json` `bin`, vendored/native executables, and callable helper CLIs.
4. **Install/dependency lifecycle**: package-manager scripts, dependency resolution, and transitive lifecycle behavior.

Pi package filters cover only loaded Pi extensions, skills, prompts, and themes. They do not remove, disable, or enforce non-invocation of `package.json` bins, install scripts, dependencies, or arbitrary bundled files. If a hard requirement is to exclude such a surface, recommend a different artifact, reviewed fork/vendor subset, or separately verified execution policy; never call that `filter-only`.

When auditing a bundled skill, report separately:

- Pi structural validity according to current Pi documentation;
- Agent Skills portability warnings when relevant;
- local project validator/gate results;
- whether the skill is actually loaded by this package.

A local quality gate must not be presented as a universal Pi validity requirement.

## 4. Provenance State Model

Report independent dimensions instead of one overloaded “provenance verified” claim:

| Dimension | Allowed states | Meaning |
|---|---|---|
| Transport integrity | `verified`, `partial`, `unverified`, `unavailable` | Received bytes match checked registry/hash/ref evidence. |
| Publisher/authenticity | `verified`, `advertised-only`, `unverified`, `unavailable` | Signature/attestation identity was independently verified, merely published/fetched, not verified, or absent. |
| Git object authenticity | `signed-verified`, `unsigned`, `unverified`, `unavailable` | Tag/commit signature state. |
| Artifact/source correspondence | `verified`, `partial`, `unverified`, `unavailable` | Published artifact matches the inspected source/build to the stated extent. |

Use `verified` only when the verification operation and result are recorded. Registry SRI verifies transport integrity, not publisher identity. Fetching attestation metadata or a Sigstore bundle without cryptographic verification is `advertised-only`, not `verified`.

## 5. Mixed-Component Aggregation

A standard/deep audit receives exactly one top-level verdict; triage uses only `not-assessed` and does not need this aggregation procedure. Do not average component risk or concatenate verdict tokens.

First choose the least-privilege effective path that satisfies the user goal, then evaluate all exposure that remains on that path. Record one scope recommendation from `inspect-only`, `sandbox`, `temporary`, `project-local`, `global`, or `fork-or-vendor`; do not use the ambiguous label `filter-only`.

1. Apply only verified Pi filters to extensions, skills, prompts, and themes.
2. Include unavoidable install/dependency behavior and package executables in the remaining exposure.
3. Record each component with one non-verdict disposition:
   - `use`;
   - `exclude-with-pi-filter`;
   - `leave-disabled`;
   - `do-not-invoke`;
   - `fork-or-vendor`;
   - `not-applicable`.
4. Assign one package verdict:
   - `safe-to-install`: the exact artifact and intended exposure have no material blocker in inspected evidence; this is not a guarantee.
   - `install-with-filters`: exact documented Pi resource filters remove every unwanted loaded resource, while install/dependency/bin exposure is independently acceptable.
   - `needs-review`: a named material question remains, or the intended path requires an unverified correction, runtime check, or enforceable control. Missing optional measurements, signatures, or inactive-file inspection alone do not qualify.
   - `reject`: the exact artifact violates a hard requirement or has an unavoidable Confirmed P0/P1 condition on the intended path.

A component being unsuitable for one host architecture is not automatically a package-wide security rejection. Put architecture/product fit in component disposition and `Conflicts/Overlap`, then aggregate against the actual user goal.

## 6. Targeted Handoff and Final Evidence Check

Before a planned transition, preserve exact identity/fingerprints, exposure, constraints, closed evidence-backed findings, unresolved questions, and one next action. Use the optional ledger when permitted; otherwise disclose the recovery gap. Never change compaction settings or continue tools after a user pause.

After transition, check freshness of that evidence. Reuse unchanged, supported decisions. A model switch, summary, mixed package, or different report author alone is not a reason for another full audit. If a summary lost a material qualifier or mitigation, recover only the affected primary evidence and dependent claims; do not silently assume either safety or danger.

Perform one final evidence check in the current model. A targeted re-adjudication is justified by changed source/exposure/requirements, a missing material evidence link, conflicting authoritative evidence, or a newly proposed P0/P1 finding. Evaluate the claim against source and actual impact, not a prior requested verdict. Report whether checking was independent only if relevant; another model/provider is not required or launched automatically.

If an explicitly requested renderer rewrites the report, preserve settled verdict, dispositions, evidence states, severities, and limitations. New substantive contradictions reopen only their affected claims; formatting corrections need only structural validation. Do not create a reviewer/renderer pipeline solely to format a report.

Finish when enough evidence supports the intended decision. Repeating the same closed question needs new evidence, not merely lower confidence after a handoff. If blocked, return the concrete question and smallest permitted next action rather than entering a new audit cycle.

## 7. Saved Report Validation

The normal reply uses the compact content in `SKILL.md`; do not save a file just to run a checker. For an already saved report, use its explicit profile:

```bash
python3 "$skill_root/scripts/validate_audit_report.py" "$audit_dir/final-report.md" --profile compact
python3 "$skill_root/scripts/validate_audit_report.py" "$audit_dir/final-report.md" --profile detailed
```

Choose one command, not both. Resolve paths first and read the checker before its first execution after changes. It reads one explicit regular Markdown file, rejects symlinks/oversized input, writes nothing, and checks structure only. Existing calls without `--profile` retain the detailed contract. Review depth (`triage`/`standard`/`deep`) is not report profile (`compact`/`detailed`).

A PASS does not establish semantic correctness, completeness, package safety, or authorization. If Python/execution is unavailable, check the same invariants manually and report the limitation without installing tooling. A positive verdict must have no known blocker in either findings or limitations; the checker cannot infer reachability/materiality from prose.

## 8. Detailed Audit Report (Optional)

Use for an explicit detailed-report request or when complex evidence/component decisions would become unclear in a compact reply. Not for triage. Delete unused alternative/example bullets and choose one value per field. A full report does not require additional scans or verification operations solely to replace an honest unknown. Mark the materiality of unknowns in Risks and apply the same verdict rules as the compact format.

```text
Package: <name>@<version or ref>
Source: <npm/git/url/local>
Goal: <why user wants it>

Resources:
- Loaded Pi extensions: <list or none>
- Loaded Pi skills: <list or none>
- Loaded Pi prompts: <list or none>
- Loaded Pi themes: <list or none>
- Bundled inactive artifacts: <list or none>
- Package executables/bin: <list or none>
- Install/dependency lifecycle: <summary>

Evidence:
- Identity: <exact name/version or URL/ref/commit>
- Transport integrity: <verified|partial|unverified|unavailable> - <evidence>
- Publisher/authenticity: <verified|advertised-only|unverified|unavailable> - <evidence>
- Git object authenticity: <signed-verified|unsigned|unverified|unavailable> - <evidence>
- Artifact/source correspondence: <verified|partial|unverified|unavailable> - <evidence>
- Audit toolchain: <actual Python/npm/Git and Pi wrapper parity or unknown>
- Maintenance: <bounded signals, unknown, or not requested>
- Inspected scope: <entrypoints/import closure/files>
- Verification: <commands, exit semantics, scanner egress, limitations>

Findings:
- [P0|P1|P2|P3][Confirmed|Probable][confidence: high|medium|low] <component - claim, trigger/impact, mitigations, evidence>
- None confirmed.

Risks:
- [Verification gap][confidence: high|medium|low] <unknown, blocking/non-blocking reason>
- None identified.

Runtime/Overhead:
- Startup: <measured|estimated|unknown> - <level and evidence>
- Idle: <measured|estimated|unknown> - <level and evidence>
- Per-turn/tool-call: <measured|estimated|unknown> - <level and evidence>
- Prompt/token impact: <measured|estimated|unknown> - <amount and evidence>
- Persistence/disk growth: <measured|estimated|unknown> - <paths, frequency, controls>
- Scope recommendation: <inspect-only|sandbox|temporary|project-local|global|fork-or-vendor> - <reason>

Component dispositions:
- <component>: <use|exclude-with-pi-filter|leave-disabled|do-not-invoke|fork-or-vendor|not-applicable> - <reason>

Conflicts/Overlap:
- <concrete overlapping obligations, installed tools, or host constraints>

Verdict: <safe-to-install|install-with-filters|needs-review|reject>
Recommended next step: <one bounded action; no unapproved execution or installation>
```

## 9. Maintainer Acceptance

Use `references/review-scenarios.md` (relative to the skill root) when changing this skill's behavior. Those neutral workflow scenarios are not extra mandatory steps for each package audit. Archive/report unit tests validate mechanics, not the model's security judgment or efficiency.
