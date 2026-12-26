# Session Handoff Quality Gate

Use this reference when the transition is complex, privacy-sensitive, zero-history, multi-project, or likely to outlive mutable local state.

## 1. Choose the smallest correct transition mechanism

| Need | Prefer | Standalone handoff needed? |
|---|---|---|
| Free context inside the same session | `/compact [prompt]` | Usually no |
| Continue from an earlier message/branch | `/fork` or `/tree` | Only if durable cross-session state is also needed |
| Duplicate the active branch with its context | `/clone` | Usually no |
| Reopen an existing saved session | `/resume` or `pi -r` | No, unless a fresh independent agent must work without that session |
| New independent session/model/agent with no trusted chat context | Project prompt template or explicit handoff Markdown | Yes |

Do not export or share a raw session merely to transfer context. Session exports may contain prompts, responses, tool payloads, credentials, or private paths. Use `/export` or `/share` only when the user explicitly requests that separate workflow and governing privacy/network rules allow it.

## 2. Recover facts before asking the user

Use this order:

1. Effective runtime and host rule files.
2. Exact project docs, specs, decisions, task trackers, and generated registries.
3. Bounded Git metadata with zero-history and untracked-work handling.
4. Existing fingerprints, validation reports, and observable artifacts.
5. Current-session command results that can be stated safely.
6. Targeted user questions for intent or authorization that cannot be derived safely.

Never ask broad questions such as “What should the next agent know?” when the project already contains the answer. Never infer user intent, destructive authorization, destination root, credentials, or acceptance criteria from filenames alone.

## 3. Material question gate

Ask one grouped, concise question only when one or more answers are unknown and materially alter the handoff:

- Is the destination the same project/root and trust boundary?
- What exact next outcome and stop condition should the new session own?
- Should the new agent only inspect, or may it edit within the current rules?
- Which destructive/install/network/auth/index/Git actions, if any, are already authorized?
- Are there private paths, datasets, customer details, raw sessions, or secrets that must be excluded even from summaries?
- Does the user want a project prompt command, a plain Markdown handoff, `/compact`, `/fork`, `/clone`, or `/resume`?

If the user does not answer and no unsafe action is needed, use conservative defaults: same project, existing governing rules, no new permissions, no destructive/install/network/index/commit authority, and an explicit blocker for unresolved intent.

## 4. Evidence and freshness matrix

| Evidence class | Examples | Default treatment in next session |
|---|---|---|
| `durable-rule` | `AGENTS.md`, safety policy | Read current exact file; do not rely only on copied prose |
| `accepted-decision` | ADR, approved scope decision | Reuse unless source changed or contradiction appears |
| `artifact-fingerprint` | audited skill/package hash | Do not repeat full audit while fingerprint matches |
| `session-observation` | a test passed, command output | Preserve command/result/time; rerun only if relevant source/environment changed or a current claim is required |
| `volatile-state` | Git status, installed tools, service health, external API/price | Bounded recheck at session start or immediately before use |
| `user-intent` | chosen objective, exclusions, approvals | Preserve exactly; do not broaden authority |
| `unknown` | unverified assumption | Keep explicit and block dependent work when material |

A timestamp alone is not a freshness policy. Pair stable evidence with a content/package fingerprint where practical, and pair volatile evidence with a concrete revalidation trigger.

## 5. Completed-work discipline

Every “completed” item needs:

- a durable source, exact command result, artifact, or fingerprint;
- a statement of what was not verified;
- a repeat trigger.

Examples of valid repeat triggers:

- source/package fingerprint changed;
- governing rules changed;
- dependency/runtime version changed;
- test covers changed code;
- regression was observed;
- user explicitly requests a fresh audit.

Do not tell the next agent “do not verify anything.” Require bounded revalidation of mutable state while preventing full re-audits of unchanged evidence.

## 6. Blind-spot checklist

Before writing the handoff, verify coverage of:

- exact root and trust boundary;
- zero-history, untracked, staged, and in-progress Git states;
- completed work plus evidence and repeat triggers;
- open work in dependency order;
- explicit stop condition and Definition of Done;
- privacy-sensitive paths and redaction rules;
- destructive/install/network/auth/index/commit approvals;
- missing tools and safe verification fallbacks;
- manual-only checks;
- sibling/external project boundaries;
- generated files and source-of-truth ownership;
- current-session temporary artifacts;
- one next bounded scope rather than a vague backlog.

## 7. Pre-adoption quality gate

A standalone handoff is ready only when:

1. It is saved at one explicit approved path and can be invoked or opened without the previous chat.
2. It contains all ordered `handoff:*` markers from `assets/resume-prompt-template.md`.
3. `scripts/validate_handoff.py` passes.
4. Referenced project paths and safe commands were checked.
5. Historical observations are labeled and have freshness triggers.
6. No raw session text, tool payload, secret, credential, or unnecessary personal path was copied.
7. The user was asked only for material missing intent/authorization.
8. The final response states exact invocation, validation result, limitations, and Git mutation status.
