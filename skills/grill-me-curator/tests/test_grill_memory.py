#!/usr/bin/env python3
"""Targeted tests for the synthetic Grill-me memory helper.

These tests exercise the *helper* only: structure validation, path
containment, preview/approval binding, stale-preview refusal, lock
serialization, atomic writes and idempotency. They do not test LLM
interview behaviour and they do not test OS protection.

Run:
    python3 -B -m unittest discover -s "<skill-root>/tests" -v
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import grill_memory as gm  # pyright: ignore[reportMissingImports]  # noqa: E402

SCRIPT_PATH = SCRIPTS / "grill_memory.py"
MEMORY = "memory/grill-memory.md"


def user_evidence(evidence_id: str = "ev-1", **extra) -> dict:
    item = {
        "id": evidence_id,
        "kind": "user-message",
        "material": "fixtures/session-a.md",
    }
    item.update(extra)
    return item


def add_operation(record: dict, reason: str = "durable reusable answer") -> dict:
    return {"op": "add", "record": record, "reason": reason}


def active_record(**overrides) -> dict:
    record = {
        "answer": "Keep the helper on the Python standard library only.",
        "applicability": "Grill-me synthetic prototype helper",
        "conditions": "",
        "confirmation": "user-confirmed",
        "confirmed_date": "2026-10-11",
        "source": "fixtures/session-a.md#ev-1",
        "state": "active",
    }
    record.update(overrides)
    return record


class Fixture:
    """A bounded disposable synthetic prototype root."""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="grill-synth-")
        self.root = Path(self._tmp.name)
        (self.root / "memory").mkdir()
        (self.root / "fixtures").mkdir()
        self.write(
            "fixtures/session-a.md",
            "# Synthetic session A\n\nSynthetic material only.\n",
        )
        self.write(
            "fixtures/session-b.md",
            "# Synthetic session B\n\nSynthetic material only.\n",
        )
        self.write(
            gm.ROOT_MARKER,
            json.dumps({"schema": gm.ROOT_MARKER_SCHEMA, "synthetic_only": True}),
        )

    def write(self, rel: str, content: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def write_json(self, rel: str, doc: dict) -> Path:
        return self.write(rel, json.dumps(doc, indent=2))

    def evidence_doc(self, items: list[dict], coverage: str = "complete") -> dict:
        return {
            "schema": gm.EVIDENCE_SCHEMA,
            "synthetic_only": True,
            "coverage": coverage,
            "selected_by": "synthetic-test-fixture",
            "items": items,
        }

    def operations_doc(self, operations: list[dict], evidence=("fixtures/evidence.json",)) -> dict:
        return {
            "schema": gm.OPERATIONS_SCHEMA,
            "evidence": list(evidence),
            "operations": operations,
        }

    def resolved_root(self) -> Path:
        return gm.load_root(str(self.root))

    def memory_bytes(self) -> bytes:
        path = self.root / MEMORY
        return path.read_bytes() if path.exists() else b""

    def preview(self, operations_rel: str = "fixtures/ops.json") -> dict:
        return gm.build_preview(self.resolved_root(), MEMORY, operations_rel)

    def apply(self, preview: dict, operations_rel: str = "fixtures/ops.json") -> dict:
        args = gm.build_parser().parse_args(
            [
                "apply",
                "--root",
                str(self.root),
                "--memory",
                MEMORY,
                "--operations",
                operations_rel,
                "--expect-preview",
                preview["preview_id"],
            ]
        )
        return gm.run_apply(args)

    def close(self) -> None:
        self._tmp.cleanup()


class HelperTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.fx = Fixture()
        self.addCleanup(self.fx.close)

    def seed(self, operations: list[dict], items=None, coverage: str = "complete") -> dict:
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc(items or [user_evidence()], coverage),
        )
        self.fx.write_json("fixtures/ops.json", self.fx.operations_doc(operations))
        return self.fx.preview()

    def active_record(self, **overrides) -> dict:
        return active_record(**overrides)


class TestStructureValidation(HelperTestCase):
    def test_valid_record_has_no_errors(self) -> None:
        preview = self.seed([add_operation(self.active_record())])
        self.assertEqual(preview["errors"], [])
        self.assertEqual([c["effect"] for c in preview["changes"]], ["add"])

    def test_bad_id_and_duplicate_id(self) -> None:
        base = self.active_record()
        errors = gm.validate_records(
            [
                {"id": "GM-1", **base},
                {"id": "GM-0001", **base},
                {"id": "GM-0001", **base},
            ]
        )
        self.assertTrue(any("must match GM-NNNN" in error for error in errors))
        self.assertTrue(any("duplicate record id" in error for error in errors))

    def test_missing_required_field_and_unknown_field(self) -> None:
        record = self.active_record()
        del record["applicability"]
        record["extra_field"] = "x"
        errors = gm.validate_records([{"id": "GM-0001", **record}])
        self.assertTrue(any("missing required field 'applicability'" in e for e in errors))
        self.assertTrue(any("unknown field 'extra_field'" in e for e in errors))

    def test_user_confirmed_requires_date(self) -> None:
        record = self.active_record(confirmed_date="")
        errors = gm.validate_records([{"id": "GM-0001", **record}])
        self.assertTrue(any("requires confirmed_date" in e for e in errors))

    def test_date_on_unconfirmed_record_is_rejected(self) -> None:
        record = self.active_record(
            confirmation="assistant-reported", state="needs-confirmation",
            confirmed_date="2026-10-11",
        )
        errors = gm.validate_records([{"id": "GM-0001", **record}])
        self.assertTrue(any("only valid for user-confirmed" in e for e in errors))

    def test_unconfirmed_record_cannot_be_active(self) -> None:
        record = self.active_record(confirmation="unconfirmed", state="active")
        errors = gm.validate_records([{"id": "GM-0001", **record}])
        self.assertTrue(any("cannot be 'active'" in e for e in errors))

    def test_superseded_requires_target(self) -> None:
        record = self.active_record(state="superseded")
        errors = gm.validate_records([{"id": "GM-0001", **record}])
        self.assertTrue(any("requires superseded_by" in e for e in errors))

    def test_unknown_superseded_by_is_rejected(self) -> None:
        record = self.active_record(state="superseded", superseded_by="GM-9999")
        errors = gm.validate_records([{"id": "GM-0001", **record}])
        self.assertTrue(any("superseded_by unknown record" in e for e in errors))

    def test_bad_state_value(self) -> None:
        record = self.active_record(state="current")
        errors = gm.validate_records([{"id": "GM-0001", **record}])
        self.assertTrue(any("state must be one of" in e for e in errors))


class TestMemoryRoundTrip(HelperTestCase):
    def test_serialize_parse_round_trip(self) -> None:
        records = [{"id": "GM-0001", **self.active_record()}]
        parsed = gm.parse_memory(gm.serialize_memory(records))
        self.assertEqual(gm.validate_records(parsed), [])
        self.assertEqual(parsed[0]["answer"], records[0]["answer"])
        self.assertEqual(parsed[0]["conditions"], "")

    def test_unrecognized_line_inside_record_is_an_error(self) -> None:
        text = gm.serialize_memory([{"id": "GM-0001", **self.active_record()}])
        text = text.replace("- state: active", "- state: active\nstray text")
        self.assertTrue(
            any("unrecognized line" in e for e in gm.validate_records(gm.parse_memory(text)))
        )


class TestCuratorScenarios(HelperTestCase):
    def test_useful_single_mention_is_accepted_without_repetition(self) -> None:
        preview = self.seed([add_operation(self.active_record())])
        self.assertEqual(preview["errors"], [])
        self.assertEqual(preview["record_count_after"], 1)
        self.assertEqual(self.fx.apply(preview)["applied"], 1)

    def test_transient_repetition_stays_needs_confirmation(self) -> None:
        record = self.active_record(
            answer="The current prototype review is still in progress.",
            confirmation="assistant-reported",
            confirmed_date="",
            state="needs-confirmation",
            source="fixtures/session-a.md#ev-2",
        )
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc(
                [user_evidence(), {"id": "ev-2", "kind": "assistant-message",
                                   "material": "fixtures/session-a.md"}]
            ),
        )
        self.fx.write_json("fixtures/ops.json", self.fx.operations_doc([add_operation(record)]))
        preview = self.fx.preview()
        self.assertEqual(preview["errors"], [])
        self.assertTrue(any("needs_confirmation" in w for w in preview["warnings"]))
        self.assertFalse(any("partial_answer" in w for w in preview["warnings"]))

    def test_assistant_evidence_cannot_confirm_a_record(self) -> None:
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc(
                [{"id": "ev-9", "kind": "assistant-message", "material": "fixtures/session-a.md"}]
            ),
        )
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc(
                [add_operation(self.active_record(source="fixtures/session-a.md#ev-9"))]
            ),
        )
        preview = self.fx.preview()
        self.assertTrue(
            any("user-confirmed requires user-message evidence" in e for e in preview["errors"])
        )

    def test_confirm_operation_promotes_only_with_user_evidence(self) -> None:
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc(
                [user_evidence(), {"id": "ev-2", "kind": "assistant-message",
                                   "material": "fixtures/session-a.md"}]
            ),
        )
        bootstrap = self.fx.operations_doc(
            [add_operation(self.active_record(
                confirmation="assistant-reported", confirmed_date="",
                state="needs-confirmation", source="fixtures/session-a.md#ev-2"))]
        )
        self.fx.write_json("fixtures/ops.json", bootstrap)
        self.fx.apply(self.fx.preview())

        confirm = {
            "op": "confirm",
            "id": "GM-0001",
            "confirmed_date": "2026-10-11",
            "source": "fixtures/session-a.md#ev-1",
            "reason": "user stated the constraint explicitly",
        }
        self.fx.write_json("fixtures/ops.json", self.fx.operations_doc([confirm]))
        preview = self.fx.preview()
        self.assertEqual(preview["errors"], [])
        self.assertEqual([c["effect"] for c in preview["changes"]], ["confirm"])
        change = preview["changes"][0]
        self.assertEqual(change["before"]["confirmation"], "assistant-reported")
        self.assertEqual(change["after"]["confirmation"], "user-confirmed")
        self.assertEqual(change["after"]["state"], "active")
        self.fx.apply(preview)
        self.assertIn("- confirmation: user-confirmed", self.fx.memory_bytes().decode())
        self.assertIn("- state: active", self.fx.memory_bytes().decode())

    def test_confirm_with_assistant_evidence_is_rejected(self) -> None:
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc(
                [user_evidence(), {"id": "ev-2", "kind": "assistant-message",
                                   "material": "fixtures/session-a.md"}]
            ),
        )
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([add_operation(self.active_record(
                confirmation="assistant-reported", confirmed_date="",
                state="needs-confirmation", source="fixtures/session-a.md#ev-2"))]),
        )
        self.fx.apply(self.fx.preview())
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([{
                "op": "confirm", "id": "GM-0001", "confirmed_date": "2026-10-11",
                "source": "fixtures/session-a.md#ev-2", "reason": "assistant restatement",
            }]),
        )
        preview = self.fx.preview()
        self.assertTrue(
            any("user-confirmed requires user-message evidence" in e for e in preview["errors"])
        )

    def test_partial_answer_records_gap_as_warning(self) -> None:
        record = self.active_record(gap="retry budget is not decided yet")
        preview = self.seed([add_operation(record)])
        self.assertEqual(preview["errors"], [])
        self.assertTrue(any("partial_answer" in w for w in preview["warnings"]))

    def test_conflicting_active_applicability_is_flagged(self) -> None:
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc(
                [user_evidence(), {"id": "ev-2", "kind": "user-message",
                                   "material": "fixtures/session-b.md"}]
            ),
        )
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([
                add_operation(self.active_record()),
                add_operation(self.active_record(
                    answer="Use a third-party framework for the helper.",
                    source="fixtures/session-b.md#ev-2", id="GM-0002")),
            ]),
        )
        preview = self.fx.preview()
        self.assertEqual(preview["errors"], [])
        self.assertTrue(any("duplicate_applicability" in w for w in preview["warnings"]))

    def test_shared_ancestor_counts_once(self) -> None:
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc([
                user_evidence("ev-1", shared_ancestor="synthetic-fork-a"),
                {"id": "ev-2", "kind": "user-message", "material": "fixtures/session-b.md",
                 "shared_ancestor": "synthetic-fork-a"},
            ]),
        )
        self.fx.write_json("fixtures/ops.json", self.fx.operations_doc([]))
        index, warnings = gm.load_evidence(self.fx.resolved_root(), ["fixtures/evidence.json"])
        self.assertEqual(sorted(index), ["ev-1", "ev-2"])
        self.assertTrue(any("count once" in w for w in warnings))

    def test_unknown_ancestry_does_not_establish_repetition(self) -> None:
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc([user_evidence("ev-1", ancestry="unknown")]),
        )
        _, warnings = gm.load_evidence(self.fx.resolved_root(), ["fixtures/evidence.json"])
        self.assertTrue(any("unknown_ancestry" in w for w in warnings))

    def test_partial_coverage_is_reported(self) -> None:
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc([user_evidence()], coverage="partial"),
        )
        self.fx.write_json("fixtures/ops.json", self.fx.operations_doc([]))
        preview = self.fx.preview()
        self.assertTrue(any("coverage_partial" in w for w in preview["warnings"]))

    def test_unknown_evidence_anchor_is_rejected(self) -> None:
        self.fx.write_json("fixtures/evidence.json", self.fx.evidence_doc([user_evidence()]))
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([add_operation(self.active_record(
                source="fixtures/session-a.md#ev-404"))]),
        )
        preview = self.fx.preview()
        self.assertTrue(any("is not declared evidence" in e for e in preview["errors"]))


class TestOperations(HelperTestCase):
    def test_update_keeps_the_stable_id(self) -> None:
        self.seed([add_operation(self.active_record())])
        self.fx.apply(self.fx.preview())
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([{
                "op": "update", "id": "GM-0001",
                "set": {"answer": "Keep the helper on the Python standard library only, no exceptions."},
                "reason": "clarified wording",
            }]),
        )
        preview = self.fx.preview()
        self.assertEqual(preview["errors"], [])
        self.assertEqual(preview["changes"][0]["fields"], ["answer"])
        self.fx.apply(preview)
        text = self.fx.memory_bytes().decode()
        self.assertIn("## GM-0001", text)
        self.assertNotIn("## GM-0002", text)

    def test_preview_shows_old_and_new_values(self) -> None:
        self.seed([add_operation(self.active_record())])
        self.fx.apply(self.fx.preview())
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([{
                "op": "update", "id": "GM-0001",
                "set": {"answer": "New wording for the same constraint."},
                "reason": "clarified wording",
            }]),
        )
        change = self.fx.preview()["changes"][0]
        self.assertEqual(change["before"]["answer"], active_record()["answer"])
        self.assertEqual(change["after"]["answer"], "New wording for the same constraint.")
        self.assertEqual(sorted(change["before"]), ["answer"])
        self.assertEqual(sorted(change["after"]), ["answer"])

    def test_replace_supersedes_the_old_record(self) -> None:
        self.seed([add_operation(self.active_record())])
        self.fx.apply(self.fx.preview())
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc([
                user_evidence(),
                {"id": "ev-2", "kind": "user-message", "material": "fixtures/session-b.md"},
            ]),
        )
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([{
                "op": "replace", "id": "GM-0001",
                "record": self.active_record(
                    answer="Allow one pinned third-party dependency for the helper.",
                    source="fixtures/session-b.md#ev-2", id="GM-0002"),
                "reason": "user changed the constraint",
            }]),
        )
        preview = self.fx.preview()
        self.assertEqual(preview["errors"], [])
        self.fx.apply(preview)
        text = self.fx.memory_bytes().decode()
        self.assertIn("- state: superseded", text)
        self.assertIn("- superseded_by: GM-0002", text)
        self.assertIn("- supersedes: GM-0001", text)

    def test_add_with_existing_id_and_different_content_is_refused(self) -> None:
        self.seed([add_operation(self.active_record())])
        self.fx.apply(self.fx.preview())
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([add_operation(self.active_record(answer="Something else.", id="GM-0001"))]),
        )
        with self.assertRaises(gm.Refusal):
            self.fx.preview()

    def test_update_cannot_change_confirmation(self) -> None:
        self.seed([add_operation(self.active_record())])
        self.fx.apply(self.fx.preview())
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([{
                "op": "update", "id": "GM-0001",
                "set": {"confirmation": "assistant-reported"}, "reason": "downgrade",
            }]),
        )
        with self.assertRaises(gm.Refusal):
            self.fx.preview()

    def test_operation_requires_a_reason(self) -> None:
        self.fx.write_json("fixtures/evidence.json", self.fx.evidence_doc([user_evidence()]))
        self.fx.write_json(
            "fixtures/ops.json",
            {"schema": gm.OPERATIONS_SCHEMA, "evidence": ["fixtures/evidence.json"],
             "operations": [{"op": "add", "record": self.active_record()}]},
        )
        with self.assertRaises(gm.Refusal):
            self.fx.preview()


class TestIdempotency(HelperTestCase):
    def test_repeated_unchanged_input_adds_no_duplicate(self) -> None:
        preview = self.seed([
            add_operation(self.active_record()),
            add_operation(self.active_record(
                answer="The curator runs only on manual request.",
                confirmation="assistant-reported", confirmed_date="",
                state="needs-confirmation", source="fixtures/session-a.md#ev-1", id="GM-0002")),
        ])
        first = self.fx.apply(preview)
        self.assertEqual(first["applied"], 2)
        after_first = self.fx.memory_bytes()

        second_preview = self.fx.preview()
        self.assertTrue(second_preview["unchanged"])
        self.assertEqual(len(second_preview["skipped"]), 2)
        second = self.fx.apply(second_preview)
        self.assertEqual(second["applied"], 0)
        self.assertTrue(second["unchanged"])
        self.assertEqual(self.fx.memory_bytes(), after_first)

    def test_identical_update_is_a_no_change(self) -> None:
        self.seed([add_operation(self.active_record())])
        self.fx.apply(self.fx.preview())
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([{
                "op": "update", "id": "GM-0001",
                "set": {"answer": self.active_record()["answer"]}, "reason": "same text",
            }]),
        )
        preview = self.fx.preview()
        self.assertTrue(preview["unchanged"])
        self.assertEqual(preview["skipped"][0]["reason"], "no_change")


class TestPreviewApproval(HelperTestCase):
    def test_apply_requires_the_matching_preview_id(self) -> None:
        preview = self.seed([add_operation(self.active_record())])
        args = gm.build_parser().parse_args(
            ["apply", "--root", str(self.fx.root), "--memory", MEMORY,
             "--operations", "fixtures/ops.json", "--expect-preview", "sha256:deadbeef"]
        )
        with self.assertRaises(gm.Refusal):
            gm.run_apply(args)
        self.assertEqual(self.fx.memory_bytes(), b"")

    def test_stale_preview_is_refused_after_the_file_changes(self) -> None:
        preview = self.seed([add_operation(self.active_record())])
        self.fx.apply(preview)
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([add_operation(self.active_record(
                answer="A second durable answer.", source="fixtures/session-a.md#ev-1",
                id="GM-0002"))]),
        )
        second_preview = self.fx.preview()
        manual_records = gm.parse_memory(self.fx.memory_bytes().decode("utf-8"))
        manual_records.append(
            {
                "id": "GM-0003",
                **active_record(
                    answer="Manually added outside an application operation.",
                    applicability="Manual scope",
                    source="fixtures/session-a.md#ev-1",
                ),
            }
        )
        self.fx.write(MEMORY, gm.serialize_memory(manual_records))
        before_manual = self.fx.memory_bytes()
        args = gm.build_parser().parse_args(
            ["apply", "--root", str(self.fx.root), "--memory", MEMORY,
             "--operations", "fixtures/ops.json",
             "--expect-preview", second_preview["preview_id"]]
        )
        with self.assertRaises(gm.Refusal) as caught:
            gm.run_apply(args)
        self.assertIn("stale preview", str(caught.exception))
        self.assertEqual(self.fx.memory_bytes(), before_manual)

    def test_apply_refuses_while_another_application_holds_the_lock(self) -> None:
        preview = self.seed([add_operation(self.active_record())])
        lock = self.fx.root / (MEMORY + ".lock")
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text("held", encoding="utf-8")
        args = gm.build_parser().parse_args(
            ["apply", "--root", str(self.fx.root), "--memory", MEMORY,
             "--operations", "fixtures/ops.json", "--expect-preview", preview["preview_id"]]
        )
        with self.assertRaises(gm.Refusal) as caught:
            gm.run_apply(args)
        self.assertIn("another application", str(caught.exception))
        self.assertEqual(self.fx.memory_bytes(), b"")
        lock.unlink()

    def test_apply_leaves_no_temporary_files(self) -> None:
        preview = self.seed([add_operation(self.active_record())])
        self.fx.apply(preview)
        leftovers = sorted(p.name for p in (self.fx.root / "memory").iterdir())
        self.assertEqual(leftovers, ["grill-memory.md"])

    def test_validate_reports_errors_without_writing(self) -> None:
        self.fx.write(MEMORY, "# Grill-me memory\n\n## GM-1\n\n- answer: x\n")
        args = gm.build_parser().parse_args(
            ["validate", "--root", str(self.fx.root), "--memory", MEMORY]
        )
        report = gm.run_validate(args)
        self.assertTrue(report["errors"])
        self.assertEqual(self.fx.memory_bytes().decode().count("GM-1"), 1)


class TestPathContainment(HelperTestCase):
    def test_absolute_memory_path_is_refused(self) -> None:
        with self.assertRaises(gm.Refusal):
            gm.build_preview(self.fx.resolved_root(), "/etc/passwd", "fixtures/ops.json")

    def test_traversal_is_refused(self) -> None:
        with self.assertRaises(gm.Refusal):
            gm.build_preview(self.fx.resolved_root(), "../outside.md", "fixtures/ops.json")

    def test_hidden_segment_is_refused(self) -> None:
        with self.assertRaises(gm.Refusal):
            gm.build_preview(self.fx.resolved_root(), ".obsidian/memory.md", "fixtures/ops.json")

    def test_non_markdown_memory_is_refused(self) -> None:
        self.fx.write("memory/notes.txt", "text")
        with self.assertRaises(gm.Refusal):
            gm.build_preview(self.fx.resolved_root(), "memory/notes.txt", "fixtures/ops.json")

    def test_symlinked_memory_is_refused(self) -> None:
        target = self.fx.write("fixtures/real-memory.md", "# real\n")
        os.symlink(target, self.fx.root / "memory" / "link.md")
        with self.assertRaises(gm.Refusal):
            gm.build_preview(self.fx.resolved_root(), "memory/link.md", "fixtures/ops.json")

    def test_symlinked_root_is_refused(self) -> None:
        link = Path(tempfile.mkdtemp(prefix="grill-link-")) / "root"
        os.symlink(self.fx.root, link)
        with self.assertRaises(gm.Refusal):
            gm.load_root(str(link))

    def test_root_without_marker_is_refused(self) -> None:
        plain = Path(tempfile.mkdtemp(prefix="grill-plain-"))
        self.addCleanup(plain.rmdir)
        with self.assertRaises(gm.Refusal):
            gm.load_root(str(plain))

    def test_root_marker_without_synthetic_declaration_is_refused(self) -> None:
        plain = Path(tempfile.mkdtemp(prefix="grill-plain-"))
        (plain / gm.ROOT_MARKER).write_text(
            json.dumps({"schema": gm.ROOT_MARKER_SCHEMA, "synthetic_only": False}),
            encoding="utf-8",
        )
        with self.assertRaises(gm.Refusal):
            gm.load_root(str(plain))

    def test_source_outside_the_root_is_rejected(self) -> None:
        outside = Path(tempfile.mkdtemp(prefix="grill-outside-"))
        self.addCleanup(shutil.rmtree, outside, True)
        (outside / "session.md").write_text("# outside\n", encoding="utf-8")
        record = self.active_record(source="../outside/session.md")
        preview = self.seed([add_operation(record)])
        self.assertTrue(any("not declared synthetic data" in e for e in preview["errors"]))

    def test_operations_outside_the_root_are_refused(self) -> None:
        outside = Path(tempfile.mkdtemp(prefix="grill-outside-"))
        self.addCleanup(shutil.rmtree, outside, True)
        (outside / "ops.json").write_text(
            json.dumps(self.fx.operations_doc([])), encoding="utf-8"
        )
        with self.assertRaises(gm.Refusal):
            gm.build_preview(self.fx.resolved_root(), MEMORY, str(outside / "ops.json"))

    def test_evidence_material_outside_the_root_is_refused(self) -> None:
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc([user_evidence(material="../../../etc/hosts")]),
        )
        with self.assertRaises(gm.Refusal):
            gm.load_evidence(self.fx.resolved_root(), ["fixtures/evidence.json"])


class TestSerializationIntegrity(HelperTestCase):
    """F1: every accepted representation must round-trip, or be rejected."""

    def test_multiline_answer_is_rejected_before_write(self) -> None:
        preview = self.seed([add_operation(self.active_record())])
        self.fx.apply(preview)
        before = self.fx.memory_bytes()

        # The dangerous representation: a line break inside a value truncates the
        # value on the next read, and a line that looks like a heading injects a
        # whole extra record.
        truncated = gm.parse_memory(
            gm.serialize_memory(
                [{"id": "GM-0002", **{**self.active_record(), "answer": "Legit line\n- state: revoked"}}]
            )
        )
        self.assertEqual(truncated[0]["answer"], "Legit line")
        injected = gm.parse_memory(
            gm.serialize_memory(
                [{"id": "GM-0002", **{**self.active_record(), "answer": "Legit line\n## GM-9999"}}]
            )
        )
        self.assertEqual([record["id"] for record in injected], ["GM-0002", "GM-9999"])

        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([
                add_operation(self.active_record(answer="Legit line\n- state: revoked", id="GM-0002")),
            ]),
        )
        bad = self.fx.preview()
        self.assertTrue(any("must be single-line" in e for e in bad["errors"]))
        report = self.fx.apply(bad)
        self.assertEqual(report["applied"], 0)
        self.assertTrue(report["errors"])
        self.assertEqual(self.fx.memory_bytes(), before)

    def test_reserved_none_value_is_rejected_before_write(self) -> None:
        preview = self.seed([add_operation(self.active_record())])
        self.fx.apply(preview)
        before = self.fx.memory_bytes()
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([
                add_operation(self.active_record(answer="none", id="GM-0002")),
            ]),
        )
        bad = self.fx.preview()
        self.assertTrue(any("reserved literal 'none'" in e for e in bad["errors"]))
        report = self.fx.apply(bad)
        self.assertEqual(report["applied"], 0)
        self.assertTrue(report["errors"])
        self.assertEqual(self.fx.memory_bytes(), before)

    def test_reserved_none_in_optional_field_is_rejected(self) -> None:
        preview = self.seed([add_operation(self.active_record(gap="none"))])
        self.assertTrue(any("reserved literal 'none'" in e for e in preview["errors"]))
        self.assertEqual(self.fx.memory_bytes(), b"")

    def test_padded_value_is_rejected_instead_of_silently_trimmed(self) -> None:
        preview = self.seed([add_operation(self.active_record(answer="  padded answer  "))])
        self.assertTrue(any("leading or trailing whitespace" in e for e in preview["errors"]))
        self.assertEqual(self.fx.memory_bytes(), b"")

    def test_the_word_none_inside_a_sentence_is_accepted(self) -> None:
        preview = self.seed([
            add_operation(self.active_record(answer="Keep none of the optional extras."))
        ])
        self.assertEqual(preview["errors"], [])
        self.assertEqual(self.fx.apply(preview)["applied"], 1)
        # The written file must read back exactly as validated.
        self.assertEqual(gm.validate_records(gm.parse_memory(self.fx.memory_bytes().decode())), [])

    def test_list_item_with_comma_is_rejected(self) -> None:
        errors = gm.validate_records([
            {"id": "GM-0001", **self.active_record(supersedes=["GM-0002,GM-0003"])}
        ])
        self.assertTrue(any("must not contain ','" in e for e in errors))

    def test_round_trip_check_is_part_of_validation(self) -> None:
        record = {"id": "GM-0001", **self.active_record()}
        self.assertEqual(gm.round_trip_errors([record]), [])
        self.assertTrue(gm.round_trip_errors([{"id": "GM-0001", **self.active_record(answer="a\nb")}]))


class TestTerminalStates(HelperTestCase):
    """F2: unconfirmed records may be withdrawn or replaced without promotion."""

    def seed_unconfirmed(self) -> None:
        self.fx.write_json(
            "fixtures/evidence.json",
            self.fx.evidence_doc([
                user_evidence(),
                {"id": "ev-2", "kind": "assistant-message", "material": "fixtures/session-a.md"},
                {"id": "ev-7", "kind": "user-message", "material": "fixtures/session-b.md"},
            ]),
        )
        record = self.active_record(
            answer="The curator runs only on manual request.",
            applicability="Grill-me curator invocation",
            confirmation="assistant-reported",
            confirmed_date="",
            state="needs-confirmation",
            source="fixtures/session-a.md#ev-2",
        )
        self.fx.write_json("fixtures/ops.json", self.fx.operations_doc([add_operation(record)]))
        self.fx.apply(self.fx.preview())

    def test_assistant_reported_record_can_be_revoked(self) -> None:
        self.seed_unconfirmed()
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([{
                "op": "set_state", "id": "GM-0001", "state": "revoked",
                "reason": "withdrawn before it was ever confirmed",
            }]),
        )
        preview = self.fx.preview()
        self.assertEqual(preview["errors"], [])
        self.assertEqual([c["effect"] for c in preview["changes"]], ["set_state"])
        self.fx.apply(preview)
        text = self.fx.memory_bytes().decode()
        self.assertIn("- state: revoked", text)
        self.assertIn("- confirmation: assistant-reported", text)
        self.assertIn("- confirmed_date: none", text)
        self.assertIn("- source: fixtures/session-a.md#ev-2", text)
        self.assertEqual(gm.validate_records(gm.parse_memory(text)), [])

    def test_assistant_reported_record_can_be_replaced(self) -> None:
        self.seed_unconfirmed()
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([{
                "op": "replace", "id": "GM-0001",
                "record": self.active_record(
                    answer="The curator runs only on manual request.",
                    applicability="Grill-me curator invocation",
                    source="fixtures/session-b.md#ev-7",
                    id="GM-0002",
                ),
                "reason": "the synthetic user stated it directly",
            }]),
        )
        preview = self.fx.preview()
        self.assertEqual(preview["errors"], [])
        self.fx.apply(preview)
        text = self.fx.memory_bytes().decode()
        self.assertIn("- state: superseded", text)
        self.assertIn("- superseded_by: GM-0002", text)
        self.assertIn("- confirmation: assistant-reported", text)
        self.assertIn("- source: fixtures/session-a.md#ev-2", text)
        self.assertIn("- supersedes: GM-0001", text)
        self.assertEqual(gm.validate_records(gm.parse_memory(text)), [])

    def test_invalid_promotion_of_unconfirmed_record_is_still_refused(self) -> None:
        self.seed_unconfirmed()
        before = self.fx.memory_bytes()
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([{
                "op": "set_state", "id": "GM-0001", "state": "active",
                "reason": "attempt to activate without user evidence",
            }]),
        )
        preview = self.fx.preview()
        self.assertTrue(any("cannot be 'active'" in e for e in preview["errors"]))
        report = self.fx.apply(preview)
        self.assertEqual(report["applied"], 0)
        self.assertEqual(self.fx.memory_bytes(), before)

    def test_revoked_record_still_needs_no_confirmed_date(self) -> None:
        record = self.active_record(
            confirmation="unconfirmed", confirmed_date="", state="revoked"
        )
        self.assertEqual(gm.validate_records([{"id": "GM-0001", **record}]), [])


class TestConfirmNoOpDetection(HelperTestCase):
    """F3: confirm compares the whole resulting record, not just the anchor."""

    def prepare(self, *, state: str, date: str) -> None:
        preview = self.seed([
            add_operation(self.active_record(state=state, confirmed_date=date))
        ])
        self.fx.apply(preview)

    def confirm_preview(self, *, date: str) -> dict:
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([{
                "op": "confirm", "id": "GM-0001", "confirmed_date": date,
                "source": "fixtures/session-a.md#ev-1", "reason": "re-confirmation",
            }]),
        )
        return self.fx.preview()

    def test_date_only_change_is_applied(self) -> None:
        self.prepare(state="active", date="2026-10-11")
        preview = self.confirm_preview(date="2026-10-12")
        self.assertEqual(preview["errors"], [])
        self.assertEqual([c["effect"] for c in preview["changes"]], ["confirm"])
        self.assertEqual(preview["changes"][0]["before"]["confirmed_date"], "2026-10-11")
        self.assertEqual(preview["changes"][0]["after"]["confirmed_date"], "2026-10-12")
        self.assertEqual(self.fx.apply(preview)["applied"], 1)
        self.assertIn("- confirmed_date: 2026-10-12", self.fx.memory_bytes().decode())

    def test_state_only_change_is_applied(self) -> None:
        self.prepare(state="needs-confirmation", date="2026-10-11")
        preview = self.confirm_preview(date="2026-10-11")
        self.assertEqual(preview["errors"], [])
        self.assertEqual([c["effect"] for c in preview["changes"]], ["confirm"])
        self.fx.apply(preview)
        text = self.fx.memory_bytes().decode()
        self.assertIn("- state: active", text)
        self.assertIn("- confirmed_date: 2026-10-11", text)

    def test_combined_date_and_state_change_is_applied(self) -> None:
        self.prepare(state="needs-confirmation", date="2026-10-11")
        preview = self.confirm_preview(date="2026-10-12")
        self.assertEqual([c["effect"] for c in preview["changes"]], ["confirm"])
        self.fx.apply(preview)
        text = self.fx.memory_bytes().decode()
        self.assertIn("- state: active", text)
        self.assertIn("- confirmed_date: 2026-10-12", text)

    def test_identical_repeated_confirmation_is_a_no_change(self) -> None:
        self.prepare(state="active", date="2026-10-11")
        preview = self.confirm_preview(date="2026-10-11")
        self.assertEqual(preview["changes"], [])
        self.assertEqual(preview["skipped"][0]["reason"], "no_change")
        self.assertTrue(preview["unchanged"])
        before = self.fx.memory_bytes()
        self.assertEqual(self.fx.apply(preview)["applied"], 0)
        self.assertEqual(self.fx.memory_bytes(), before)


class TestCli(unittest.TestCase):
    """The CLI is exercised through a subprocess so exit codes stay observable."""

    def setUp(self) -> None:
        self.fx = Fixture()
        self.addCleanup(self.fx.close)

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT_PATH), *args],
            capture_output=True, text=True, env=env, cwd=str(self.fx.root),
        )

    def test_preview_then_apply_exit_zero(self) -> None:
        self.fx.write_json("fixtures/evidence.json", self.fx.evidence_doc([user_evidence()]))
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([add_operation(active_record())]),
        )
        preview = self.run_cli("preview", "--root", str(self.fx.root), "--memory", MEMORY,
                               "--operations", "fixtures/ops.json")
        self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
        preview_id = json.loads(preview.stdout)["preview_id"]
        applied = self.run_cli("apply", "--root", str(self.fx.root), "--memory", MEMORY,
                               "--operations", "fixtures/ops.json",
                               "--expect-preview", preview_id)
        self.assertEqual(applied.returncode, 0, applied.stdout + applied.stderr)
        self.assertEqual(json.loads(applied.stdout)["applied"], 1)

    def test_stale_preview_exits_three(self) -> None:
        self.fx.write_json("fixtures/evidence.json", self.fx.evidence_doc([user_evidence()]))
        self.fx.write_json(
            "fixtures/ops.json",
            self.fx.operations_doc([add_operation(active_record())]),
        )
        stale = self.run_cli("apply", "--root", str(self.fx.root), "--memory", MEMORY,
                             "--operations", "fixtures/ops.json",
                             "--expect-preview", "sha256:0000")
        self.assertEqual(stale.returncode, 3, stale.stdout + stale.stderr)
        self.assertIn("stale preview", stale.stdout)

    def test_invalid_memory_exits_one(self) -> None:
        self.fx.write(MEMORY, "# memory\n\n## GM-0001\n\n- answer: only an answer\n")
        result = self.run_cli("validate", "--root", str(self.fx.root), "--memory", MEMORY)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)["errors"])

    def test_unsafe_path_exits_three(self) -> None:
        result = self.run_cli("validate", "--root", str(self.fx.root), "--memory", "../x.md")
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)

    def test_validate_input_exits_zero(self) -> None:
        self.fx.write_json("fixtures/evidence.json", self.fx.evidence_doc([user_evidence()]))
        result = self.run_cli("validate-input", "--root", str(self.fx.root),
                              "--evidence", "fixtures/evidence.json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["items"], ["ev-1"])


if __name__ == "__main__":
    unittest.main()
