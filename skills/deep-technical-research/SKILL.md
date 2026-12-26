---
name: deep-technical-research
description: "Use to verify library, API, or SDK behavior, version compatibility and breaking changes, or to investigate third-party compiler, runtime, or dependency errors. Start with local evidence and official documentation; escalate to bounded search or runtime checks if needed. Not for trivial known facts or a full controlled study."
license: MIT
---

# Deep Technical Research

Deterministic technical research workflow for fast-moving libraries, obscure errors, API signatures, protocol details, and "is this possible?" questions. The goal is to replace stale model memory with verified artifacts while keeping context, network use, local execution, and persistent notes bounded by the active host rules.

## When to Activate

Use this skill when:
- checking third-party library documentation, API signatures, breaking changes, or version-specific behavior before coding;
- investigating compiler errors, runtime exceptions, dependency conflicts, or platform invariants;
- comparing modern tools, algorithms, protocols, or hardware/OS capabilities;
- verifying technical claims before saying a feature exists, is deprecated, or is impossible;
- preserving high-value discoveries without derailing the current task.

Do not activate for trivial, stable standard-library facts unless the user asks for verification.

## Priority and Safety Boundaries

This skill is subordinate to system, developer, project, and explicit user instructions.

Hard boundaries:
- No global installs, dependency installs, service restarts, or configuration changes without explicit approval.
- No secrets reads or credential probing; never ask the user to invent or expose keys.
- No broad local cache/vault scans. Use bounded retrieval required by host rules, then targeted `read`.
- No persistent file creation unless the user requested it or the active project rules explicitly allow it.
- Stop after 2 failures with the same root cause; report command/tool, error, and next hypothesis.

## Research Preflight

Before escalating, define:
1. **Target:** library/tool/version/error/capability.
2. **Required proof:** exact method signature, release-note claim, issue status, runtime output, benchmark, or reproducible snippet.
3. **Allowed surfaces:** local files, Context7, web search, dynamic JS, terminal execution.
4. **Success condition:** what artifact will be enough to answer or proceed to implementation.

If the target is a third-party library API, check official documentation (via Context7 MCP if mounted, else `web_search`/`web_fetch`) before coding against it.

## 5-Level Escalation Ladder

Start at the lowest sufficient level. Escalate only when the previous level is incomplete, ambiguous, stale, or unavailable.

```text
Level 1: Local bounded cache + Context7
Level 2: Bounded multi-engine search
Level 3: Clean targeted web reading
Level 4: Guarded dynamic HTML / JS extraction
Level 5: Empirical local runtime check
```

### Level 1: Local Bounded Cache and Context7

1. **Check local project knowledge only when present and in scope:**
   - Use OMP-native `find`/`grep`/`lsp`/`read` (or configured project retrieval) for local docs first.
   - Otherwise use targeted native inspection only for known files such as `research/opportunities.md` or an explicit `research/concepts/<topic>.md` path.
   - Do not recursively dump `research/`, vaults, caches, or home directories.
2. **Fetch authoritative docs:**
   - Query official library/API docs (via Context7 MCP if mounted, else targeted `web_search`/`web_fetch` or `read` on official doc URLs) with a focused topic.
   - If a library identifier is ambiguous, resolve the exact package/version before reading excerpts.
   - If an excerpt omits needed details, fetch the exact authoritative section rather than guessing.
3. **Use verified facts directly:** exact signatures, config keys, version notes, migration instructions.

### Level 2: Bounded Multi-Engine Search

Use when Context7/local cache is missing, stale, or the issue is too new.

Preferred shape:
```text
web_search: {
  query: "<library> <version> <feature-or-error> site:github.com OR site:docs.rs OR site:<official-domain>",
  combine: true,
  numResults: 8
}
```

Search recipes:
- Issues/discussions: `site:github.com/<org>/<repo>/issues "<exact error>"`
- Releases/changelogs: `site:github.com/<org>/<repo> "releases/tag" "<version>"`
- Official docs: `site:<official-doc-domain> "<method-or-config-name>"`

If a backend fails or rate-limits, switch to an available explicit backend such as `duckduckgo`; do not assume paid backends are configured.

### Level 3: Clean Targeted Web Reading

Read only the most relevant URLs.

Preferred tools:
- `web_fetch` with `filter="fit"` and `max_chars` around 12000 for normal articles/docs.
- `web_fetch` with `filter="bm25"` and a focused query for long documentation pages.
- `read` on a static URL for clean reader markdown without extra crawl overhead.
- `web_crawl` only for bounded batches where links/metadata are needed.

Do not use `bash` + `curl` for summarizing normal web pages when web tools are available.

### Level 4: Guarded Dynamic HTML and JavaScript Extraction

Use only when static `read`, `web_search`, `web_fetch`, `web_fetch_html`, or `web_crawl` return an SPA shell, loading text, incomplete content, or missing visible facts.

Workflow:
1. Try `web_fetch_html` first if DOM structure matters.
2. Check your host JS-execution policy before retrying dynamic extraction or asking to enable JS execution.
3. If `web_execute_js` is disabled, do not retry. Explain that it requires `CRAWL4AI_EXECUTE_JS_ENABLED=true` and should be enabled only temporarily with user approval.
4. Ask explicit user approval before enabling JS execution, restarting containers, or changing local services.
5. Keep scripts read-only. Do not log in, enter personal/payment data, submit forms, mutate account state, or click final confirmation/payment actions.
6. Start with a minimal probe:
```js
return document.title;
```

### Level 5: Empirical Local Runtime Check

Use when local installed behavior matters or documentation conflicts. Prefer the active project interpreter/environment. Do not install packages to make a check pass unless the user approves.

Guards:
- Use only sanitized Python module names matching identifier/dotted-identifier syntax.
- Avoid importing untrusted local-shadowed packages. If unsure, inspect paths first and ask.
- Use a timeout where practical.
- Remember that imports may execute import-time code; run only for packages the task already needs.

Safer Python probe template:
```bash
timeout 10s python3 - <<'PY'
import importlib, inspect, re
module_name = "pkg_name"  # replace with a sanitized dotted identifier
symbol_path = ""  # set to e.g. "Client.connect" when a signature is needed
if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*", module_name):
    raise SystemExit("Unsafe module name")
mod = importlib.import_module(module_name)
print("version=", getattr(mod, "__version__", "unknown"))
print("public=", [s for s in dir(mod) if not s.startswith("_")][:80])
if symbol_path:
    obj = mod
    for part in symbol_path.split("."):
        obj = getattr(obj, part)
    print("signature=", inspect.signature(obj))
PY
```

If the package is not installed, report that as a finding; do not auto-install.

## Anti-Hallucination Invariants

1. **Zero stale API memory:** for fast-moving ecosystems, verify signatures via Context7, official docs, or empirical checks before coding.
2. **Never say impossible too early:** before claiming a feature cannot be done, check at least official docs/search results and, when locally meaningful, an empirical probe.
3. **Prefer positive next steps:** if a requested approach fails, state the nearest verified alternative or what evidence is still missing.
4. **Verify before mutate:** if research results drive code edits, perform targeted native `read` of the current file before `edit`.
5. **Bound context first:** search summaries and metadata before fetching whole long pages.

## Safe Knowledge Capture

Capture only high-value findings that are likely to be useful later and do not distract from the current answer.

Default safe behavior:
- If `research/opportunities.md` exists and active project rules allow opportunistic capture, append one concise line there.
- Do not auto-create `research/`, `research/opportunities.md`, or `research/concepts/` unless the user requested persistent notes or the host rules explicitly authorize creation.
- For synthesized concept notes, ask before creating `research/concepts/<topic>.md` unless the task itself is note creation/distillation.
- Before appending, check the target file exists and is in scope; after appending, verify the artifact with a targeted read or status check.
- If capture is not allowed, set `Knowledge Stored: skipped` and keep the finding in the response only if relevant.

Suggested opportunity line:
```text
- YYYY-MM-DD: <short finding> [source: <docRef-or-URL-or-local-check>]
```

## Implementation Handoff

When research precedes coding:
1. Summarize the verified API/behavior in 1-5 bullets.
2. Name the exact evidence source: Context7 docRef, URL, release tag, issue, or local output.
3. Then apply the active coding skill/workflow, preserving its verification requirements.

## Standard Research Summary Output

```text
Technical Research Complete: <topic>
- Resolution Level: Level 1 | Level 2 | Level 3 | Level 4 | Level 5
- Verified Artifact: <signature/version/behavior/claim>
- Ground Truth Reference: <Context7 docRef / URL / local command output summary>
- Confidence: high | medium | low, with reason
- Implementation Recommendation: <exact next step>
- Knowledge Stored: <path / skipped / approval-required>
- Verification Notes: <commands or tool calls used; limitations>
```
