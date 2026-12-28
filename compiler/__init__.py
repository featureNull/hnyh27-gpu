"""Shader-Compiler: Quelltext -> Assembler."""

from .backend import generate
from .frontend import CompileError, Program, parse


def compile_source(source: str) -> str:
    """Parst Shader-Quelltext und erzeugt Assemblertext."""
    return generate(parse(source))


__all__ = ["CompileError", "Program", "compile_source", "generate", "parse"]
