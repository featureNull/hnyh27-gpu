import pytest

from assembler import assemble
from arch.gpu import run_pixel
from compiler import CompileError, compile_source, parse
from shaderc import main as shaderc_main


def run_shader(source: str, values: tuple[int, ...], x: int = 0) -> int:
    image = [[0] * 16 for _ in range(16)]
    for offset, value in enumerate(values):
        image[0][(x + offset) % 16] = value
    return run_pixel(assemble(compile_source(source)), image, x, 0)


def test_precedence_variables_and_conditional():
    source = """
vars:
a b
code:
a = pixel(0,0);
b = pixel(1,0);
result = a | b == 3 ? 255 : 0;
"""
    assert run_shader(source, (1, 2)) == 255
    assert run_shader(source, (1, 1)) == 0


@pytest.mark.parametrize(
    ("operator", "predicate"),
    [
        ("<", lambda value: value < 127),
        (">", lambda value: value > 127),
        ("<=", lambda value: value <= 127),
        (">=", lambda value: value >= 127),
    ],
)
def test_ordered_comparisons_against_constants(operator, predicate):
    source = f"code:\nresult = pixel(0,0) {operator} 127 ? 255 : 0;"
    for value in (0, 126, 127, 128, 255):
        assert run_shader(source, (value,)) == (255 if predicate(value) else 0)


def test_reversed_ordered_comparison():
    source = "code:\nresult = 127 < pixel(0,0) ? 255 : 0;"
    assert run_shader(source, (128,)) == 255
    assert run_shader(source, (127,)) == 0


@pytest.mark.parametrize(
    ("operator", "predicate"),
    [
        ("==", lambda left, right: left == right),
        ("!=", lambda left, right: left != right),
    ],
)
def test_equality_between_expressions(operator, predicate):
    source = (
        "code:\n"
        f"result = pixel(0,0) {operator} pixel(1,0) ? 255 : 0;"
    )
    for values in ((0, 0), (0, 255), (127, 128), (255, 255)):
        assert run_shader(source, values) == (
            255 if predicate(*values) else 0
        )


def test_modular_subtraction():
    source = "code:\nresult = pixel(0,0) - pixel(1,0) == 1 ? 255 : 0;"
    assert run_shader(source, (0, 255)) == 255
    assert run_shader(source, (255, 0)) == 0


def test_invert_shader():
    source = "code:\nresult = ~pixel(0,0);"
    assert run_shader(source, (0,)) == 255
    assert run_shader(source, (255,)) == 0


def test_conditional_uses_nonzero_truthiness():
    source = "code:\nresult = pixel(0,0) ? 42 : 17;"
    assert run_shader(source, (0,)) == 17
    assert run_shader(source, (128,)) == 42


def test_parser_tracks_assignment_lines():
    program = parse("code:\n\nresult = pixel(0,0);")
    assert program.assignments[0].line == 3


def test_shaderc_outputs_assembler_and_ast(tmp_path, capsys):
    source_path = tmp_path / "example.scipt"
    source_path.write_text("code:\nresult = ~pixel(0,0);", encoding="utf-8")
    assert shaderc_main([str(source_path)]) == 0
    assert "NOT" in capsys.readouterr().out
    assert shaderc_main(["--ast", str(source_path)]) == 0
    assert "Program(" in capsys.readouterr().out


def test_memory_error_reports_assignment_line():
    source = """vars:
a b c d

code:
a = pixel(0,0);
b = pixel(1,0);
c = pixel(0,1);
d = pixel(1,1);
result = (a + b) & (c + d);
"""
    with pytest.raises(CompileError) as error:
        compile_source(source)
    assert str(error.value) == (
        "Zeile 9: zu wenig Speicher: Variablen und Zwischenwerte brauchen mehr "
        "als 4 Zellen"
    )


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("code:\nresult = pixel(16,0);", "Pixel-Koordinaten"),
        ("code:\nresult = 256;", "ausserhalb des Bereichs"),
        ("code:\nresult = missing;", "unbekannte Variable"),
        ("code:\nresult = result;", "result kann nicht gelesen werden"),
        ("code:\nvalue = 1;", "unbekannte Variable"),
        ("code:\nvalue = 1", "Syntaxfehler"),
    ],
)
def test_compile_errors(source, message):
    with pytest.raises(CompileError, match=message):
        compile_source(source)
