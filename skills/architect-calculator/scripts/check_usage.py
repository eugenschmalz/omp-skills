#!/usr/bin/env python3
"""Report unreferenced numeric input cells; --allow marks passive inputs."""

import argparse
import sys

from formula_engine import Engine, FormulaError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook")
    parser.add_argument("--allow", action="append", default=[])
    args = parser.parse_args()
    try:
        engine = Engine(args.workbook)
        for ref in engine.formulas:
            engine.cell(ref)
        used = set().union(*engine.refs.values()) if engine.refs else set()
        allowed = {ref.replace("$", "").upper() for ref in args.allow}
        unused = []
        for row in engine.sheet.iter_rows():
            for cell in row:
                if (
                    isinstance(cell.value, (int, float))
                    and cell.coordinate not in used | allowed
                ):
                    unused.append(cell.coordinate)
        if unused:
            print("UNUSED NUMERIC VARIABLE CELLS: " + ", ".join(unused))
            return 1
        print(
            f"OK: all numeric cells participate in formulas ({len(engine.formulas)} formulas scanned)"
        )
        return 0
    except (FormulaError, OSError, ValueError) as exc:
        print(f"WORKBOOK HAS ERRORS: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
