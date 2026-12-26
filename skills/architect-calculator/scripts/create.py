#!/usr/bin/env python3
"""Create an unfilled calculator skeleton without overwriting an existing file."""

import argparse
import sys

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    parser.add_argument(
        "--force", action="store_true", help="explicitly replace the output"
    )
    args = parser.parse_args()
    workbook = Workbook()
    sheet = workbook.active
    if sheet is None:
        raise ValueError("workbook has no active sheet")
    sheet.title = "Calculator"
    sheet["A1"] = "Locked constant name"
    sheet["B1"] = "Value (fill from locked constants)"
    sheet["A2"] = "Input name"
    sheet["B2"] = None
    for cell in sheet[1]:
        cell.fill = PatternFill("solid", fgColor="305080")
        cell.font = Font(bold=True, color="FFFFFF")
    sheet.column_dimensions["A"].width = 28
    sheet.column_dimensions["B"].width = 38
    try:
        with open(args.output, "wb" if args.force else "xb") as output:
            workbook.save(output)
    except FileExistsError:
        print(
            "Output already exists; use --force only with explicit approval",
            file=sys.stderr,
        )
        return 1
    except OSError as exc:
        print(f"Cannot write output: {exc}", file=sys.stderr)
        return 1
    print(f"OK: unfilled skeleton written to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
