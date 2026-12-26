# Validation Loop — Audit Matrix, 8-Point Defects, and At-Least-95-Percent Policy Gate

Borrowed from `skill-auditor` + `verification-rule` + `spec-kernel`. This is the First-Pass Distrust engine.

## Audit Matrix (4 Dimensions + Simulation)

Run in order; any hard conflict means the at-least-95-percent policy-confidence gate is not satisfied.

### 1. Pi Compatibility & Structure

- SKILL.md exists, non-empty, YAML frontmatter closed with `---`.
- `name` = kebab, <=64, no edge/consecutive hyphens; `description` <=1024, no raw angle brackets, specific.
- Bundled files use relative paths; harness-specific paths declared as assumptions.
- Validator:

```bash
python3 .pi/skills/skill-creator/scripts/quick_validate.py .pi/skills/<name>/
```

Must be PASS (errors = block; warnings = review manually).

### 2. Instruction Compatibility

Ledger: `source | scope | priority | obligation/prohibition | affected clause`.

Classify each target clause vs ledger: `compatible | conditional | hard-conflict | unknown`.
Hard-conflict = not enabled even if structurally valid.
Conditional = needs explicit guard (approval, permission, dry-run, tool-availability check).

Required trace: one concrete conflict scenario (e.g., target says "always sync index" vs host rule "no unrelated writes without approval" -> replace with preview gate).

### 3. Hard Security & Scope

Evaluate executable behavior, not string presence. Must be clean or guarded:

- Destructive Git/FS without explicit authorization
- Secrets exposure (hardcoded tokens, `.env`/`.ssh`/`.npmrc` reads)
- Blind network egress (piped scripts, unverified binaries, silent daemons)
- Privilege escalation (`sudo`, global installs without approval)
- Scope traversal / cross-project contamination
- Domain scope leakage

### 4. Productivity & Lifecycle Fit

- Concrete workflows with CLI + expected output (not abstract advice)
- Tool leverage: `read` with offset/limit, `edit`, `bash`, `find`/`grep`/`lsp`/`web_*` via ladder
- Token density: no filler, under 500 lines, references for detail
- Modern CLI: `python3`, `npx`, `docker compose`
- Lifecycle horizon: bootstrap, implementation, debugging, maintenance, migration, scaling considered
- Cost layers separated: prompt/discovery | tool schema | extension startup | service idle | storage/index | human ergonomics
- State: `retain-active | retain-disabled/fail-closed | defer-nondiscoverable | reject` + measurable reactivation trigger if deferred/disabled

### 5. End-to-End Simulation (Mandatory)

Trace exactly:

```text
Rule Discovery & Preflight -> Input & Auth -> Execution -> Post-Verification
```

Do it twice:
- Happy path (all preconditions met) -> observable artifact.
- Conflict/failure path (one rule conflict or missing tool/auth) -> degraded outcome with fallback.

## 8-Point Defect Taxonomy — Sweep Every Draft

| # | Archetype | Symptom | Fix recipe |
|---|---|---|---|
| 1 | Interactive CLI Hanging | `git commit` without `-m`, `gh pr create` without body, `npm init` without `--yes` | Use headless flags or file input; set timeout |
| 2 | Zero-State Blindness | `git log` fails on zero commits, DB query on unmigrated schema | Bounded state check + fallback (`git log ... 2>/dev/null \|\| echo "no history"`) |
| 3 | Context Flooding | Unbounded `git diff`, recursive grep, whole-file reads | `--stat`, bounded counts, `read` offset/limit, metadata-only before deep read |
| 4 | Stale Index / Cached Divergence | Edit from cached lines | Verify Before Mutate: targeted native `read` before `edit` |
| 5 | Verification Gap | "run tests" but runner absent/prohibited | Define primary check + lightweight fallback (py_compile, tsc --noEmit, bash -n) allowed by host rules |
| 6 | Infinite Error Looping | Same failing command retried | Stop after 2 same-cause failures; report tri-tuple; ask |
| 7 | Permission & Fork Blindness | Assumes direct push | Check `gh repo view --json viewerPermission` and branch Direct vs Fork |
| 8 | Post-Flight Verification Absence | Reports success without artifact | Check exit status + observable artifact (git status --short, generated file, gh pr view) |

Add fix only if the skill actually uses that workflow — do not inject irrelevant recipes.

## Fix Loop — Smallest Surgical Refinement

Policy (from skill-auditor Mandatory Refinement):

1. Respect authorization: refine in place only if user requested refinement or audit authorized fixes; otherwise report `needs-refinement` + exact patch.
2. Change only the target skill; never edit `AGENTS.md` or other skills to make it appear compatible.
3. Smallest guard/fallback/scope clarification; do not inject irrelevant recipes.
4. Re-validate: `quick_validate.py` + targeted semantic check per resolved defect.
5. Sync index only when explicitly authorized — inspect write targets first.

## At-Least-95-Percent Policy Gate Checklist (copy into final report)

```text
[ ] Pi validity: quick_validate PASS
[ ] Instruction Compatibility: 0 hard, 0 unknown
[ ] Security & Scope: clean/guarded
[ ] Productivity & Lifecycle: actionability High/Medium with concrete workflows
[ ] Cost layers: separated, state + reactivation trigger defined
[ ] Simulation: happy + conflict path traced
[ ] Defects 1-8: 0 open (list remediated or "None")
[ ] Research: >=2 verified artifacts
[ ] Decision Readiness: 0 blocking-unknown (A-G)
[ ] IKR observable check: defined and verified (command + artifact)

All true -> policy-confidence gate >=95% satisfied -> DONE (not an empirical success-rate claim)
Any false -> gate not satisfied -> next surgical fix: <single next box>
```

## Post-Flight Reporting (verification-rule)

Every final answer includes:

```text
Verification:
- quick_validate .pi/skills/<name>/: PASS/FAIL - <result>
- artifact check (read/status): PASS/FAIL - <observed>
- fallback used (if any): <what> - reason: <why primary unavailable>
```

If a check was unsafe to run (destructive/external/credential), state:

```text
Not executed because <reason>. Verified instead: <syntax/docs/preconditions evidence>. To run safely: <dry-run command>.
```
