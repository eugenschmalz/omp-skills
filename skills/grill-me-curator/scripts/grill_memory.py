#!/usr/bin/env python3
"""Deterministic structure helper for the synthetic Grill-me memory prototype.

Standard library only; no framework, no service, no network.

Scope of this helper
--------------------
* Validates the *structure* of a declared synthetic memory file and of the
  curator evidence/operations documents.
* Constrains every path it touches to a declared synthetic prototype root.
* Shows a deterministic preview and applies changes only when the caller
  supplies the preview id that matches the current memory file.

Non-claims
----------
* It does not judge semantic truth, usefulness, applicability or source
  completeness.
* It does not authenticate anybody. ``--expect-preview`` is application
  approval simulated in the process, not OS authentication.
* It does not protect the memory file against an arbitrary editor that ignores
  this single-writer regime. Direct manual editing outside an application
  operation remains supported.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

# --------------------------------------------------------------------------
# Contract constants
# --------------------------------------------------------------------------

ROOT_MARKER = ".grill-synthetic.json"
ROOT_MARKER_SCHEMA = "grill-synthetic-root/v1"
MEMORY_SCHEMA = "grill-memory/v1"
OPERATIONS_SCHEMA = "grill-memory-operations/v1"
EVIDENCE_SCHEMA = "grill-evidence/v1"
PREVIEW_SCHEMA = "grill-memory-preview/v1"
APPLY_SCHEMA = "grill-memory-apply/v1"
INPUT_REPORT_SCHEMA = "grill-input-report/v1"

DEFAULT_MEMORY = "memory/grill-memory.md"

MEMORY_HEADER: tuple[str, ...] = (
    "# Grill-me memory (schema: grill-memory/v1)",
    "",
    "SYNTHETIC PROTOTYPE DATA ONLY. Fixture for the Grill-me synthetic prototype;",
    "contains no user data. The project checkpoint document is not this database.",
)

RECORD_ID_RE = re.compile(r"^GM-\d{4}$")
ANCHOR_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

STATES = ("active", "needs-confirmation", "superseded", "revoked")
TERMINAL_STATES = ("superseded", "revoked")
CONFIRMATIONS = ("user-confirmed", "assistant-reported", "unconfirmed")
COVERAGE_VALUES = ("complete", "partial", "unknown")
EVIDENCE_KINDS = ("user-message", "assistant-message")
ANCESTRY_VALUES = ("known", "unknown")

# The canonical Markdown form renders an empty value as this literal, so the
# literal itself cannot be stored as a value: doing so would silently read back
# as empty. Values carrying it are rejected before any write.
RESERVED_EMPTY_LITERAL = "none"

LIST_FIELDS = ("supersedes",)
RECORD_FIELDS = (
    "answer",
    "applicability",
    "conditions",
    "confirmation",
    "confirmed_date",
    "source",
    "state",
    "gap",
    "supersedes",
    "superseded_by",
)
REQUIRED_FIELDS = (
    "answer",
    "applicability",
    "conditions",
    "confirmation",
    "source",
    "state",
)
NON_EMPTY_FIELDS = (
    "answer",
    "applicability",
    "confirmation",
    "source",
    "state",
)
SETTABLE_FIELDS = ("answer", "applicability", "conditions", "gap", "source")

EXIT_OK = 0
EXIT_INVALID = 1
EXIT_USAGE = 2
EXIT_REFUSED = 3


class Refusal(Exception):
    """A bounded, explainable refusal: unsafe path, stale preview, held lock."""

    def __init__(self, message: str, code: int = EXIT_REFUSED) -> None:
        super().__init__(message)
        self.code = code


# --------------------------------------------------------------------------
# Root and path containment
# --------------------------------------------------------------------------


def load_root(root_arg: str) -> Path:
    """Resolve a declared synthetic prototype root, or refuse."""
    root = Path(root_arg)
    if root.is_symlink():
        raise Refusal(f"root is a symlink: {root_arg}")
    if not root.is_dir():
        raise Refusal(f"root is not a directory: {root_arg}")
    real = Path(os.path.realpath(root))
    marker = real / ROOT_MARKER
    if marker.is_symlink():
        raise Refusal(f"root marker is a symlink: {ROOT_MARKER}")
    if not marker.is_file():
        raise Refusal(
            f"not a declared synthetic root: {ROOT_MARKER} is missing in {real.name}"
        )
    try:
        declaration = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise Refusal(f"root marker is not readable JSON: {error}") from error
    if not isinstance(declaration, dict):
        raise Refusal("root marker must be a JSON object")
    if declaration.get("schema") != ROOT_MARKER_SCHEMA:
        raise Refusal(f"root marker schema must be {ROOT_MARKER_SCHEMA}")
    if declaration.get("synthetic_only") is not True:
        raise Refusal("root marker must declare synthetic_only: true")
    return real


def resolve_within(
    root: Path,
    rel: str,
    *,
    suffix: str | None = None,
    allow_missing: bool = False,
) -> Path:
    """Resolve one relative path inside the root, or refuse."""
    if not isinstance(rel, str) or not rel.strip():
        raise Refusal("empty path is refused")
    candidate = Path(rel)
    if candidate.is_absolute():
        raise Refusal(f"absolute path is refused: {rel}")
    parts = candidate.parts
    if not parts:
        raise Refusal(f"empty path is refused: {rel}")
    for part in parts:
        if part in ("", ".", ".."):
            raise Refusal(f"path traversal is refused: {rel}")
        if part.startswith("."):
            raise Refusal(f"hidden path segment is refused: {rel}")
    if suffix is not None and not parts[-1].endswith(suffix):
        raise Refusal(f"path must end with {suffix}: {rel}")

    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise Refusal(f"symlink is refused: {rel}")
    if current.exists():
        if not current.is_file():
            raise Refusal(f"not a regular file: {rel}")
    elif allow_missing:
        if not current.parent.is_dir():
            raise Refusal(f"parent directory does not exist: {rel}")
    else:
        raise Refusal(f"path does not exist: {rel}")
    if Path(os.path.realpath(current)) != current:
        raise Refusal(f"path escapes the declared synthetic root: {rel}")
    return current


def read_json(path: Path) -> dict:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise Refusal(f"cannot read JSON document {path.name}: {error}") from error
    if not isinstance(doc, dict):
        raise Refusal(f"document must be a JSON object: {path.name}")
    return doc


# --------------------------------------------------------------------------
# Memory document: parse / serialize
# --------------------------------------------------------------------------


def parse_memory(text: str) -> list[dict]:
    """Parse the record blocks of a Grill-me memory document.

    Everything before the first ``## GM-XXXX`` heading is a preamble and is not
    part of the parsed structure. Field values are single-line by design.
    """
    records: list[dict] = []
    current: dict | None = None
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        heading = re.match(r"^##\s+(.*?)\s*$", line)
        if heading:
            current = {"id": heading.group(1)}
            records.append(current)
            continue
        if current is None:
            continue
        field = re.match(r"^-\s+([A-Za-z_][A-Za-z0-9_]*):\s?(.*)$", line)
        if field is None:
            if line.strip():
                current.setdefault("_extra", []).append(line.strip())
            continue
        key, value = field.group(1), field.group(2).strip()
        if value == "none":
            value = ""
        if key in LIST_FIELDS:
            current[key] = [item.strip() for item in value.split(",") if item.strip()]
        else:
            current[key] = value
    return records


def serialize_memory(records: list[dict]) -> str:
    """Render records in canonical form so unchanged input stays byte-stable."""
    lines = list(MEMORY_HEADER)
    for record in records:
        lines.append("")
        lines.append(f"## {record.get('id', '')}")
        lines.append("")
        for field in RECORD_FIELDS:
            value = record.get(field, "")
            if field in LIST_FIELDS:
                rendered = ", ".join(value) if value else "none"
            else:
                rendered = value if value else "none"
            lines.append(f"- {field}: {rendered}")
    return "\n".join(lines) + "\n"


def blank_record() -> dict:
    return {field: ([] if field in LIST_FIELDS else "") for field in RECORD_FIELDS}


def digest_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _value_errors(rid: str, field: str, value: object, *, list_item: bool) -> list[str]:
    label = f"{rid}: item in '{field}'" if list_item else f"{rid}: field '{field}'"
    if not isinstance(value, str):
        return [f"{label} must be a string"]
    if value == "":
        return []
    errors: list[str] = []
    if "\n" in value or "\r" in value:
        errors.append(
            f"{label} must be single-line; a line break is not representable in the "
            "canonical format and would corrupt the record"
        )
    if value != value.strip():
        errors.append(
            f"{label} must not have leading or trailing whitespace; it would not "
            "survive a round trip"
        )
    if value == RESERVED_EMPTY_LITERAL:
        errors.append(
            f"{label} cannot be the reserved literal '{RESERVED_EMPTY_LITERAL}', which "
            "means 'no value' in the canonical format"
        )
    if list_item and "," in value:
        errors.append(
            f"{label} must not contain ','; list fields are comma-separated, so the "
            "item would split into several entries"
        )
    return errors


def validate_field_values(record: dict) -> list[str]:
    """Reject values the canonical single-line format cannot represent."""
    rid = record.get("id", "") or "<missing id>"
    errors: list[str] = []
    for field in RECORD_FIELDS:
        value = record.get(field, [] if field in LIST_FIELDS else "")
        if field in LIST_FIELDS:
            if not isinstance(value, list):
                errors.append(f"{rid}: field '{field}' must be a list")
                continue
            for item in value:
                errors.extend(_value_errors(rid, field, item, list_item=True))
        else:
            errors.extend(_value_errors(rid, field, value, list_item=False))
    return errors


def round_trip_errors(records: list[dict]) -> list[str]:
    """Serialize then re-parse; any difference means the form is lossy.

    This is the invariant behind the explicit value checks: an accepted memory
    state must read back exactly as it was written.
    """
    reparsed = parse_memory(serialize_memory(records))
    if len(reparsed) != len(records):
        return [
            "round-trip check failed: "
            f"{len(records)} record(s) became {len(reparsed)} after re-parsing"
        ]
    errors: list[str] = []
    for original, again in zip(records, reparsed):
        rid = original.get("id", "") or "<missing id>"
        if again.get("_extra"):
            errors.append(
                f"{rid}: round-trip check failed: re-parsing would produce an "
                "unrecognized line inside the record block"
            )
        for field in RECORD_FIELDS:
            empty = [] if field in LIST_FIELDS else ""
            if original.get(field, empty) != again.get(field, empty):
                errors.append(
                    f"{rid}: round-trip check failed: field '{field}' would change "
                    "when read back"
                )
    return errors


# --------------------------------------------------------------------------
# Evidence documents
# --------------------------------------------------------------------------


def load_evidence(root: Path, rel_paths: list[str]) -> tuple[dict, list[str]]:
    """Load declared evidence documents; return (index, warnings)."""
    index: dict[str, dict] = {}
    warnings: list[str] = []
    for rel in rel_paths:
        if not isinstance(rel, str) or not rel:
            raise Refusal("evidence entry must be a non-empty relative path")
        path = resolve_within(root, rel, suffix=".json")
        doc = read_json(path)
        if doc.get("schema") != EVIDENCE_SCHEMA:
            raise Refusal(f"evidence schema must be {EVIDENCE_SCHEMA}: {rel}")
        if doc.get("synthetic_only") is not True:
            raise Refusal(f"evidence document must declare synthetic_only: true: {rel}")
        coverage = doc.get("coverage")
        if coverage not in COVERAGE_VALUES:
            raise Refusal(
                f"evidence coverage must be one of {COVERAGE_VALUES}: {rel}"
            )
        if coverage != "complete":
            warnings.append(
                f"coverage_{coverage}: {rel} declares coverage '{coverage}'; "
                "dependent candidates must not be applied from it"
            )
        items = doc.get("items")
        if not isinstance(items, list) or not items:
            raise Refusal(f"evidence document needs a non-empty 'items' list: {rel}")
        groups: dict[str, list[str]] = {}
        for item in items:
            if not isinstance(item, dict):
                raise Refusal(f"evidence item must be an object: {rel}")
            item_id = item.get("id")
            if not isinstance(item_id, str) or not ANCHOR_RE.match(item_id):
                raise Refusal(f"evidence item id is invalid: {rel}")
            if item_id in index:
                raise Refusal(f"duplicate evidence id '{item_id}'")
            kind = item.get("kind")
            if kind not in EVIDENCE_KINDS:
                raise Refusal(f"evidence kind must be one of {EVIDENCE_KINDS}: {item_id}")
            material = item.get("material")
            if not isinstance(material, str) or not material:
                raise Refusal(f"evidence item needs a 'material' path: {item_id}")
            resolve_within(root, material)
            ancestry = item.get("ancestry", "known")
            if ancestry not in ANCESTRY_VALUES:
                raise Refusal(f"evidence ancestry must be one of {ANCESTRY_VALUES}: {item_id}")
            if ancestry == "unknown":
                warnings.append(
                    f"unknown_ancestry: evidence '{item_id}' has unknown ancestry and "
                    "does not establish independent repetition"
                )
            shared = item.get("shared_ancestor") or ""
            if shared:
                groups.setdefault(str(shared), []).append(item_id)
            index[item_id] = {
                "id": item_id,
                "kind": kind,
                "material": material,
                "ancestry": ancestry,
                "shared_ancestor": shared,
                "document": rel,
            }
        for shared, members in sorted(groups.items()):
            if len(members) > 1:
                warnings.append(
                    f"shared_ancestor: evidence {sorted(members)} share ancestor "
                    f"'{shared}' and count once, not {len(members)} times"
                )
    return index, warnings


def split_source(source: str) -> tuple[str, str]:
    if "#" in source:
        material, anchor = source.rsplit("#", 1)
    else:
        material, anchor = source, ""
    return material, anchor


# --------------------------------------------------------------------------
# Structure validation
# --------------------------------------------------------------------------


def validate_records(records: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for record in records:
        rid = record.get("id", "") or "<missing id>"
        if not RECORD_ID_RE.match(record.get("id", "")):
            errors.append(f"{rid}: record id must match GM-NNNN")
        if record.get("id", "") in seen:
            errors.append(f"{rid}: duplicate record id")
        seen.add(record.get("id", ""))
        for key in record:
            if key == "id" or key.startswith("_"):
                continue
            if key not in RECORD_FIELDS:
                errors.append(f"{rid}: unknown field '{key}'")
        if record.get("_extra"):
            errors.append(f"{rid}: unrecognized line(s) inside the record block")
        for field in REQUIRED_FIELDS:
            if field not in record:
                errors.append(f"{rid}: missing required field '{field}'")
        for field in NON_EMPTY_FIELDS:
            if field in record and not record.get(field):
                errors.append(f"{rid}: field '{field}' must not be empty")

        confirmation = record.get("confirmation", "")
        state = record.get("state", "")
        date = record.get("confirmed_date", "")
        if confirmation and confirmation not in CONFIRMATIONS:
            errors.append(f"{rid}: confirmation must be one of {CONFIRMATIONS}")
        if state and state not in STATES:
            errors.append(f"{rid}: state must be one of {STATES}")
        if confirmation == "user-confirmed":
            if not date:
                errors.append(f"{rid}: user-confirmed requires confirmed_date")
            elif not DATE_RE.match(date):
                errors.append(f"{rid}: confirmed_date must be YYYY-MM-DD")
        else:
            if date:
                errors.append(
                    f"{rid}: confirmed_date is only valid for user-confirmed records"
                )
            if state and state not in ("needs-confirmation",) + TERMINAL_STATES:
                errors.append(
                    f"{rid}: '{confirmation}' confirmation cannot be '{state}'; it may "
                    "only stay in 'needs-confirmation' or move to a terminal state "
                    "('superseded'/'revoked'). Promotion needs a 'confirm' operation"
                )
        if state == "superseded" and not record.get("superseded_by"):
            errors.append(f"{rid}: superseded state requires superseded_by")
        if state != "superseded" and record.get("superseded_by"):
            errors.append(f"{rid}: superseded_by is only valid for superseded records")

    ids = {record.get("id", "") for record in records}
    for record in records:
        rid = record.get("id", "") or "<missing id>"
        for other in record.get("supersedes", []):
            if other not in ids:
                errors.append(f"{rid}: supersedes unknown record '{other}'")
            if other == record.get("id"):
                errors.append(f"{rid}: record cannot supersede itself")
        target = record.get("superseded_by")
        if target and target not in ids:
            errors.append(f"{rid}: superseded_by unknown record '{target}'")
        if target and target == record.get("id"):
            errors.append(f"{rid}: record cannot supersede itself")
    for record in records:
        errors.extend(validate_field_values(record))
    errors.extend(round_trip_errors(records))
    return errors


def validate_sources(
    root: Path,
    records: list[dict],
    evidence: dict[str, dict],
) -> list[str]:
    errors: list[str] = []
    for record in records:
        rid = record.get("id", "") or "<missing id>"
        source = record.get("source", "")
        if not source:
            continue
        material, anchor = split_source(source)
        try:
            resolve_within(root, material)
        except Refusal as error:
            errors.append(f"{rid}: source is not declared synthetic data ({error})")
            continue
        if anchor:
            if not ANCHOR_RE.match(anchor):
                errors.append(f"{rid}: source anchor '{anchor}' is invalid")
                continue
            item = evidence.get(anchor)
            if item is None:
                errors.append(f"{rid}: source anchor '{anchor}' is not declared evidence")
                continue
            if item["material"] != material:
                errors.append(
                    f"{rid}: source anchor '{anchor}' belongs to "
                    f"'{item['material']}', not '{material}'"
                )
            if record.get("confirmation") == "user-confirmed" and item["kind"] != "user-message":
                errors.append(
                    f"{rid}: user-confirmed requires user-message evidence; "
                    f"'{anchor}' is '{item['kind']}'"
                )
        elif record.get("confirmation") == "user-confirmed":
            errors.append(f"{rid}: user-confirmed requires a declared evidence anchor")
    return errors


def structural_warnings(records: list[dict]) -> list[str]:
    warnings: list[str] = []
    groups: dict[str, list[str]] = {}
    for record in records:
        if record.get("state") == "active":
            key = " ".join(record.get("applicability", "").split()).lower()
            if key:
                groups.setdefault(key, []).append(record.get("id", ""))
    for key, members in sorted(groups.items()):
        if len(members) > 1:
            warnings.append(
                f"duplicate_applicability: active records {sorted(members)} share "
                "the same applicability text; the curator must resolve or flag the "
                "conflict before it is treated as agreed"
            )
    for record in records:
        if record.get("state") == "needs-confirmation":
            warnings.append(
                f"needs_confirmation: {record.get('id', '')} is not user-confirmed and "
                "must not be presented as agreed"
            )
        if record.get("gap"):
            warnings.append(
                f"partial_answer: {record.get('id', '')} records an explicit unknown "
                f"part ('{record.get('gap')}')"
            )
    return warnings


# --------------------------------------------------------------------------
# Operations
# --------------------------------------------------------------------------


def next_record_id(records: list[dict]) -> str:
    highest = 0
    for record in records:
        rid = record.get("id", "")
        if RECORD_ID_RE.match(rid):
            highest = max(highest, int(rid.split("-")[1]))
    return f"GM-{highest + 1:04d}"


def find_by_id(records: list[dict], rid: str) -> dict | None:
    for record in records:
        if record.get("id") == rid:
            return record
    return None


def content_key(record: dict) -> tuple:
    return (
        record.get("answer", ""),
        record.get("applicability", ""),
        record.get("conditions", ""),
        record.get("source", ""),
    )


def find_duplicate(records: list[dict], record: dict) -> dict | None:
    key = content_key(record)
    for existing in records:
        if content_key(existing) == key:
            return existing
    return None


def compact_record(record: dict) -> dict:
    """Snapshot of the non-empty record fields, for the old/new preview."""
    return {
        field: record.get(field)
        for field in RECORD_FIELDS
        if record.get(field) not in ("", [], None)
    }


def snapshot(record: dict, fields: tuple[str, ...]) -> dict:
    return {field: record.get(field, "") for field in fields}


def require_reason(operation: dict, index: int) -> str:
    reason = operation.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise Refusal(f"operation #{index} needs a non-empty 'reason'")
    return reason.strip()


def build_record(raw: dict, index: int) -> dict:
    if not isinstance(raw, dict):
        raise Refusal(f"operation #{index}: 'record' must be an object")
    record = blank_record()
    for key, value in raw.items():
        if key == "id":
            continue
        if key not in RECORD_FIELDS:
            raise Refusal(f"operation #{index}: unknown record field '{key}'")
        if key in LIST_FIELDS:
            if isinstance(value, str):
                # Alternate comma-string form: trimming is part of splitting it.
                value = [item.strip() for item in value.split(",") if item.strip()]
            if not isinstance(value, list):
                raise Refusal(f"operation #{index}: '{key}' must be a list")
            record[key] = [str(item) for item in value if str(item) != ""]
        else:
            # No silent trimming: padded or multiline values are rejected by
            # validate_field_values instead of being quietly rewritten.
            record[key] = "" if value is None else str(value)
    return record


def apply_operations(
    records: list[dict],
    operations: list[dict],
) -> tuple[list[dict], list[dict], list[dict]]:
    """Return (records, changes, skipped)."""
    working = copy.deepcopy(records)
    changes: list[dict] = []
    skipped: list[dict] = []

    for index, operation in enumerate(operations, start=1):
        if not isinstance(operation, dict):
            raise Refusal(f"operation #{index} must be an object")
        op = operation.get("op")
        if op not in ("add", "update", "replace", "confirm", "set_state"):
            raise Refusal(f"operation #{index}: unsupported op '{op}'")
        reason = require_reason(operation, index)

        if op == "add":
            record = build_record(operation.get("record", {}), index)
            raw = operation.get("record", {})
            explicit_id = str(raw.get("id", "")).strip() if isinstance(raw, dict) else ""
            if explicit_id and not RECORD_ID_RE.match(explicit_id):
                raise Refusal(f"operation #{index}: record id must match GM-NNNN")
            existing = find_by_id(working, explicit_id) if explicit_id else None
            if existing is not None:
                if all(existing.get(f) == record.get(f) for f in RECORD_FIELDS):
                    skipped.append(
                        {"op": op, "id": explicit_id, "reason": "no_change"}
                    )
                    continue
                raise Refusal(
                    f"operation #{index}: record '{explicit_id}' already exists with "
                    "different content; use 'update' or 'replace'"
                )
            duplicate = find_duplicate(working, record)
            if duplicate is not None:
                skipped.append(
                    {
                        "op": op,
                        "id": duplicate.get("id", ""),
                        "reason": "duplicate",
                    }
                )
                continue
            record["id"] = explicit_id or next_record_id(working)
            working.append(record)
            changes.append(
                {
                    "op": op,
                    "id": record["id"],
                    "effect": "add",
                    "reason": reason,
                    "before": None,
                    "after": compact_record(record),
                }
            )
            continue

        rid = operation.get("id")
        if not isinstance(rid, str) or not rid:
            raise Refusal(f"operation #{index}: '{op}' needs an 'id'")
        target = find_by_id(working, rid)
        if target is None:
            raise Refusal(f"operation #{index}: unknown record '{rid}'")

        if op == "update":
            updates = operation.get("set")
            if not isinstance(updates, dict) or not updates:
                raise Refusal(f"operation #{index}: 'update' needs a non-empty 'set'")
            changed_fields: list[str] = []
            before: dict = {}
            for key, value in updates.items():
                if key not in SETTABLE_FIELDS:
                    raise Refusal(
                        f"operation #{index}: '{key}' is not updatable; use "
                        "'confirm' or 'set_state'"
                    )
                new_value = "" if value is None else str(value)
                if target.get(key, "") != new_value:
                    before[key] = target.get(key, "")
                    changed_fields.append(key)
                    target[key] = new_value
            if not changed_fields:
                skipped.append({"op": op, "id": rid, "reason": "no_change"})
                continue
            ordered = sorted(changed_fields)
            changes.append(
                {
                    "op": op,
                    "id": rid,
                    "effect": "update",
                    "fields": ordered,
                    "reason": reason,
                    "before": {key: before[key] for key in ordered},
                    "after": {key: target.get(key, "") for key in ordered},
                }
            )
            continue

        if op == "replace":
            record = build_record(operation.get("record", {}), index)
            raw = operation.get("record", {})
            explicit_id = str(raw.get("id", "")).strip() if isinstance(raw, dict) else ""
            if explicit_id and not RECORD_ID_RE.match(explicit_id):
                raise Refusal(f"operation #{index}: record id must match GM-NNNN")
            record["id"] = explicit_id or next_record_id(working)
            if find_by_id(working, record["id"]) is not None:
                raise Refusal(
                    f"operation #{index}: replacement id '{record['id']}' already exists"
                )
            before_record = compact_record(target)
            target["state"] = "superseded"
            target["superseded_by"] = record["id"]
            record["supersedes"] = [rid]
            working.append(record)
            changes.append(
                {
                    "op": op,
                    "id": rid,
                    "effect": "replace",
                    "replacement": record["id"],
                    "reason": reason,
                    "before": before_record,
                    "after": compact_record(record),
                }
            )
            continue

        if op == "confirm":
            date = str(operation.get("confirmed_date", ""))
            source = str(operation.get("source", ""))
            if not DATE_RE.match(date):
                raise Refusal(f"operation #{index}: 'confirm' needs confirmed_date YYYY-MM-DD")
            if not source:
                raise Refusal(f"operation #{index}: 'confirm' needs an evidence 'source'")
            tracked = ("confirmation", "confirmed_date", "source", "state")
            resulting = {
                "confirmation": "user-confirmed",
                "confirmed_date": date,
                "source": source,
                "state": "active",
            }
            if all(target.get(field, "") == resulting[field] for field in tracked):
                skipped.append({"op": op, "id": rid, "reason": "no_change"})
                continue
            before_state = snapshot(target, tracked)
            target.update(resulting)
            changes.append(
                {
                    "op": op,
                    "id": rid,
                    "effect": "confirm",
                    "reason": reason,
                    "before": before_state,
                    "after": snapshot(target, tracked),
                }
            )
            continue

        if op == "set_state":
            state = operation.get("state")
            if state not in ("active", "needs-confirmation", "revoked"):
                raise Refusal(
                    f"operation #{index}: 'set_state' allows active, needs-confirmation, revoked"
                )
            if target.get("state") == state:
                skipped.append({"op": op, "id": rid, "reason": "no_change"})
                continue
            before_state = snapshot(target, ("state",))
            target["state"] = state
            changes.append(
                {
                    "op": op,
                    "id": rid,
                    "effect": "set_state",
                    "reason": reason,
                    "before": before_state,
                    "after": snapshot(target, ("state",)),
                }
            )
            continue

    return working, changes, skipped


# --------------------------------------------------------------------------
# Preview and apply
# --------------------------------------------------------------------------


def compute_preview(
    root: Path,
    memory_rel: str,
    operations_rel: str,
    extra_evidence: list[str] | None = None,
) -> tuple[dict, bytes]:
    """Return (preview report, canonical serialized memory after the operations)."""
    memory_path = resolve_within(root, memory_rel, suffix=".md", allow_missing=True)
    operations_path = resolve_within(root, operations_rel, suffix=".json")
    operations_doc = read_json(operations_path)
    if operations_doc.get("schema") != OPERATIONS_SCHEMA:
        raise Refusal(f"operations schema must be {OPERATIONS_SCHEMA}")

    declared_evidence = operations_doc.get("evidence", [])
    if not isinstance(declared_evidence, list):
        raise Refusal("'evidence' must be a list of relative paths")
    evidence, warnings = load_evidence(
        root, list(declared_evidence) + list(extra_evidence or [])
    )

    operations = operations_doc.get("operations", [])
    if not isinstance(operations, list):
        raise Refusal("'operations' must be a list")

    before_bytes = memory_path.read_bytes() if memory_path.exists() else b""
    before_records = parse_memory(before_bytes.decode("utf-8"))
    errors = validate_records(before_records)

    after_records, changes, skipped = apply_operations(before_records, operations)
    errors += validate_records(after_records)
    errors += validate_sources(root, after_records, evidence)
    warnings += structural_warnings(after_records)

    after_bytes = serialize_memory(after_records).encode("utf-8")
    preview = {
        "schema": PREVIEW_SCHEMA,
        "memory_path": memory_rel,
        "operations_path": operations_rel,
        "before_digest": digest_bytes(before_bytes),
        "after_digest": digest_bytes(after_bytes),
        "unchanged": after_bytes == before_bytes,
        "record_count_before": len(before_records),
        "record_count_after": len(after_records),
        "changes": changes,
        "skipped": skipped,
        "warnings": warnings,
        "errors": errors,
    }
    preview["preview_id"] = preview_id(preview)
    return preview, after_bytes


def build_preview(
    root: Path,
    memory_rel: str,
    operations_rel: str,
    extra_evidence: list[str] | None = None,
) -> dict:
    return compute_preview(root, memory_rel, operations_rel, extra_evidence)[0]


def preview_id(preview: dict) -> str:
    body = {key: value for key, value in preview.items() if key != "preview_id"}
    blob = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return "sha256:" + hashlib.sha256(blob.encode("utf-8")).hexdigest()


class MemoryLock:
    """Serialize cooperating applications with an exclusive lock file."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.fd: int | None = None

    def __enter__(self) -> "MemoryLock":
        try:
            self.fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as error:
            raise Refusal(
                f"another application holds {self.path.name}; refusing to apply"
            ) from error
        return self

    def __exit__(self, *_exc) -> None:
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        try:
            os.unlink(self.path)
        except FileNotFoundError:
            pass


def atomic_write(path: Path, data: bytes) -> None:
    """Write via a same-directory temporary file and os.replace.

    The existing file mode is preserved when the target already exists; a new
    file is created with the restrictive mode mkstemp gives it.
    """
    handle, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".grill-tmp-", suffix=".md")
    tmp_path = Path(tmp_name)
    try:
        if path.exists():
            os.fchmod(handle, os.stat(path).st_mode & 0o7777)
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except FileNotFoundError:
            pass
        raise


def run_apply(args: argparse.Namespace) -> dict:
    root = load_root(args.root)
    memory_path = resolve_within(root, args.memory, suffix=".md", allow_missing=True)
    lock_path = memory_path.with_name(memory_path.name + ".lock")
    with MemoryLock(lock_path):
        preview, after_bytes = compute_preview(root, args.memory, args.operations)
        if args.expect_preview != preview["preview_id"]:
            raise Refusal(
                "stale preview: the operations or the memory file changed since the "
                "preview was shown; run 'preview' again and approve the new id"
            )
        if args.expect_digest and args.expect_digest != preview["before_digest"]:
            raise Refusal("stale preview: memory digest does not match")
        if preview["errors"]:
            return {"schema": APPLY_SCHEMA, "applied": 0, "errors": preview["errors"]}
        applied = 0
        if not preview["unchanged"]:
            atomic_write(memory_path, after_bytes)
            applied = len(preview["changes"])
        return {
            "schema": APPLY_SCHEMA,
            "memory_path": args.memory,
            "preview_id": preview["preview_id"],
            "before_digest": preview["before_digest"],
            "after_digest": preview["after_digest"],
            "unchanged": preview["unchanged"],
            "applied": applied,
            "skipped": len(preview["skipped"]),
            "warnings": preview["warnings"],
            "errors": [],
        }


# --------------------------------------------------------------------------
# Input (evidence) validation command
# --------------------------------------------------------------------------


def run_validate_input(args: argparse.Namespace) -> dict:
    root = load_root(args.root)
    index, warnings = load_evidence(root, [args.evidence])
    return {
        "schema": INPUT_REPORT_SCHEMA,
        "evidence_path": args.evidence,
        "items": sorted(index),
        "warnings": warnings,
        "errors": [],
    }


def run_validate(args: argparse.Namespace) -> dict:
    root = load_root(args.root)
    memory_path = resolve_within(root, args.memory, suffix=".md", allow_missing=True)
    before_bytes = memory_path.read_bytes() if memory_path.exists() else b""
    records = parse_memory(before_bytes.decode("utf-8"))
    errors = validate_records(records)
    warnings: list[str] = []
    if args.evidence:
        evidence, evidence_warnings = load_evidence(root, args.evidence)
        warnings += evidence_warnings
        errors += validate_sources(root, records, evidence)
    warnings += structural_warnings(records)
    if args.operations:
        preview = build_preview(root, args.memory, args.operations)
        warnings += preview["warnings"]
        errors += preview["errors"]
    return {
        "schema": PREVIEW_SCHEMA,
        "memory_path": args.memory,
        "before_digest": digest_bytes(before_bytes),
        "record_count": len(records),
        "record_ids": [record.get("id", "") for record in records],
        "warnings": warnings,
        "errors": errors,
    }


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="grill_memory.py",
        description=(
            "Structure helper for the synthetic Grill-me memory prototype. "
            "Structure only: it does not judge truth, usefulness or completeness."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    validate = sub.add_parser("validate", help="validate memory structure")
    validate.add_argument("--root", required=True)
    validate.add_argument("--memory", default=DEFAULT_MEMORY)
    validate.add_argument("--evidence", action="append", default=[])
    validate.add_argument("--operations")

    preview = sub.add_parser("preview", help="show proposed changes")
    preview.add_argument("--root", required=True)
    preview.add_argument("--memory", default=DEFAULT_MEMORY)
    preview.add_argument("--operations", required=True)

    apply_cmd = sub.add_parser("apply", help="apply after approval of one preview")
    apply_cmd.add_argument("--root", required=True)
    apply_cmd.add_argument("--memory", default=DEFAULT_MEMORY)
    apply_cmd.add_argument("--operations", required=True)
    apply_cmd.add_argument("--expect-preview", required=True)
    apply_cmd.add_argument("--expect-digest")

    validate_input = sub.add_parser(
        "validate-input", help="validate one declared evidence document"
    )
    validate_input.add_argument("--root", required=True)
    validate_input.add_argument("--evidence", required=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            report = run_validate(args)
            print(json.dumps(report, indent=2, ensure_ascii=True))
            return EXIT_INVALID if report["errors"] else EXIT_OK
        if args.command == "preview":
            report = build_preview(load_root(args.root), args.memory, args.operations)
            print(json.dumps(report, indent=2, ensure_ascii=True))
            return EXIT_INVALID if report["errors"] else EXIT_OK
        if args.command == "apply":
            report = run_apply(args)
            print(json.dumps(report, indent=2, ensure_ascii=True))
            return EXIT_INVALID if report.get("errors") else EXIT_OK
        if args.command == "validate-input":
            report = run_validate_input(args)
            print(json.dumps(report, indent=2, ensure_ascii=True))
            return EXIT_OK
    except Refusal as refusal:
        print(
            json.dumps(
                {"schema": "grill-refusal/v1", "refused": str(refusal)},
                indent=2,
                ensure_ascii=True,
            )
        )
        return refusal.code
    parser.error(f"unknown command: {args.command}")
    return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
