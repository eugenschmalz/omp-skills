"""Synthetic calculator acceptance, run with the dedicated interpreter in owned scratch."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import Workbook, load_workbook

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
PYTHON = sys.executable


def run(script, *args, cwd, ok=True):
    p = subprocess.run(
        [str(PYTHON), "-B", str(SCRIPTS / script), *map(str, args)],
        cwd=cwd,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(RUN)},
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if (p.returncode == 0) != ok:
        raise AssertionError((script, p.returncode, p.stdout, p.stderr))
    return p.stdout + p.stderr


def book(path, values):
    wb = Workbook()
    ws = wb.active
    if ws is None:
        raise ValueError("fixture has no active sheet")
    for coordinate, value in values.items():
        ws[coordinate] = value
    wb.save(path)


def main():
    first, second = RUN / "cwd-one", RUN / "cwd-two"
    first.mkdir(exist_ok=True)
    second.mkdir(exist_ok=True)
    wb = RUN / "locked.xlsx"
    book(
        wb,
        {
            "A1": "Base",
            "B1": 3,
            "A2": "Multiplier",
            "B2": 4,
            "A3": "Result",
            "B3": "=ROUNDUP(B1*B2,2)",
            "A4": "Power",
            "B4": "=IF(B3>10,POWER(B1,2),B2)",
            "D1": "chosen",
            "E1": 7,
            "D2": "other",
            "E2": 8,
            "A5": "Lookup",
            "B5": '=VLOOKUP("chosen",D1:E2,2,0)',
            "A6": "Final",
            "B6": "=B4+B5",
        },
    )
    out = run("check.py", wb, cwd=first)
    assert (
        "B3 = 12.0" in out and "B4 = 9" in out and "B5 = 7" in out and "B6 = 16" in out
    ), out
    out = run("check_usage.py", wb, cwd=second)
    assert "OK:" in out, out
    out = run("unwind.py", wb, "B6", cwd=second)
    assert (
        "B6 [Final] = 16" in out and "B4 [Power] = 9" in out and "B1 [Base] = 3" in out
    ), out
    print("PASS: locked workbook check, usage, values, trace; two working directories")
    marker = RUN / "marker"
    attacks = [
        '=__import__("os").system("touch ' + str(marker) + '")',
        "=A1.__class__",
        '=VLOOKUP("x",A1:ZZ1000000,2,0)',
        "=" + ("1+" * 1100) + "1",
        "=" + ("IF(1," * 70) + "1" + (",1)" * 70),
    ]
    reasons = [
        "unsupported",
        "unsupported",
        "range exceeds",
        "formula length limit",
        "depth limit",
    ]
    for i, formula in enumerate(attacks):
        path = RUN / f"attack-{i}.xlsx"
        book(path, {"A1": formula})
        for script in ("check.py", "check_usage.py", "unwind.py"):
            result = run(script, path, cwd=first, ok=False)
            assert reasons[i] in result.lower() and "Traceback" not in result, result
        assert not marker.exists()
    cycle = RUN / "cycle.xlsx"
    book(cycle, {"A1": "=A2", "A2": "=A1"})
    for script in ("check.py", "check_usage.py", "unwind.py"):
        assert "cycle" in run(script, cycle, cwd=second, ok=False).lower()
    deep = RUN / "deep.xlsx"
    book(deep, {f"A{i}": f"=A{i + 1}" for i in range(1, 70)} | {"A70": 1})
    for script in ("check.py", "check_usage.py", "unwind.py"):
        result = (
            run(script, deep, "A1", cwd=second, ok=False)
            if script == "unwind.py"
            else run(script, deep, cwd=second, ok=False)
        )
        assert (
            "cell recursion limit exceeded" in result and "Traceback" not in result
        ), result
    count = RUN / "count.xlsx"
    book(count, {f"A{i}": "=1" for i in range(1, 2002)})
    for script in ("check.py", "check_usage.py", "unwind.py"):
        result = run(script, count, cwd=first, ok=False)
        assert "formula count limit exceeded" in result and "Traceback" not in result, (
            result
        )
    print(
        "PASS: hostile, range, formula length, expression depth, cycle, cell depth; no side effects"
    )
    skeleton = RUN / "skeleton.xlsx"
    run("create.py", skeleton, cwd=first)
    initial = skeleton.read_bytes()
    run("create.py", skeleton, cwd=second, ok=False)
    assert skeleton.read_bytes() == initial
    ws = load_workbook(skeleton).active
    assert ws is not None
    assert ws["B2"].value is None
    assert all(not isinstance(c.value, (int, float)) for row in ws for c in row)
    assert all("zstd" not in str(c.value).lower() for row in ws for c in row)
    print("PASS: skeleton unfilled and existing output byte-preserved")
    print(run("limits_test.py", RUN, cwd=second).strip())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="acceptance-") as directory:
        RUN = Path(directory)
        main()
