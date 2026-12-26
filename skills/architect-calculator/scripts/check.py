#!/usr/bin/env python3
"""Evaluate every formula; optionally compare frozen column widths."""

import json
import sys
from pathlib import Path

from formula_engine import Engine, FormulaError


def main():
    if len(sys.argv) not in (2, 3):
        print("Usage: check.py WORKBOOK.xlsx [widths.json]", file=sys.stderr)
        return 2
    try:
        engine = Engine(sys.argv[1])
        for coord in engine.formulas:
            print(f"{coord} = {engine.cell(coord)!r}")
        widths = {
            k: round(v.width, 2)
            for k, v in engine.sheet.column_dimensions.items()
            if v.width
        }
        if len(sys.argv) == 3 and widths != json.loads(Path(sys.argv[2]).read_text()):
            raise FormulaError("column widths differ from frozen values")
        print(
            f"OK: {len(engine.formulas)} formula cells evaluated, no errors; widths: {widths}"
        )
        return 0
    except (FormulaError, OSError, ValueError) as exc:
        print(f"WORKBOOK HAS ERRORS: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
