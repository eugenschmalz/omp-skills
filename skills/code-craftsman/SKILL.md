---
name: code-craftsman
description: "Use when building a new app, browser UI, game, feature, module, algorithm, or typed API; refactoring tightly coupled logic; or designing unit, integration, or property tests. Runs bounded reference and contract discovery (via spec-kernel) before coding, then applies modular topology, strict contracts, and TDD. Not for trivial edits (karpathy-guidelines)."
license: MIT
---

# Code Craftsman

Senior-grade software implementation methodology bridging the gap between basic LLM output and Staff/Senior Engineer craftsmanship. It establishes explicit constructive engineering recipes: clean architecture layering, strongly typed contracts, test-driven validation, defensive edge-case handling, and modular file topology.

## When to Activate

Use this skill when:
- implementing new features, modules, services, classes, algorithms, or utility libraries;
- refactoring monolithic or messy code into decoupled, single-responsibility components;
- designing data models, type contracts, schemas, or public API interfaces;
- writing unit, integration, or property-based test suites;
- handling complex domain logic, concurrency, state machines, or data pipelines;
- elevating code quality to production standards with strict type safety and zero regressions.

*Note: For trivial one-line fixes or typos, use lightweight edits under `karpathy-guidelines`.*

---

## Phase 0: Pre-Coding Contract & Reference Gate

Before writing the first source file for a non-trivial task, raw/under-specified prompt, new UI, or domain-standard problem (even on a vanilla HTML/CSS/JS or stdlib stack with no third-party libraries):
1. Run `spec-kernel` **Reference Discovery (Phase 0)** to pin the 4-part mini-spec and 1-3 authoritative references (domain standard/specification, official API docs, or vetted OSS/UI reference).
2. For small local extensions where existing repository patterns are the sole authority, explicitly record `no-reference: local-pattern` and proceed.
3. For third-party library APIs or language-specific typing details, retrieve official documentation via `context7` (if mounted) or targeted `web_search`/official docs when host/network rules allow it -- never rely on stale model memory.

---

## The 5 Senior Engineering Pillars

```text
+----------------------------------------------------------------------------------------------------+
| 5 PILLARS OF SENIOR-GRADE CRAFTSMANSHIP                                                            |
+------------------------------------+---------------------------------------------------------------+
| 1. Modular Topology (< 300 Lines)  | Clean separation of concerns; decomposed cohesive modules.    |
| 2. Strict Type Contracts           | Strongly typed models; boundary adapter parsing.              |
| 3. Defensive Engineering           | Fail-fast validation, custom error taxonomy, safe chaining.   |
| 4. Test-Driven Development (TDD)   | Red -> Green -> Refactor -> Adversarial Edge Case Hardening.  |
| 5. Observability & Verification    | Structured logging, context managers (`with`), headless runs. |
+------------------------------------+---------------------------------------------------------------+
```

---

## Pillar 1: Modular File Topology & Decomposition Recipes

Large monolithic files degrade LLM reasoning and make human maintenance painful.

### The Clean Layering Architecture (Ports & Adapters Lite)
```text
src/<pkg>/
|-- models/         # Pure data structures & value objects (Immutable, zero side-effects)
|-- domain/         # Core business logic, algorithms, and domain calculation functions
|-- services/       # Orchestration layer (coordinates domain logic, storage, and I/O)
|-- adapters/       # External I/O (REST clients, WebSocket streamers, database drivers)
\-- exceptions.py   # Explicit domain exception hierarchy
```

### The 300-Line Limit & Constructive Decomposition Recipe
- **Target File Length:** Prefer files $\le 300$ lines for new or substantially modified modules.
- **Scope Guard:** Do not refactor existing oversized files, rename helpers, or reorganize topology unless the requested task directly requires it or the user explicitly approves the broader change.
- **Decomposition Path (When a module grows > 300 lines and refactoring is in scope):**
  1. Avoid dumping new logic into generic `utils.py` or `helpers.py`; respect existing repository conventions when making surgical changes.
  2. Split the file into a faceted subpackage (e.g. `ingestion/` -> `poller.py`, `streamer.py`, `dedup.py`).
  3. Expose the clean public interface through `__init__.py` using explicit `__all__ = [...]`.

### Workspace Placement, Skills & Utility README Standard

- **Permanent home:** Place new standalone utilities, CLI scripts, web apps, and local services intended for regular use in their approved permanent repository root, not in temporary development or notes folders. Respect explicit user-selected destinations and governing project rules; do not relocate existing projects unasked.
- **Outside `cwd`:** Before creating files outside the current working directory or at a destination not explicitly approved, agree the permanent directory with the user. Existing explicit approval counts; follow host access and directory-registration rules. Never silently leave the working utility in a temporary folder instead.
- **Development closeout:** If developed temporarily, transfer the working files to the approved permanent home before completion, remove dependencies on old relative paths, and verify startup and tests from the new directory. After verification, propose deletion of the temporary development folder and require explicit confirmation before deleting it. If cleanup is not approved, report remaining duplicates as pending; do not present the gate as passed.
- **Skill scope:** Keep project-specific skills at `<project>/.pi/skills/<skill-name>/SKILL.md`. Register skills intended for any working directory, including isolated projects, at `~/.omp/agent/skills/<skill-name>` directly or by symlink, only with approval for global changes. Verify cross-directory discovery and safe operation: global visibility never grants permission to write into another project's protected directories.
- **Canonical README:** Every standalone utility/program must maintain one current root `README.md` for its owner and future agents. Include:
  1. Purpose and current status (in development or in operation under observation).
  2. Complete directory/file map and the role of each script, configuration, and module.
  3. External dependencies, URLs, non-secret resource IDs, and related skills; never include secrets, API keys, tokens, or secret URLs.
  4. Run, test, and deployment commands, where applicable.
  5. Limitations, known risks, and scaling/debugging notes.

---

## Pillar 2: Strict Type Contracts & Boundary Ingestion

Never pass unvalidated raw dictionaries (`dict[str, Any]`) across internal subsystem boundaries.

### Constructive Boundary Ingestion Pattern:
When receiving external untyped data (JSON from REST/WebSockets/files), **parse it immediately at the adapter boundary** into an immutable typed dataclass or Pydantic model:

```python
from dataclasses import dataclass
from typing import NewType, Optional

TokenAddress = NewType("TokenAddress", str)

@dataclass(frozen=True)
class OrderBookSnapshot:
    token_address: TokenAddress
    bid_depth_usd: float
    ask_depth_usd: float
    timestamp_ms: int

    @classmethod
    def from_raw_payload(cls, data: dict[str, object]) -> "OrderBookSnapshot":
        """Constructive boundary parser: validates and types raw JSON safely."""
        token = str(data.get("address", ""))
        if not token:
            raise ValueError("Payload missing required 'address' field")
        return cls(
            token_address=TokenAddress(token),
            bid_depth_usd=float(data.get("bids", 0.0)),
            ask_depth_usd=float(data.get("asks", 0.0)),
            timestamp_ms=int(data.get("ts", 0)),
        )

    def calculate_imbalance(self) -> float:
        total = self.bid_depth_usd + self.ask_depth_usd
        if total <= 0.0:
            return 0.0
        return (self.bid_depth_usd - self.ask_depth_usd) / total
```

---

## Pillar 3: Defensive Engineering & Structured Error Chaining

Senior engineering avoids bare exceptions and silent failures by using explicit domain hierarchies and contextual chaining.

### Custom Exception Hierarchy:
```python
class ApplicationError(Exception):
    """Base exception for application-specific errors."""

class ValidationError(ApplicationError):
    """Raised when input parameters fail invariant validation."""

class StorageUnavailableError(ApplicationError):
    """Raised when persistent storage cannot be reached or locked."""

class RateLimitExceededError(ApplicationError):
    """Raised when external API quotas are exhausted."""
```

### Constructive Error Handling Patterns:
- **Never swallow errors silently:** Replace `except Exception: pass` with explicit logging and contextual re-raising:
```python
# GOOD: Contextual exception chaining preserving original traceback
try:
    with open(filepath, "r", encoding="utf-8") as f:
        data = f.read()
except FileNotFoundError as err:
    logger.warning("Configuration file missing: %s", filepath)
    raise ConfigurationError(f"Missing required config at {filepath}") from err
```
- **Fail-Fast Boundary Checks:** Assert invariants at the entry of public functions:
```python
def execute_order(amount_usd: float, token_address: TokenAddress) -> None:
    if amount_usd <= 0.0:
        raise ValidationError(f"Order amount must be positive, got {amount_usd}")
```
- **Resource Hygiene:** Always wrap file, network, and database operations in context managers (`with` / `async with`) to prevent socket/file descriptor leaks.

---

## Pillar 4: The 4-Phase TDD Implementation Loop

Prefer the TDD cycle for every non-trivial function or module. If the host project, task size, missing test harness, or explicit user instruction makes strict TDD impractical, define observable success criteria first and use the narrowest safe verification fallback.

```text
+-------------------+     +-------------------+     +-------------------+     +-------------------+
| 1. RED (Test)     | --> | 2. GREEN (Code)   | --> | 3. REFACTOR       | --> | 4. HARDEN (Edges) |
| Failing test spec |     | Minimal passing   |     | Clean & optimize  |     | Boundary attacks  |
+-------------------+     +-------------------+     +-------------------+     +-------------------+
```

### 1. RED (Write Failing Test First)
When practical, write or update a targeted test near the existing test layout, for example `tests/unit/test_<module>.py`, asserting desired inputs, outputs, and expected exceptions. Run headless with a bounded command:
```bash
pytest -v -q --tb=short tests/unit/test_<module>.py
```

### 2. GREEN (Minimal Passing Code)
- **Verify Before Mutate:** Inspect current target lines with `read` before applying `edit`.
- Implement the simplest, cleanest solution that satisfies the test.

### 3. REFACTOR (Elegance & Performance)
Clean up code duplication and ensure strict typing. Optimize or vectorize algorithms (e.g. Polars / DuckDB / NumPy) only when performance is part of the task, the dependency already exists or is approved, and the change is verified.

### 4. HARDEN (Adversarial Edge-Case Matrix)
Add test cases specifically probing boundary edge cases:
- **Null / None / Empty:** Empty strings, empty collections, `None` values;
- **Numerical Boundaries:** Zero division ($0 / 0$), negative amounts, `NaN`, `+Inf`, floating point precision;
- **Collection Overflows:** 0-item, 1-item, and 100,000-item collections;
- **Network / Concurrency:** Timeouts, disconnects, partial JSON payloads.

---

## Pillar 5: Test Execution & Verification Fallback Matrix

Always verify code execution with headless, non-interactive commands. Prefer targeted checks for touched files or packages before broad test suites. If the primary test runner is missing, use local-only fallbacks and do not trigger implicit installs without approval:

| Language / Stack | Primary Test Runner | Fallback (when runner is missing) |
|---|---|---|
| **Python** | `pytest -v -q --tb=short <targeted-test>` / `python3 -m unittest` | `python3 -m py_compile <file.py>` |
| **Node / TypeScript** | `node --test <target>` / `npm test -- --run` / `npx --no-install vitest run` | `node --check <file.js>` / `npx --no-install tsc --noEmit` |
| **Rust** | `cargo test --quiet <target>` | `cargo check` |
| **Go** | `go test ./<target-package>` | `go vet ./<target-package>` |

### Invariant Test Gate (Phase 0 & Non-Trivial Logic)
- When a local stdlib or project test runner is available (`node --test`, `pytest`, `python3 -m unittest`, `cargo test`, `go test`), shipping non-trivial domain logic or Phase 0 standard invariants with `0` automated tests is a **GATE FAIL**, not an acceptable "limitation".
- Syntax and type checks (`node --check`, `py_compile`, `tsc --noEmit`) verify parsing/types only -- never treat them as proof of runtime or domain invariants.
- Write and run a targeted automated test suite covering the core Phase 0 invariants and critical edge cases; only fall back to syntax-only checks when no runnable test runtime exists in the environment (and report why).

### UI Visual & Geometry Gate (Browser / Web UI)
- Verify using the actual target delivery mode (e.g., local HTTP server whenever ES modules, `fetch`, or CORS require HTTP -- never a broken `file://` fallback; `file://` is valid only for self-contained file-opened tools).
- Check rendered geometry across desktop and narrow viewports -- including dynamic resize and `devicePixelRatio > 1` when canvas or flex/grid sizing is used: confirm that **all** primary and secondary panels (main view, sidebars, controls/legends) have non-degenerate sizes with no unintended clipping or overflow (`rect.bottom <= innerHeight` for viewport-locked/single-screen layouts; proper scroll containers with reachable controls for intentionally scrollable pages). Run viewport/DPR emulation checks in a separate temporary tab (and close it afterward) or clear emulation before handing a persistent/user tab back.
- Capture and directly inspect at least one live screenshot of the running URL (never discard it in an unused variable), verify zero console/page errors, and exercise key interactive flows (initial load, primary actions, pause/reset, and at least one visible failure/empty state).
- Never build inline `onclick`/`onchange` (or other executable attributes) by concatenating strings with data; use DOM nodes, `textContent`, and `addEventListener` (direct or delegated).

### Deploy Gate: Inline Scripts and Google Apps Script
- Before any deployment, run `node --check` on every `.gs` file (e.g. `node --check - < Code.gs`) and on each executable inline `<script>` extracted from `.html` with an HTML parser. For module blocks use `node --input-type=module --check -`; if templates generate JavaScript, also render representative success/error pages and check their executable blocks. Fail the gate on missing expected blocks or nonzero exit; HTML/LSP diagnostics do not replace these checks. Clean temporary test artifacts.
- For Apps Script, parse `appsscript.json` and verify the runtime, OAuth scopes required by the actual service calls, and the target deployment's access and execution identity. Do not broaden access as an authorization workaround. After updating the intended version, verify the owner's `/exec` load and error/consent behavior when permitted; distinguish deployed metadata from browser acceptance.

### Failure Mode Protocol (Breaking the Loop)
If a test, build, or command fails twice with the same root cause:
1. **STOP immediately.** Do not make repeated random edits.
2. **Diagnose:** Print command, exact stderr, and why the previous hypothesis was invalid.
3. **Ask / Propose:** Present a 2-sentence summary and concrete alternative fix to the user.

---

## Senior Implementation Verification Checklist

```text
======================================================================
               SENIOR IMPLEMENTATION VERIFICATION GATE
======================================================================
[ ] 0. Reference & Spec Gate: Phase 0 contract + references recorded (or explicit no-reference: local-pattern).
[ ] 1. Type Safety Check:     All signatures fully typed; no untyped dicts.
[ ] 2. File Sizing Check:     New/substantially modified files target <= 300 lines; broader refactors approved.
[ ] 3. Topology Check:        Single-responsibility layout; no new generic dumping grounds.
[ ] 4. Error Safety Check:    Explicit domain exceptions; zero bare 'except:'.
[ ] 5. Edge-Case Coverage:    Empty/zero/None/boundary inputs tested.
[ ] 6. Invariant Test Gate:   Automated tests for Phase 0 invariants & edges PASS 100%
    (0 tests when a local runner exists = FAIL; syntax check alone is insufficient).
[ ] 7. UI & Deploy Gate:      Browser UI verified via target delivery mode (all panels
    non-degenerate, no unintended clipping/overflow incl. resize/DPR>1, 0 console errors,
    inspected screenshot); .gs/inline scripts pass node --check, no dynamic inline
    handlers, manifest/permissions verified.
[ ] 8. Placement, Skills & README Gate: New utilities have an approved permanent home
    or an explicitly user-selected destination,
    no outstanding development duplicates, correctly scoped associated skills, and a
    current root README with file map, dependencies, and verification commands.
    Report unapproved cleanup as pending.
======================================================================
```

---

## Output Format for Implementation Tasks

When completing a coding task under this skill, summarize using this structured format:

```text
Implementation Complete: <Module Name>
- File Topology: <src/path/to/file.py> (XX lines, Single Responsibility: <role>)
- Data Contracts: <Model classes or Type definitions created>
- Defensive Invariants: <Validations, custom exceptions, and bounds enforced>
- Test Suite: <tests/path/to/test_file.py> (X happy-path, Y adversarial edge-case tests)
- Verification Result: [PASS/FAIL/SKIPPED] <exact command and observed result>
```
