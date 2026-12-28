"""Assembler: Quelltext -> Liste von Befehlen."""

from arch.instruction import Instruction, Op


class AssemblerError(Exception):
    """Fehler beim Assemblieren, die Meldung enthält die Zeilennummer."""


# Pro Befehl: Wertebereich (min, max) jedes Arguments
_BYTE = (0, 255)
_COORD = (-15, 15)
_SLOT = (0, 3)
_ARGUMENTS: dict[Op, tuple[tuple[int, int], ...]] = {
    Op.SEA: (_BYTE,),
    Op.SEB: (_BYTE,),
    Op.LDA: (_COORD, _COORD),
    Op.LDB: (_COORD, _COORD),
    Op.STB: (_SLOT,),
    Op.LDM: (_SLOT,),
    Op.SWP: (),
    Op.ADD: (),
    Op.AND: (),
    Op.OR: (),
    Op.NOT: (),
    Op.LT: (_BYTE, _BYTE),
    Op.GT: (_BYTE, _BYTE),
    Op.EQ: (_BYTE, _BYTE),
    Op.OUT: (),
}


def _parse_line(text: str, line: int) -> Instruction:
    parts = text.split(None, 1)
    name = parts[0].upper()
    try:
        op = Op(name)
    except ValueError:
        raise AssemblerError(f"Zeile {line}: unbekannter Befehl '{parts[0]}'") from None

    ranges = _ARGUMENTS[op]
    raw = [s.strip() for s in parts[1].split(",")] if len(parts) > 1 else []
    if len(raw) != len(ranges):
        raise AssemblerError(
            f"Zeile {line}: {op.value} erwartet {len(ranges)} Argument(e), "
            f"gefunden {len(raw)}"
        )

    values: list[int] = []
    for token, (low, high) in zip(raw, ranges):
        try:
            value = int(token)
        except ValueError:
            raise AssemblerError(f"Zeile {line}: '{token}' ist keine Zahl") from None
        if not low <= value <= high:
            raise AssemblerError(
                f"Zeile {line}: Wert {value} ausserhalb des Bereichs {low} bis {high}"
            )
        values.append(value)

    values += [0] * (2 - len(values))
    return Instruction(op, values[0], values[1], line)


def assemble(source: str) -> list[Instruction]:
    """Übersetzt den Quelltext in eine Liste von Befehlen."""
    program: list[Instruction] = []
    for number, raw_line in enumerate(source.splitlines(), start=1):
        text = raw_line.split(";", 1)[0].strip()
        if text:
            program.append(_parse_line(text, number))
    return program
