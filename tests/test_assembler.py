import pytest

from assembler import AssemblerError, Instruction, Op, assemble


def test_comments_blank_lines_case_and_spaces():
    source = "; Kommentar\n\n  lda  -1 , 2  ; rechts\nOut\n   \nSwp"
    assert assemble(source) == [
        Instruction(Op.LDA, -1, 2, 3),
        Instruction(Op.OUT, 0, 0, 4),
        Instruction(Op.SWP, 0, 0, 6),
    ]


def test_line_numbers_with_comments_and_blank_lines():
    program = assemble("; a\n\n; b\nSEA 5\n\n\nSEB 6 ; x\n")
    assert [i.line for i in program] == [4, 7]


def test_unknown_instruction():
    with pytest.raises(AssemblerError, match=r"Zeile 2: unbekannter Befehl 'FOO'"):
        assemble("OUT\nFOO 1")


def test_wrong_argument_count():
    with pytest.raises(AssemblerError, match="Zeile 3"):
        assemble("OUT\n\nSEA 1,2")
    with pytest.raises(AssemblerError, match="Zeile 1"):
        assemble("LDA 1")
    with pytest.raises(AssemblerError, match="Zeile 1"):
        assemble("SWP 1")


def test_not_a_number():
    with pytest.raises(AssemblerError, match="Zeile 2"):
        assemble("OUT\nSEA abc")


@pytest.mark.parametrize(
    "line",
    ["SEA 256", "SEB -1", "LDA 16,0", "LDB 0,-16", "STB 4", "LDM -1", "GT 0,256"],
)
def test_value_out_of_range(line):
    with pytest.raises(AssemblerError, match="Zeile 2"):
        assemble("OUT\n" + line)


def test_limits_are_accepted():
    program = assemble("SEA 255\nLDA -15,15\nSTB 3\nEQ 0,255")
    assert len(program) == 4
