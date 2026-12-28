"""Lark-Frontend der Shader-Sprache: Quelltext -> typisierter AST."""

from __future__ import annotations

from dataclasses import dataclass

from lark import Lark, Transformer, UnexpectedInput, v_args


class CompileError(Exception):
    """Fehler beim Übersetzen eines Shader-Programms."""


@dataclass(frozen=True)
class Number:
    value: int


@dataclass(frozen=True)
class Variable:
    name: str


@dataclass(frozen=True)
class Pixel:
    dx: int
    dy: int


@dataclass(frozen=True)
class Unary:
    operator: str
    operand: Expression


@dataclass(frozen=True)
class Binary:
    operator: str
    left: Expression
    right: Expression


@dataclass(frozen=True)
class Conditional:
    condition: Expression
    when_true: Expression
    when_false: Expression


Expression = Number | Variable | Pixel | Unary | Binary | Conditional


@dataclass(frozen=True)
class Assignment:
    name: str
    value: Expression
    line: int


@dataclass(frozen=True)
class Program:
    variables: tuple[str, ...]
    assignments: tuple[Assignment, ...]


_GRAMMAR = r"""
start: var_section? CODE assignment*
var_section: VARS NAME*
assignment: NAME "=" expr ";"

?expr: conditional
?conditional: comparison ("?" expr ":" expr)?
?comparison: bit_or (COMP_OP bit_or)?
?bit_or: bit_and (OR_OP bit_and)*
?bit_and: sum (AND_OP sum)*
?sum: unary (ADD_OP unary)*
?unary: "~" unary                 -> invert
      | atom
?atom: INT                        -> number
     | NAME                       -> variable
     | pixel
     | "(" expr ")"
pixel: "pixel" "(" SIGNED_INT "," SIGNED_INT ")"

COMP_OP: "==" | "!=" | "<=" | ">=" | "<" | ">"
OR_OP: "|"
AND_OP: "&"
ADD_OP: "+" | "-"
INT: /[0-9]+/
SIGNED_INT: /[+-]?[0-9]+/
NAME: /[A-Za-z_][A-Za-z0-9_]*/
VARS.2: "vars:"
CODE.2: "code:"

%import common.WS
%ignore WS
%ignore /\/\/[^\n]*/
"""

_PARSER = Lark(_GRAMMAR, parser="lalr", propagate_positions=True)


@v_args(meta=True)
class _AstBuilder(Transformer):
    def start(self, _meta, items):
        variables: tuple[str, ...] = ()
        assignments: list[Assignment] = []
        for item in items:
            if isinstance(item, tuple):
                variables = item
            elif isinstance(item, Assignment):
                assignments.append(item)
        return Program(variables, tuple(assignments))

    def var_section(self, _meta, items):
        return tuple(str(name) for name in items[1:])

    def assignment(self, meta, items):
        return Assignment(str(items[0]), items[1], meta.line)

    def number(self, _meta, items):
        return Number(int(items[0]))

    def variable(self, _meta, items):
        return Variable(str(items[0]))

    def pixel(self, _meta, items):
        return Pixel(int(items[0]), int(items[1]))

    def invert(self, _meta, items):
        return Unary("~", items[0])

    def conditional(self, _meta, items):
        if len(items) == 1:
            return items[0]
        return Conditional(items[0], items[1], items[2])

    def comparison(self, _meta, items):
        if len(items) == 1:
            return items[0]
        return Binary(str(items[1]), items[0], items[2])

    def bit_or(self, _meta, items):
        return self._fold(items)

    def bit_and(self, _meta, items):
        return self._fold(items)

    def sum(self, _meta, items):
        return self._fold(items)

    @staticmethod
    def _fold(items):
        expression = items[0]
        for index in range(1, len(items), 2):
            expression = Binary(str(items[index]), expression, items[index + 1])
        return expression


def parse(source: str) -> Program:
    """Parst Shader-Quelltext und liefert einen unveränderlichen AST."""
    try:
        tree = _PARSER.parse(source)
    except UnexpectedInput as error:
        raise CompileError(f"Zeile {error.line}: Syntaxfehler im Shader") from None
    return _AstBuilder().transform(tree)
