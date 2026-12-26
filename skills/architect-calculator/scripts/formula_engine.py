"""Bounded interpreter for the calculator's single-sheet formula subset."""

import ast
import math
import operator
import re

import openpyxl
from openpyxl.formula.tokenizer import Tokenizer, TokenizerError
from openpyxl.utils.cell import (
    coordinate_from_string,
    get_column_letter,
    range_boundaries,
)

MAX_FORMULAS = 2000
MAX_FORMULA_LENGTH = 2048
MAX_AST_DEPTH = 64
MAX_CELL_DEPTH = 64
MAX_RANGE_CELLS = 1000
MAX_WORK = 100000
MAX_SHEET_CELLS = 100000
MAX_TEXT = 4096
MAX_NUMBER = 1e100
REF = re.compile(
    r"\$?[A-Z]{1,3}\$?[1-9][0-9]{0,6}(?::\$?[A-Z]{1,3}\$?[1-9][0-9]{0,6})?\Z"
)
ARITH = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
COMPARE = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


class FormulaError(ValueError):
    """Formula, workbook, or calculation exceeds the supported contract."""


def coordinates(ref, charge=None):
    ref = ref.replace("$", "")
    if not REF.fullmatch(ref):
        raise FormulaError(f"unsupported reference: {ref}")
    lo_col, lo_row, hi_col, hi_row = range_boundaries(ref)
    if lo_col is None or lo_row is None or hi_col is None or hi_row is None:
        raise FormulaError(f"invalid range: {ref}")
    if hi_col > 16384 or hi_row > 1048576 or lo_col > hi_col or lo_row > hi_row:
        raise FormulaError(f"invalid range: {ref}")
    count = (hi_col - lo_col + 1) * (hi_row - lo_row + 1)
    if count > MAX_RANGE_CELLS:
        raise FormulaError(f"range exceeds {MAX_RANGE_CELLS} cells: {ref}")
    if charge is not None:
        charge(count)
    return [
        f"{get_column_letter(c)}{r}"
        for r in range(lo_row, hi_row + 1)
        for c in range(lo_col, hi_col + 1)
    ]


def parse(formula, charge=None):
    if len(formula) > MAX_FORMULA_LENGTH:
        raise FormulaError("formula length limit exceeded")
    try:
        tokens = Tokenizer(formula).items
    except TokenizerError as exc:
        raise FormulaError(f"invalid formula: {exc}") from exc
    out = []
    refs = set()
    for t in tokens:
        if t.type == "WSPACE":
            continue
        if t.type == "OPERAND" and t.subtype == "RANGE":
            refs.update(coordinates(t.value, charge))
            kind = "RANGE" if ":" in t.value else "CELL"
            out.append(f"{kind}({t.value.replace('$', '')!r})")
        elif t.type == "OPERAND" and t.subtype == "NUMBER":
            out.append(t.value)
        elif t.type == "OPERAND" and t.subtype == "TEXT":
            out.append(repr(t.value[1:-1].replace('""', '"')))
        elif t.type == "OPERAND" and t.subtype == "LOGICAL":
            out.append({"TRUE": "True", "FALSE": "False"}[t.value.upper()])
        elif t.type == "FUNC" and t.subtype == "OPEN":
            name = t.value[:-1].upper()
            if name not in {"IF", "ROUNDUP", "POWER", "VLOOKUP"}:
                raise FormulaError(f"unsupported function: {name}")
            out.append(name + "(")
        elif t.type in {"FUNC", "PAREN"} and t.subtype in {"OPEN", "CLOSE"}:
            out.append(t.value)
        elif t.type == "SEP" and t.subtype == "ARG":
            out.append(",")
        elif t.type == "OPERATOR-INFIX" and t.value in {
            "+",
            "-",
            "*",
            "/",
            "^",
            "&",
            "=",
            "<>",
            "<",
            "<=",
            ">",
            ">=",
        }:
            out.append(
                {"^": "**", "&": "@", "=": "==", "<>": "!="}.get(t.value, t.value)
            )
        elif t.type == "OPERATOR-PREFIX" and t.value in {"+", "-"}:
            out.append(t.value)
        else:
            raise FormulaError(f"unsupported token: {t.value}")
    try:
        tree = ast.parse("".join(out), mode="eval").body
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise FormulaError("invalid or deeply nested expression") from exc
    validate(tree, 0)
    return tree, refs


def validate(node, depth):
    if depth > MAX_AST_DEPTH:
        raise FormulaError("expression depth limit exceeded")
    children = []
    if isinstance(node, ast.Constant):
        if type(node.value) not in (int, float, str, bool):
            raise FormulaError("unsupported literal")
        bounded(node.value)
    elif isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
        children = [node.operand]
    elif isinstance(node, ast.BinOp) and type(node.op) in (*ARITH, ast.MatMult):
        children = [node.left, node.right]
    elif (
        isinstance(node, ast.Compare)
        and len(node.ops) == 1
        and type(node.ops[0]) in COMPARE
    ):
        children = [node.left, node.comparators[0]]
    elif (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and not node.keywords
    ):
        arities = {
            "CELL": 1,
            "RANGE": 1,
            "IF": 3,
            "ROUNDUP": 2,
            "POWER": 2,
            "VLOOKUP": 4,
        }
        if node.func.id not in arities or len(node.args) != arities[node.func.id]:
            raise FormulaError("unsupported call or arity")
        children = node.args
    else:
        raise FormulaError(f"unsupported expression: {type(node).__name__}")
    for child in children:
        validate(child, depth + 1)


def bounded(value):
    if isinstance(value, str):
        if len(value) > MAX_TEXT:
            raise FormulaError("text result limit exceeded")
    elif type(value) in (int, float, bool):
        if abs(value) > MAX_NUMBER or not math.isfinite(value):
            raise FormulaError("numeric result limit exceeded")
    else:
        raise FormulaError(f"unsupported cell value: {type(value).__name__}")
    return value


class Engine:
    def __init__(self, path):
        self.workbook = openpyxl.load_workbook(path, data_only=False, keep_links=False)
        sheet = self.workbook.active
        if sheet is None:
            raise FormulaError("workbook has no active sheet")
        self.sheet = sheet
        if self.sheet.max_row * self.sheet.max_column > MAX_SHEET_CELLS:
            raise FormulaError("sheet dimension limit exceeded")
        self.formulas = {}
        self.refs = {}
        self.memo = {}
        self.active = set()
        self.work = 0
        for row in self.sheet.iter_rows():
            for cell in row:
                if cell.data_type == "e":
                    raise FormulaError(f"error cell {cell.coordinate}: {cell.value}")
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    if len(self.formulas) >= MAX_FORMULAS:
                        raise FormulaError("formula count limit exceeded")
                    self.tick()
                    self.formulas[cell.coordinate], self.refs[cell.coordinate] = parse(
                        cell.value, self.tick
                    )

    def tick(self, amount=1):
        self.work += amount
        if self.work > MAX_WORK:
            raise FormulaError("work limit exceeded")

    def cell(self, ref):
        self.tick()
        if ref in self.memo:
            return self.memo[ref]
        if ref in self.active:
            raise FormulaError(f"cycle at {ref}")
        if len(self.active) >= MAX_CELL_DEPTH:
            raise FormulaError("cell recursion limit exceeded")
        self.active.add(ref)
        try:
            col, row = coordinate_from_string(ref)
            from openpyxl.utils.cell import column_index_from_string

            value = self.sheet.cell(row, column_index_from_string(col)).value
            if value is None:
                raise FormulaError(f"dangling reference {ref}")
            if ref in self.formulas:
                value = self.evaluate(self.formulas[ref])
            value = bounded(value)
            self.memo[ref] = value
            return value
        finally:
            self.active.remove(ref)

    def evaluate(self, node):
        self.tick()
        try:
            if isinstance(node, ast.Constant):
                return bounded(node.value)
            if isinstance(node, ast.UnaryOp):
                value = self.evaluate(node.operand)
                return bounded(value if isinstance(node.op, ast.UAdd) else -value)
            if isinstance(node, ast.BinOp):
                a, b = self.evaluate(node.left), self.evaluate(node.right)
                if isinstance(node.op, ast.MatMult):
                    if len(str(a)) + len(str(b)) > MAX_TEXT:
                        raise FormulaError("text result limit exceeded")
                    return bounded(str(a) + str(b))
                if type(a) not in (int, float, bool) or type(b) not in (
                    int,
                    float,
                    bool,
                ):
                    raise FormulaError("arithmetic operands must be numeric")
                if isinstance(node.op, ast.Pow) and abs(b) > 100:
                    raise FormulaError("power limit exceeded")
                return bounded(ARITH[type(node.op)](a, b))
            if isinstance(node, ast.Compare):
                return COMPARE[type(node.ops[0])](
                    self.evaluate(node.left), self.evaluate(node.comparators[0])
                )
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                raise FormulaError("invalid expression")
            name = node.func.id
            if name == "CELL":
                arg = node.args[0]
                if not isinstance(arg, ast.Constant) or not isinstance(arg.value, str):
                    raise FormulaError("invalid cell reference")
                return self.cell(arg.value)
            if name == "RANGE":
                raise FormulaError("range is only valid in VLOOKUP")
            if name == "IF":
                return self.evaluate(
                    node.args[1] if self.evaluate(node.args[0]) else node.args[2]
                )
            if name == "VLOOKUP":
                key = self.evaluate(node.args[0])
                arg = node.args[1]
                if not (
                    isinstance(arg, ast.Call)
                    and isinstance(arg.func, ast.Name)
                    and arg.func.id == "RANGE"
                ):
                    raise FormulaError("VLOOKUP requires a range")
                literal = arg.args[0]
                if not isinstance(literal, ast.Constant) or not isinstance(
                    literal.value, str
                ):
                    raise FormulaError("invalid range reference")
                ref = literal.value
                c1, r1, c2, r2 = range_boundaries(ref)
                if c1 is None or r1 is None or c2 is None or r2 is None:
                    raise FormulaError("invalid range reference")
                if (
                    self.evaluate(node.args[2]) != 2
                    or self.evaluate(node.args[3]) != 0
                    or c2 - c1 != 1
                ):
                    raise FormulaError(
                        "VLOOKUP supports two columns, index 2, exact match"
                    )
                for row in range(r1, r2 + 1):
                    if str(self.cell(f"{get_column_letter(c1)}{row}")) == str(key):
                        return self.cell(f"{get_column_letter(c2)}{row}")
                raise FormulaError(f"#N/A: {key!r} in {ref}")
            a, b = (self.evaluate(x) for x in node.args)
            if name == "ROUNDUP":
                if b != 2:
                    raise FormulaError("ROUNDUP supports two decimal places")
                return bounded(math.ceil(a * 100) / 100)
            if name == "POWER":
                if abs(b) > 100:
                    raise FormulaError("power limit exceeded")
                return bounded(operator.pow(a, b))
        except (ArithmeticError, TypeError, ValueError) as exc:
            if isinstance(exc, FormulaError):
                raise
            raise FormulaError(f"calculation error: {exc}") from exc
        raise FormulaError("unsupported expression")
