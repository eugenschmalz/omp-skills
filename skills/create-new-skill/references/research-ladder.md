# Research Ladder — Adapted for Skill Domain Research

Borrowed from `deep-technical-research`, trimmed for skill creation. Escalate only when previous level is incomplete/ambiguous/stale.

```text
L1 Local & Context7 -> L2 Bounded Search -> L3 Clean Read -> L4 Guarded Dynamic -> L5 Empirical Probe
```

## L1 — Local + Context7

- Check local project only when the target domain is project-specific, using OMP-native `find`/`grep`/`lsp`/`read` (or configured project retrieval). Otherwise skip local dump.
- If target skill will wrap a library/API, check official docs (via Context7 MCP if mounted, else `web_search`/`web_fetch`) BEFORE drafting any usage example:
  - Query with the library name and focused topic (e.g., "authentication", "rate limits", "file upload API").
  - If the library identifier is ambiguous, resolve it first before reading excerpts.
  - If an excerpt is truncated, fetch the exact authoritative section rather than guessing.
- Record: signature / config key / version note + docRef.

## L2 — Bounded Multi-Engine Search

Use when Context7 missing/stale or domain is tool-agnostic (process, methodology).

```text
web_search: {
  query: "<domain> <task> site:github.com OR site:docs.<official> OR site:spec",
  combine: true,
  numResults: 8
}
```

Recipes:
- Tool comparison: `"<tool A> vs <tool B> 2025 2026"`
- Error/issue: `site:github.com/<org>/<repo> "exact error"`
- Release/breaking change: `site:github.com/<org>/<repo> releases/tag "<version>"`
- Official docs: `site:<official-domain> "<method-or-config>"`

If backend fails/rate-limits, retry with explicit `backend:"duckduckgo"`.

## L3 — Clean Targeted Read

Read only top 2-3 URLs from L2:

- Normal article/docs: `web_fetch` with `filter:"fit"`, `max_chars:12000`.
- Long docs page: `web_fetch` with `filter:"bm25"` + focused query.
- Static URL direct read: `read` on the target URL for clean reader markdown without extra crawl overhead.
- Batch with links/metadata needed: `web_crawl`.

Never use `bash`+`curl` to summarize web pages when web tools available.

## L4 — Guarded Dynamic Extraction

Only if L3 returns SPA shell / "Loading..." / empty root div:

1. Try `web_fetch_html` if DOM structure needed.
2. Check your host JS-execution policy before enabling dynamic extraction -- do NOT skip.
3. If `web_execute_js` is disabled, do NOT retry. Explain `CRAWL4AI_EXECUTE_JS_ENABLED=true` requires user approval and is temporary.
4. If enabled, ask explicit user approval before enabling/restarting. Keep scripts read-only (no login, no payment, no state mutation). Start with `return document.title;`.

## L5 — Empirical Local Probe

Use only when local installed behavior is material to the skill (e.g., skill wraps a local CLI).

Guards:
- Sanitized module name regex: `[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*`
- Timeout (`timeout 10s`), no auto-install.
- Report `not installed` as finding; do not install to make check pass.

Template:

```bash
timeout 10s python3 - <<'PY'
import importlib, inspect, re
module_name = "pkg_name"
if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*", module_name):
    raise SystemExit("Unsafe module name")
mod = importlib.import_module(module_name)
print("version=", getattr(mod, "__version__", "unknown"))
PY
```

## Recording & Sufficiency

For each decision, log:

```text
Claim: <what we will assert in the skill>
Status: verified | hypothesis | rejected | unknown
Evidence: <docRef / URL / command output summary>
Freshness: <date if time-sensitive>
```

Sufficiency for the at-least-95-percent policy-confidence gate: **at least 2 independent `verified` artifacts** for every core decision (tool choice, API signature, workflow step). If only `hypothesis`, mark Research `insufficient` and loop with a narrower query; do not draft on hypothesis because the policy gate remains unsatisfied.

## Handoff to Synthesis

Summarize before drafting:

```text
- Verified artifact: <signature/behavior>
- Source: <docRef/URL>
- Confidence: high/medium/low + reason
- Recommendation: <exact next draft choice>
```
