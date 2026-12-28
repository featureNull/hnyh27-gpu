"""Backend der Shader-Sprache: AST -> Assemblertext."""

from .frontend import (
    Assignment,
    Binary,
    CompileError,
    Conditional,
    Expression,
    Number,
    Pixel,
    Program,
    Unary,
    Variable,
)

CELLS = 4
_COMPARISONS = {"==", "!=", "<", ">", "<=", ">="}
_SIMPLE = (Number, Variable, Pixel)


def need(expression: Expression) -> int:
    """Berechnet die maximale Zahl gleichzeitig nötiger Hilfszellen."""
    if isinstance(expression, _SIMPLE):
        return 0
    if isinstance(expression, Unary):
        return need(expression.operand)
    if isinstance(expression, Conditional):
        return max(
            need(expression.condition),
            1 + need(expression.when_true),
            2 + need(expression.when_false),
        )
    if isinstance(expression, Binary):
        left_need = need(expression.left)
        right_need = need(expression.right)
        left_simple = isinstance(expression.left, _SIMPLE)
        right_simple = isinstance(expression.right, _SIMPLE)
        if isinstance(expression.right, (Number, Pixel)):
            return max(left_need, right_need)
        if left_simple:
            return max(left_need, right_need)
        if isinstance(expression.right, Variable):
            return max(left_need, 1)
        return min(
            max(left_need, 1 + right_need),
            max(right_need, 1 + left_need),
        )
    raise TypeError(f"Unbekannter Ausdruck: {type(expression).__name__}")


class _Generator:
    def __init__(self, variables: dict[str, int], line: int) -> None:
        self.variables = variables
        self.line = line
        self.code: list[str] = []
        self.used_slots: set[int] = set(variables.values())

    def emit(self, instruction: str) -> None:
        self.code.append(instruction)

    def acquire(self) -> int:
        for slot in range(CELLS):
            if slot not in self.used_slots:
                self.used_slots.add(slot)
                return slot
        raise CompileError(
            f"zu wenig Speicher: Variablen und Zwischenwerte brauchen mehr als "
            f"{CELLS} Zellen"
        )

    def release(self, slot: int) -> None:
        self.used_slots.remove(slot)

    def generate_assignment(self, assignment: Assignment) -> None:
        self.line = assignment.line
        self._emit(assignment.value, "B")
        if assignment.name == "result":
            self.emit("OUT")
        else:
            self.emit(f"STB {self.variables[assignment.name]}")

    def _emit(self, expression: Expression, target: str) -> None:
        if isinstance(expression, Number):
            if not 0 <= expression.value <= 255:
                raise CompileError(f"Wert {expression.value} ausserhalb des Bereichs 0 bis 255")
            self.emit(f"SE{'A' if target == 'A' else 'B'} {expression.value}")
            return
        if isinstance(expression, Variable):
            if expression.name == "result":
                raise CompileError("result kann nicht gelesen werden")
            try:
                slot = self.variables[expression.name]
            except KeyError:
                raise CompileError(f"unbekannte Variable '{expression.name}'") from None
            self.emit(f"LDM {slot}")
            if target == "B":
                self.emit("SWP")
            return
        if isinstance(expression, Pixel):
            if not -15 <= expression.dx <= 15 or not -15 <= expression.dy <= 15:
                raise CompileError("Pixel-Koordinaten muessen zwischen -15 und 15 liegen")
            self.emit(f"LD{'A' if target == 'A' else 'B'} {expression.dx},{expression.dy}")
            return
        if isinstance(expression, Unary):
            self._emit(expression.operand, "B")
            self.emit("NOT")
            if target == "A":
                self.emit("SWP")
            return
        if isinstance(expression, Conditional):
            self._emit_conditional(expression, target)
            return
        if isinstance(expression, Binary):
            if expression.operator in _COMPARISONS and expression.operator not in ("==", "!="):
                self._emit_ordered_comparison(expression)
                if target == "A":
                    self.emit("SWP")
                return
            self._emit_binary(expression)
            if target == "A":
                self.emit("SWP")
            return
        raise TypeError(f"Unbekannter Ausdruck: {type(expression).__name__}")

    def _emit_binary(self, expression: Binary) -> None:
        left, right = expression.left, expression.right
        if isinstance(right, (Number, Pixel)):
            self._emit(left, "A")
            self._emit(right, "B")
        elif isinstance(left, _SIMPLE):
            self._emit(right, "B")
            self._emit(left, "A")
        elif isinstance(right, Variable):
            self._emit(left, "B")
            slot = self.acquire()
            self.emit(f"STB {slot}")
            self._emit(right, "B")
            self.emit(f"LDM {slot}")
            self.release(slot)
        elif need(left) >= need(right):
            self._emit(left, "B")
            slot = self.acquire()
            self.emit(f"STB {slot}")
            self._emit(right, "B")
            self.emit(f"LDM {slot}")
            self.release(slot)
        else:
            self._emit(right, "B")
            slot = self.acquire()
            self.emit(f"STB {slot}")
            self._emit(left, "A")
            self.emit("SWP")
            self.emit(f"LDM {slot}")
            self.emit("SWP")
            self.release(slot)

        operator = expression.operator
        if operator == "+":
            self.emit("ADD")
        elif operator == "-":
            self.emit("NOT")
            self.emit("ADD")
            self.emit("SWP")
            self.emit("SEB 1")
            self.emit("ADD")
        elif operator == "&":
            self.emit("AND")
        elif operator == "|":
            self.emit("OR")
        elif operator == "==":
            self.emit("NOT")
            self.emit("ADD")
            self.emit("SWP")
            self.emit("SEB 1")
            self.emit("ADD")
            self.emit("SWP")
            self.emit("EQ 0,1")
        elif operator == "!=":
            self.emit("NOT")
            self.emit("ADD")
            self.emit("SWP")
            self.emit("SEB 1")
            self.emit("ADD")
            self.emit("SWP")
            self.emit("EQ 0,1")
            self.emit("SWP")
            self.emit("EQ 0,1")
        else:
            raise TypeError(f"Unbekannter Operator: {operator}")

    def _emit_ordered_comparison(self, expression: Binary) -> None:
        left, right = expression.left, expression.right
        if isinstance(right, Number):
            self._emit(left, "A")
            number = right.value
            operator = expression.operator
        elif isinstance(left, Number):
            self._emit(right, "A")
            number = left.value
            operator = {
                "<": ">",
                ">": "<",
                "<=": ">=",
                ">=": "<=",
            }[expression.operator]
        else:
            raise CompileError(
                f"Operator '{expression.operator}' braucht eine Zahl auf einer Seite"
            )
        if not 0 <= number <= 255:
            raise CompileError(f"Wert {number} ausserhalb des Bereichs 0 bis 255")
        if operator == "<":
            self.emit(f"LT {number},1")
        elif operator == ">":
            self.emit(f"GT {number},1")
        elif operator == "<=":
            self.emit(f"GT {number},1")
            self.emit("SWP")
            self.emit("EQ 0,1")
        else:
            self.emit(f"LT {number},1")
            self.emit("SWP")
            self.emit("EQ 0,1")

    def _emit_conditional(self, expression: Conditional, target: str) -> None:
        self._emit(expression.condition, "B")
        self.emit("SWP")
        self.emit("EQ 0,255")
        self.emit("NOT")
        mask_slot = self.acquire()
        self.emit(f"STB {mask_slot}")

        self._emit(expression.when_true, "B")
        self.emit(f"LDM {mask_slot}")
        self.emit("AND")
        true_slot = self.acquire()
        self.emit(f"STB {true_slot}")

        self._emit(expression.when_false, "B")
        self.emit(f"LDM {mask_slot}")
        self.emit("SWP")
        self.emit("NOT")
        self.emit("AND")
        self.emit(f"LDM {true_slot}")
        self.emit("OR")
        self.release(true_slot)
        self.release(mask_slot)
        if target == "A":
            self.emit("SWP")


def _validate_program(program: Program) -> dict[str, int]:
    variables: dict[str, int] = {}
    for name in program.variables:
        if name == "result":
            raise CompileError("'result' darf nicht als Variable deklariert werden")
        if name in variables:
            raise CompileError(f"Variable '{name}' ist mehrfach deklariert")
        if len(variables) >= CELLS:
            raise CompileError(
                f"zu viele Variablen: der Kern hat nur {CELLS} Speicherzellen"
            )
        variables[name] = len(variables)

    assigned_result = False
    for assignment in program.assignments:
        if assignment.name == "result":
            assigned_result = True
        elif assignment.name not in variables:
            raise CompileError(
                f"Zeile {assignment.line}: unbekannte Variable "
                f"'{assignment.name}' in Zuweisung"
            )
    if not assigned_result:
        raise CompileError("'result' muss im Programm gesetzt werden")
    return variables


def generate(program: Program) -> str:
    """Erzeugt Assemblertext, prüft Variablen, Wertebereiche und Speicherbedarf."""
    variables = _validate_program(program)
    output: list[str] = []
    for assignment in program.assignments:
        generator = _Generator(variables, assignment.line)
        try:
            generator.generate_assignment(assignment)
        except CompileError as error:
            raise CompileError(f"Zeile {assignment.line}: {error}") from None
        output.extend(generator.code)
    return "\n".join(output)
