# Work order <ID>

- lane: research | impl | experiments | benches
- date: YYYY-MM-DD
- architect: <session / agent id>
- worker: <agent type>
- TODO path: <authoritative project TODO path>
- TODO task ID: <stable existing ID>
- series: <series id | single>
- direct needs: <TODO task IDs and exact output consumed | none>
- dispatch approval: <recorded approval reference | not granted>

## Source anchors

- TZ: <lines / sections, verbatim>
- QUOTES: [Q:<id>] ...
- CODEX: <sections>
- purpose: <the WHY - TZ line or [Q:id]>
- REF: <applicable legacy Markdown REF.md anchor | not applicable; SQLite REF unavailable in this installation>

## Scope (exact)

- files / dirs: <paths>
- in scope: <what exactly>
- out of scope: <explicit>

## Output (planned at drafting)

- template / format to fill: <path or inline>
- planned output path: <research/ | impl/ | experiments/ | benches/ path>
- vocabulary: <names locked by the order or the codex>

## Constraints (bans - verbatim in every order)

- No comments in code. A perceived need for a comment = refusal report.
- No naming beyond the order or codex vocabulary.
- No dependencies beyond CODEX.md.
- No decisions, no adjacent fixes, no architect-domain access, no commits.

## Verifier (acceptance gate, specified at drafting)

- command: <exact command>
- environment: <named execution environment>
- expected: <exact expected result>
- planned target: <planned output path(s) checked by command; new artifact revision/digest is not required at draft>

## Refusal protocol

- Blocked or underdetermined -> stop, write a refusal report: blocked / missing / options.
- Refusal report path: <research/ | impl/ | experiments/ | benches/ path>

## Completion report (worker fills at delivery; never closes TODO)

- order id: <same work-order ID>
- TODO path and task ID: <same authoritative TODO path and stable task ID>
- delivered candidate: <delivered path + actual revision or content SHA-256 digest | none on refusal>
- verifier output (verbatim): <worker-observed command, environment, exit and output | not run on refusal>
- deviations: none | refusal: <path>

## Acceptance (architect/integrator; not worker self-acceptance)

- TODO path and task ID: <same authoritative TODO path and stable task ID>
- delivered candidate recheck: <rechecked delivered path + exact revision or content digest matching delivery>
- prerequisite and scope recheck: <direct needs closed with evidence; only planned writable scope touched>
- verifier binding and run: <command + environment + exit bound to that exact candidate, or no run>
- stdout / stderr: <verbatim relevant output or explicitly empty>
- decision: <pass and close | keep open with refusal/failure/stale/mismatch reason and unblock condition>
