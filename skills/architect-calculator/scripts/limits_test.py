"""Synthetic, small-bound regressions for the shared formula interpreter."""

import sys
from pathlib import Path
from unittest.mock import patch

import formula_engine as f
from openpyxl import Workbook


def rejected(fn, text):
    try:
        fn()
    except f.FormulaError as exc:
        assert text in str(exc), str(exc)
    else:
        raise AssertionError(f"expected {text}")


def save(path, values):
    wb = Workbook()
    ws = wb.active
    if ws is None:
        raise AssertionError("missing active sheet")
    for key, value in values.items():
        ws[key] = value
    wb.save(path)


def main(root):
    root = Path(root)
    path = root / "limits.xlsx"
    save(path, {"A1": 1})
    engine = f.Engine(path)

    def evaluate(formula):
        return engine.evaluate(f.parse(formula)[0])

    assert evaluate("=10^2") == 100
    rejected(lambda: evaluate('="xy"*2'), "arithmetic operands must be numeric")
    original_number = f.MAX_NUMBER
    with patch.object(f, "MAX_NUMBER", 100):
        assert evaluate("=10*10") == 100
        rejected(lambda: evaluate("=10*11"), "numeric result limit exceeded")
    assert f.MAX_NUMBER == original_number
    original_text = f.MAX_TEXT
    with patch.object(f, "MAX_TEXT", 4):
        assert evaluate('="ab"&"cd"') == "abcd"
        rejected(lambda: evaluate('="ab"&"cde"'), "text result limit exceeded")
    assert f.MAX_TEXT == original_text
    try:
        with patch.object(f, "MAX_TEXT", 4):
            raise AssertionError("restoration probe")
    except AssertionError as exc:
        assert str(exc) == "restoration probe"
    assert f.MAX_TEXT == original_text
    assert evaluate("=1^100") == 1
    rejected(lambda: evaluate("=1^101"), "power limit exceeded")
    save(path, {"A1": "=IF(1,VLOOKUP(1,B1:C1,2,0),VLOOKUP(1,B1:C1,2,0))"})
    original_work = f.MAX_WORK
    with patch.object(f, "MAX_WORK", 5):
        f.Engine(path)
    assert f.MAX_WORK == original_work
    with patch.object(f, "MAX_WORK", 4):
        rejected(lambda: f.Engine(path), "work limit exceeded")
    assert f.MAX_WORK == original_work
    save(path, {"B2": 1})
    original_sheet = f.MAX_SHEET_CELLS
    with patch.object(f, "MAX_SHEET_CELLS", 4):
        f.Engine(path)
        save(path, {"C2": 1})
        rejected(lambda: f.Engine(path), "sheet dimension limit exceeded")
    assert f.MAX_SHEET_CELLS == original_sheet
    print("PASS: numeric/text/power/work/sheet boundaries and repeated range charge")


if __name__ == "__main__":
    main(sys.argv[1])
