#!/usr/bin/env python3
"""Print evaluated formula dependency trees; default to unreferenced finals."""

import sys

from formula_engine import Engine, FormulaError, coordinates
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string


def main():
    if len(sys.argv) < 2:
        print("Usage: unwind.py WORKBOOK.xlsx [CELL ...]", file=sys.stderr)
        return 2
    try:
        engine = Engine(sys.argv[1])
        for ref in engine.formulas:
            engine.cell(ref)
        referenced = set().union(*engine.refs.values()) if engine.refs else set()
        targets = sys.argv[2:] or [
            ref for ref in engine.formulas if ref not in referenced
        ]
        if engine.formulas and not targets:
            raise FormulaError("no final cells; possible cycle")

        def tree(ref, depth=0, seen=None):
            engine.tick()
            if depth > 64:
                raise FormulaError("trace depth limit exceeded")
            seen = set() if seen is None else seen
            if ref in seen:
                raise FormulaError(f"cycle at {ref}")
            value = engine.cell(ref)
            column, row = coordinate_from_string(ref)
            cell = engine.sheet.cell(row, column_index_from_string(column))
            label = engine.sheet.cell(row, 1).value
            label = (
                label if isinstance(label, str) and not label.startswith("=") else ""
            )
            print(
                f"{'  ' * depth}{ref} [{label}] = {value!r} {cell.value if ref in engine.formulas else ''}"
            )
            for child in sorted(engine.refs.get(ref, ())):
                tree(child, depth + 1, seen | {ref})

        for target in targets:
            refs = coordinates(target.upper())
            if len(refs) != 1:
                raise FormulaError("target must be one cell")
            tree(refs[0])
        return 0
    except (FormulaError, OSError, ValueError) as exc:
        print(f"WORKBOOK HAS ERRORS: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
