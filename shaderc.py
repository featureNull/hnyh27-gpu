"""Kommandozeilen-Compiler für Shader-Quelltext."""

import argparse
import pprint
import sys
from pathlib import Path

from compiler import CompileError, compile_source, parse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Shader-Quelltext assemblieren")
    parser.add_argument("--ast", action="store_true", help="AST statt Assembler ausgeben")
    parser.add_argument("source", type=Path, help="Shader-Datei (.shader oder .scipt)")
    arguments = parser.parse_args(argv)
    try:
        source = arguments.source.read_text(encoding="utf-8")
        output = pprint.pformat(parse(source)) if arguments.ast else compile_source(source)
    except (CompileError, OSError) as error:
        print(f"Fehler in {arguments.source}: {error}", file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
