# Upstream Follow-up Workflow

Load this reference on-demand only when following up on a previously completed, evidence-linked package audit.
Generic GitHub monitoring, periodic repository polling, or PR implementation requests do not use this workflow.
Higher-priority rules and existing approvals constrain every action; this reference grants no execution authority.

## 1. Activation and Required Baseline

Activate this workflow only when:
- The user asks to follow up on a concrete package with a previously completed, evidence-linked audit baseline.
- An upstream lifecycle event (issue, pull request, discussion, commit, or release) may affect the audited package.

Workflows are strictly partitioned:
- Ordinary package audit (`SKILL.md`): Evaluates a new package, version, or candidate artifact from scratch.
- Upstream follow-up (this reference): Evaluates upstream lifecycle progress against an existing verified audit baseline without re-auditing unrelated scope.
- PR implementation (`github-pr-workflow`): Exclusively owns repository forks, branch creation, code patches, test suites, commits, pushes, and PR creation.

Required baseline components:
1. Exact identity for the selected source type, reusing the matching rules in `references/acquisition.md` and `references/evidence-and-report-gates.md`:
   - npm artifact: exact package version plus registry/tarball identity such as verified SRI or digest;
   - Git source: canonical source plus full immutable commit SHA;
   - URL or single-file source: exact approved/final URL identity plus verified checksum where applicable;
   - local source: bounded inspected-closure fingerprints and Git state when available.
   Do not require npm, Git, URL, and local identity fields simultaneously.
2. Inspected findings: confirmed and probable findings with severity (P0-P3), reachable paths, triggers, and impact.
3. Trust boundary and effective exposure: loaded Pi resources, entrypoints, permissions, and network/process footprint.
4. Primary evidence links: exact file paths, line references, command outputs, or test results supporting baseline claims.
5. Known limitations: recorded assumptions, toolchain state, and verification gaps.

If any required baseline component is missing, stale, ambiguous, or unverifiable, do not speculate or attempt a delta-only review. Return to the existing proportionate depth-selection workflow in `SKILL.md` and select `triage`, `standard`, or `deep` from user intent, evidence, and materiality. A missing or stale baseline alone does not force `deep`; follow-up resumes only after a usable exact baseline exists.

## 2. Baseline Freshness and Exact Identity

Before inspecting upstream changes:
- Apply the matching source subsection of `references/acquisition.md` and compare baseline and current artifacts using the same source-specific identity class. Do not require a tarball digest and Git SHA when either is inapplicable.
- For repository-backed follow-up, determine the actual default branch from authoritative repository metadata or a verified remote HEAD during freshness preflight. Record its exact name and fetched reference/commit as `default_branch_ref`, then reuse that exact reference throughout comparison and completion checks. Support `main`, `master`, `trunk`, or any other verified default branch; never silently fall back to `main`.
- Record the baseline's exact source-specific identity and the current exact artifact or default-branch commit identity.
- If the verified current identity is unchanged and no new release exists, upstream is unchanged.
- If a new commit or release exists, identify the exact comparison range or source-specific artifact delta.

Scope boundary:
- When the baseline is valid, inspect only the affected closure: the specific files, symbols, dependencies, or configuration modified between baseline and current state.
- Do not re-audit or re-inventory unrelated extracted files. Source-specific acquisition may still safely extract an exact artifact when release-content verification requires it.
- If environmental constraints, host rules, or user goals changed since the baseline was established, re-evaluate affected trust boundaries.

## 3. Bounded Resolution Chain

Track progress across the complete resolution chain: Issue -> PR -> Commit -> Release.
A transition at one stage does not imply completion at subsequent stages.

Classify the current resolution state into exactly one of:
- `unresolved`: The defect or feature is tracked in an issue or discussion, but no fix is merged or actively being implemented.
- `WIP`: A maintainer or assigned contributor is actively working on a fix (open PR, active draft, recent branch commits).
- `partial`: Changes have been proposed or merged that address only part of the defect, or the trust boundary remains partially exposed.
- `fixed-in-main`: The fix commit is merged into the verified upstream default branch, but no released package artifact contains it. The state label does not imply that the branch is literally named `main`.
- `released`: The fix is included in an officially released source-specific artifact with verified identity and contents.
- `superseded`: The issue was closed or rendered obsolete by architectural changes, feature removal, or an alternative solution.

Critical Invariant: A closed Issue or merged PR is not proof that a released artifact contains the fix. A release requires verifying that the exact source-specific released artifact actually incorporates the fix.

## 4. Channel and Action Decision

Select exactly one channel based on upstream state and material evidence:
- `wait`: Maintainer work is in progress (`WIP`), triage is pending, or release publication is scheduled. Return a status report and do not interrupt.
- `discussion/comment`: Contribute technical findings, reproduction details, or feedback to an existing issue, PR, or discussion thread.
- `public Issue`: Open a new public issue when no existing issue tracks the problem and the issue is not a sensitive vulnerability.
- `private advisory`: Report security vulnerabilities (Confirmed P0/P1 or sensitive exploit vectors) via GitHub Private Vulnerability Reporting or security advisory channels. Never disclose sensitive vulnerabilities in public issues.
- `PR handoff`: Transition to `github-pr-workflow` when maintainers agreed on direction and PR handoff criteria are satisfied.

Policy and UX Trade-offs:
When a finding involves architectural preferences, API design, configuration defaults, or UX trade-offs, always use `discussion/comment` to seek maintainer consensus on direction before proposing or drafting code changes. Do not present opinion as a defect or draft patches prematurely.

## 5. Maintainer WIP and De-duplication

Check for active maintainer involvement before taking any communication or patch action:
- Search open pull requests, draft PRs, assigned issues, and recent repository branches for related work. Keep thread discovery metadata-only unless one exact object is needed:
  ```bash
  gh pr list --repo OWNER/REPO --state open --search "KEYWORD" --json number,title,author,isDraft,updatedAt
  gh api "repos/OWNER/REPO/issues/NUMBER" --jq '{assignees:[.assignees[].login],state,updated_at,comments}'
  ```
- If maintainer WIP is confirmed:
  - Default action is `wait`.
  - Do not post status inquiries ("any updates?", "when will this be merged?").
  - Do not create competing pull requests or duplicate issues without new material evidence.
- If duplicate issues or discussions exist, link to the canonical thread and avoid creating new threads.
- Only post when providing new, actionable technical evidence (such as a minimal reproduction for an unreproducible bug) or when responding to a direct maintainer question.

## 6. External Publication Approval Gate

Hard Rail: Zero unapproved external mutations. No issues, comments, or advisories may be published without prior human approval.

Approval protocol:
1. Without explicit user approval for both the exact target and the exact body, output only a draft in the assistant response.
2. The draft must specify:
   - Target repository and endpoint (e.g. `OWNER/REPO#issue-42` or `new issue on OWNER/REPO`).
   - Proposed subject and full markdown text body.
   - Justification and evidence references.
3. Request explicit user confirmation before submitting.

Freshness preflight:
- Immediately before an approved publication, retrieve only the necessary target metadata: repository/thread identity, state, update marker, comment count, and relevant head state. For an issue or PR thread, a bounded example is:
  ```bash
  gh api "repos/OWNER/REPO/issues/NUMBER" --jq '{url,state,updated_at,comments}'
  ```
- Do not retrieve every comment body merely to test freshness. If the metadata changed, fetch only the newly relevant object needed to decide whether the approved message is obsolete.
- If new maintainer activity, thread closure, or conflicting commits appeared since the draft was approved, abort publication, present the updated upstream state to the user, and ask for guidance.

Publication and exact readback:
- Use a non-interactive body file or exact target API only after the exact target and body are approved. User approval here never bypasses host-level or tool-level approval mechanisms.
- Prefer a creation endpoint whose response identifies the exact created object. For an approved issue comment, capture `id`, API URL, thread URL, and permalink directly from the POST response:
  ```bash
  gh api --method POST "repos/OWNER/REPO/issues/NUMBER/comments" \
    -F "body=@$body_file" \
    --jq '[.id,.url,.html_url,.issue_url] | @tsv'
  ```
- Read back exactly that object by its returned ID or API URL, not the thread's comment collection. For an issue comment, use `repos/OWNER/REPO/issues/comments/CREATED_ID` and request only `id`, `url`, `html_url`, `issue_url`, `body`, and `created_at`.
- Verify the successful creation result, repository and thread target, returned object ID/URL, and final body against the approved target/body. If an exact object identifier cannot be obtained, report verification blocked rather than claiming publication succeeded.
- Return the exact verified permalink in the final response.

Strict Prohibition: Never run `gh repo fork`, `git checkout -b`, `git commit`, `git push`, or `gh pr create` in follow-up mode.

## 7. Completion and Release Verification

To verify that an upstream fix is truly complete and update the package audit verdict:

1. Commit Verification:
   - Use the exact fetched `default_branch_ref` recorded during freshness preflight. If it is absent or no longer verifiable, stop rather than falling back to a guessed branch.
   - Confirm that the fix commit is merged to that verified default branch:
     ```bash
     git -C "$repo_dir" merge-base --is-ancestor "$fix_commit" "$default_branch_ref"
     ```
   - Verify the diff of the commit addresses the root cause within the trust boundary.
2. Test Evidence:
   - Check upstream automated test runs (CI checks) or inspect committed regression tests:
     ```bash
     gh pr checks NUMBER --repo OWNER/REPO
     ```
   - Confirm tests cover the defect trigger and assert correct behavior.
3. Release Inclusion:
   - For a Git source, verify the exact remote release tag/object under the Git acquisition rules and its connection to the fix commit.
   - For an npm release, load the npm Registry Source subsection of `references/acquisition.md` and reuse its isolated `npm_clean`, exact `npm pack --ignore-scripts`, and `scripts/verify_and_extract_npm_pack.py` guard. Do not use ambient npm configuration or a bare `npm view` command.
   - Inspect the affected closure inside the guarded extraction of the exact released tarball and verify that it contains the relevant fix. Registry metadata is provenance evidence and SRI verifies transport integrity; neither proves artifact contents.
   - If the exact released artifact cannot be connected to the verified fix, release inclusion remains unverified.
4. Verdict Update:
   - When release inclusion is verified, update the package audit verdict based on inspected evidence:
     - `safe-to-install`: Defect resolved, no remaining material blockers in intended exposure.
     - `install-with-filters`: Defect resolved in specific components; filters still required for others.
     - `needs-review`: Fix partially addresses issue, or new unverified code was introduced.
     - `reject`: Fix is inadequate or introduces a Confirmed P0/P1 defect.
   - A positive verdict still requires explicit user approval before any installation.

## 8. Deep Re-audit Triggers

A missing or stale baseline is not itself a deep-review trigger; return to the proportionate PPA depth-selection workflow first. With a usable baseline, delta-only review is permitted only while the change remains within the verified trust boundary.

Escalate the affected closure to targeted deep review when any of the following triggers occurs:
1. Trust boundary expansion: Changed code introduces new capabilities, permissions, system access, or effective exposure (for example child processes, new network destinations, or new file writes).
2. Reachable dependency change: A dependency added, removed, or updated is reachable from the affected closure and can change the material decision.
3. Installation or runtime change: Lifecycle scripts, Pi manifest mappings, load-time behavior, runtime behavior, or required platform/toolchain assumptions changed materially.
4. Unverifiable release artifact: The published artifact cannot be connected to the verified fix commit or source identity, or its integrity/content checks fail.
5. Contradictory evidence: New upstream evidence contradicts a material baseline finding.
6. New P0/P1 candidate: The upstream delta introduces a potential critical or high-severity defect.
7. Newly required runtime proof: Resolving the material question requires a runtime check that is not yet authorized or cannot be safely bounded; do not execute it without authorization.

Restraint Principle: Escalate only the affected closure. Do not automatically restart a full package audit for unrelated modules or inactive resources.

## 9. GitHub PR Workflow Handoff

Do not implement pull requests within `pi-package-auditor`. When code contribution is warranted, hand off to `github-pr-workflow`.

Handoff criteria (all must be satisfied):
1. Maintainer agreement: Maintainer has agreed with the proposed direction or explicitly requested a PR.
2. Scope stability: Fix boundary, approach, and constraints are clearly defined and accepted.
3. No competing WIP: No active maintainer PR or competing contributor branch exists.
4. User authorization: The user has explicitly requested PR preparation.
5. Execution permission: Local checkout, build, and test operations are authorized by host rules and the user.
6. Validation feasibility: Relevant tests can be executed and verified before submission.

Handoff protocol:
- Compile a structured Evidence Packet:
  - Target repository: `OWNER/REPO` and the exact verified default/base branch.
  - Upstream reference: Issue or discussion URL.
  - Root cause analysis: Verified defect trigger, reachable path, and trust boundary.
  - Surgical fix specification: Exact files, functions, and constraints for the minimal patch.
  - Test and validation requirements: Commands to run and expected outputs.
  - Maintainer consensus record: URL/quote of maintainer agreement.
- Pass the evidence packet to `github-pr-workflow` and stop.
- Do not perform any git branching, coding, committing, pushing, or PR creation in this skill.

## 10. Compact Follow-up Report

Return the follow-up assessment using this compact format:

```text
Package: <name>
Baseline: <exact source-specific baseline identity>
Current: <exact source-specific current identity>
Delta: <affected files/symbols inspected; unchanged scope skipped>
Resolution chain: <Issue -> PR -> Commit -> Release>
State: <unresolved|WIP|partial|fixed-in-main|released|superseded>
Test evidence: <tests verified upstream or none>
Release inclusion: <included in release X.Y.Z / unreleased>
Residual risk: <remaining exposure, non-blocking notes, or blocking gaps>
Recommended next action: <wait|discussion/comment|public Issue|private advisory|PR handoff>
Publication: <draft-only|published: <permalink>|not-applicable>
```

Field rules:
- State must use exactly one of the six standard lifecycle states.
- If external publication occurred, provide the verified permalink; if drafted, indicate `draft-only`; if no publication was planned, use `not-applicable`.
- Recommended next action must name exactly one bounded action. Execution or PR operations require separate user authorization.
