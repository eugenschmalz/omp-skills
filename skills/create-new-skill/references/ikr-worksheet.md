# IKR Worksheet — Ideal End Result & Policy-Confidence Rubric

## IKR Definition (TRIZ-style)

One sentence, observable, without cost/harm. Template:

```text
User <role> gets <concrete output> from <input/context> without <cost/harm/effort> and with <observable proof>.
```

Examples:
- Good: "User gets a Pi-valid skill package (SKILL.md + references) that passes quick_validate and achieves the stated trigger in one slash call, without manual frontmatter fixes."
- Bad: "Helps with skills." (not observable, not measurable)

IKR must be:
- **One sentence** — if you need "and", split scope.
- **Observable** — a command, file, or user-visible result proves it.
- **Cost-free ideal** — name the harm to remove (time, errors, blind spots, hallucinations).
- **Bounded** — explicit non-goals / out-of-scope beside it.

## Worksheet

Fill before any drafting:

```text
1. Target capability: <verb + object>
2. Primary user: <role>
3. Current pain (without skill): <time/error/harm>
4. IKR sentence: <one observable sentence>
5. Non-goals (must NOT do): <list>
6. Trigger proof: utterance that must activate -> expected skill response
7. Non-trigger proof: utterance that must NOT activate -> expected silence/other skill
8. Input contract: <types/ranges/trust>
9. Output artifact: <file(s)/event(s) proving success>
10. Failure behavior: <invalid/auth/network -> output>
11. Observable verification: <command + expected output>
12. Accepted harm/cost: <what remains even in ideal case, if any>
```

Require explicit user approval of lines 4, 6, 7, 11 before proceeding.

## Policy-Confidence Rubric — When Is the >=95% Gate Satisfied?

This is a conjunctive readiness policy, not a calibrated probability and not a fraction of boxes passed. All 8 boxes are mandatory; never convert the box count into an empirical success rate.

```text
Gate boxes (from SKILL.md section 6):
[1] quick_validate.py PASS
[2] Instruction Compatibility: 0 hard conflicts, 0 unknowns
[3] Security & Scope: clean or guarded
[4] 8-Point Defects: 0 open
[5] End-to-End Simulation: happy + conflict path traced
[6] Research: >=2 verified artifacts
[7] Decision Readiness: 0 blocking-unknown (A-G all resolved/delegated)
[8] IKR Acceptance: observable check defined and verified

All 8 true  -> policy-confidence gate >=95% satisfied (ship)
Any false   -> gate not satisfied -> surgical fix + re-validate, one box at a time
```

Calibration:
- Do not claim that the >=95% policy gate passed if any box is unverified (e.g., "research not done but feels right").
- Do not call the policy label a measured probability or real-world success rate without repeated independent trial data.
- After each fix loop, re-evaluate all boxes. After 2 identical failures on the same box, STOP and ask the user.
- The final report must list any box that was delegated-default rather than resolved as a residual risk.

## Anti-Patterns

- Vague IKR ("skill is good") — forces scope creep; split into testable sub-IKRs.
- IKR that requires external paid service without approval — mark hypothesis and ask.
- IKR that conflicts with host safety rules — narrow IKR, add approval gate.
- Two IKRs in one skill — create two skills or choose one MVP IKR and defer the other with a reactivation trigger.
