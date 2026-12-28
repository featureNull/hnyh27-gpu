"""Befehle und Instruktionsmodell der Mini-GPU."""

from dataclasses import dataclass
from enum import Enum


class Op(Enum):
    SEA = "SEA"
    SEB = "SEB"
    LDA = "LDA"
    LDB = "LDB"
    STB = "STB"
    LDM = "LDM"
    SWP = "SWP"
    ADD = "ADD"
    AND = "AND"
    OR = "OR"
    NOT = "NOT"
    LT = "LT"
    GT = "GT"
    EQ = "EQ"
    OUT = "OUT"


@dataclass(frozen=True)
class Instruction:
    op: Op
    a1: int = 0
    a2: int = 0
    line: int = 0  # Zeile im Quelltext, ab 1
