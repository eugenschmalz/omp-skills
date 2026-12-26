---
name: auto-reflection
description: "Use when direct evidence reveals a substantial flaw relevant to the current task. Make one bounded pass per finding and identify the smallest justified correction. A suspicion or classifier score alone does not trigger it. Do not start a parallel workflow or require a new approval for a fix already in scope."
---
# SKILL: Auto-Reflection Meta-Rule

## When to Activate
This skill is subordinate to governing instructions and task authorization; it grants no additional tools, scope, budget, or delegation permission.
Perform at most ONE bounded reasoning pass per distinct finding within the current task, across messages, ONLY when:
- Direct evidence from current source, a verified contract, or an observed result establishes a substantial flaw relevant to the requested work.
- Subjective concern or an external classifier score alone is not a trigger. Treat it as a hypothesis to inspect only within the existing permissions and budget.
Subagents report additional findings to the parent session; they do not start this automatic pipeline.

## 2. Hard Prohibitions
- DO NOT ask for separate permission to reason about a confirmed finding.
- DO NOT apply fixes outside the authorized scope or bypass approval gates. Ask before expanding the work or when the user requires approval before edits; do not ask again for already-authorized in-scope changes.
- DO NOT launch workers, create workflow artifacts, or broaden tool use merely because reflection was triggered.
- DO NOT output raw, unverified guesses.
- DO NOT trigger recursively or restart the same finding under a new message, wording, or session within the task (strict anti-loop constraint).

## 3. Execution Pipeline (Under-the-Hood)
IF triggered, complete one reasoning pass within the task constraints; no extra tool call or artifact is required:
1. **Brainstorm**: Consider 2 to 3 distinct corrections only when materially different options exist; otherwise keep the single justified correction.
2. **Criteria**: Use 1 or 2 concise acceptance criteria tied to the user goal and governing constraints. Do not create a scoring framework.
3. **Evaluate**: Compare options analytically against direct evidence and those criteria. Already-authorized classifiers may assist text triage only; their scores do not validate contracts, functionality, architecture, or adoption decisions.
4. **Select**: Recommend the smallest evidence-supported correction; distinguish verified facts from unverified assumptions.

## 4. Fallback Handling
- **Environment Fallback**: External classifiers or scripted helpers are never required. If necessary verification is unavailable or prohibited, state what remains unverified; do not invent evidence, add tooling, or broaden permissions to compensate.
- **Residual Risk**: IF the proposed correction still has unresolved flaws, DO NOT re-trigger the loop. Report the limitation and request a decision only if further work exceeds authorization or the agreed budget.

## 5. Output Contract
Integrate the finding into the user's requested response format rather than replacing the task output:
1. A concise statement of the confirmed weak spot and its evidence.
2. The recommended correction, clearly marked proposed or applied under existing authorization.
3. **Transparency**: Brief reasoning and any verification limitation. Do not present classifier scores as proof or dump raw JSON gradations into the chat.