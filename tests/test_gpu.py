from assembler import assemble
from arch.gpu import SIZE, render, run_pixel


def blank() -> list[list[int]]:
    return [[0] * SIZE for _ in range(SIZE)]


def run(source: str, image=None, x: int = 0, y: int = 0) -> int:
    return run_pixel(assemble(source), image or blank(), x, y)


def test_sea_seb():
    assert run("SEB 77\nOUT") == 77
    assert run("SEA 77\nSWP\nOUT") == 77


def test_lda_ldb():
    image = blank()
    image[0][0] = 200
    assert run("LDB 0,0\nOUT", image) == 200
    assert run("LDA 0,0\nSWP\nOUT", image) == 200


def test_stb_ldm():
    assert run("SEB 9\nSTB 2\nSEB 0\nLDM 2\nSWP\nOUT") == 9
    # andere Hilfsbytes bleiben unberührt
    assert run("SEB 9\nSTB 2\nLDM 1\nSWP\nOUT") == 0


def test_swp():
    assert run("SEA 1\nSEB 2\nSWP\nOUT") == 1
    assert run("SEA 1\nSEB 2\nSWP\nSWP\nOUT") == 2


def test_add_and_overflow():
    assert run("SEA 3\nSEB 4\nADD\nOUT") == 7
    assert run("SEA 200\nSEB 100\nADD\nOUT") == 44
    assert run("SEA 255\nSEB 1\nADD\nOUT") == 0


def test_and_or():
    assert run("SEA 12\nSEB 10\nAND\nOUT") == 8
    assert run("SEA 12\nSEB 10\nOR\nOUT") == 14


def test_not():
    assert run("SEB 0\nNOT\nOUT") == 255
    assert run("SEB 255\nNOT\nOUT") == 0
    assert run("SEB 100\nNOT\nOUT") == 155


def test_lt_boundaries():
    assert run("SEA 4\nSEB 9\nLT 5,200\nOUT") == 200
    assert run("SEA 5\nSEB 9\nLT 5,200\nOUT") == 0
    assert run("SEA 6\nSEB 9\nLT 5,200\nOUT") == 0


def test_gt_boundaries():
    assert run("SEA 6\nSEB 9\nGT 5,200\nOUT") == 200
    assert run("SEA 5\nSEB 9\nGT 5,200\nOUT") == 0
    assert run("SEA 4\nSEB 9\nGT 5,200\nOUT") == 0


def test_eq_boundaries():
    assert run("SEA 5\nSEB 9\nEQ 5,200\nOUT") == 200
    assert run("SEA 4\nSEB 9\nEQ 5,200\nOUT") == 0
    assert run("SEA 6\nSEB 9\nEQ 5,200\nOUT") == 0


def test_compare_does_not_change_a():
    assert run("SEA 5\nGT 1,1\nSWP\nOUT") == 5


def test_last_out_wins():
    assert run("SEB 1\nOUT\nSEB 2\nOUT") == 2
    assert run("SEB 1\nOUT\nSEB 2") == 1


def test_start_state_is_zero():
    assert run("SWP\nOUT") == 0
    for i in range(4):
        assert run(f"LDM {i}\nSWP\nOUT") == 0
    assert run("OUT") == 0


def test_state_is_reset_for_every_pixel():
    # Programm schreibt M0 und liest es vor dem Schreiben: immer 0
    program = assemble("LDM 0\nSWP\nSEA 7\nSTB 0\nOUT")
    result = render(program, blank())
    assert all(value == 0 for row in result for value in row)
    program = assemble("SEA 5\nSEB 5\nADD\nSTB 0\nOUT")
    assert run_pixel(program, blank(), 1, 1) == 10
    assert run_pixel(program, blank(), 2, 2) == 10


def test_read_over_all_edges():
    image = blank()
    image[0][15] = 11  # rechts oben
    image[15][0] = 22  # links unten
    image[15][15] = 33
    assert run("LDB -1,0\nOUT", image, 0, 0) == 11  # links über den Rand
    assert run("LDB 0,-1\nOUT", image, 0, 0) == 22  # oben über den Rand
    assert run("LDB -1,-1\nOUT", image, 0, 0) == 33
    assert run("LDB 1,0\nOUT", image, 15, 0) == blank()[0][0]
    image[0][0] = 44
    assert run("LDB 1,0\nOUT", image, 15, 0) == 44  # rechts über den Rand
    assert run("LDB 0,1\nOUT", image, 0, 15) == 44  # unten über den Rand
    assert run("LDB 1,1\nOUT", image, 15, 15) == 44


def test_axes_not_swapped():
    image = blank()
    image[3][7] = 99  # x=7, y=3
    assert run("LDB 0,0\nOUT", image, 7, 3) == 99
    assert run("LDB 2,1\nOUT", image, 5, 2) == 99


def test_render_keeps_input_and_writes_all_pixels():
    image = blank()
    image[5][5] = 10
    copy = [row[:] for row in image]
    result = render(assemble("LDB 0,0\nNOT\nOUT"), image)
    assert image == copy
    assert result[5][5] == 245
    assert result[0][0] == 255


def test_render_reads_only_the_image():
    # Verschieben um 1 nach rechts: jedes Pixel liest den alten linken Nachbarn
    image = blank()
    image[4][4] = 50
    result = render(assemble("LDB -1,0\nOUT"), image)
    assert result[4][5] == 50
    assert result[4][4] == 0


def test_no_out_gives_zero_image():
    image = [[200] * SIZE for _ in range(SIZE)]
    result = render(assemble("LDB 0,0"), image)
    assert result == blank()
