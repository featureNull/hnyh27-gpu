import random
from pathlib import Path

from assembler import assemble
from arch.gpu import SIZE, Image, render, run_pixel
from compiler import compile_source

SHADERS = Path(__file__).resolve().parent.parent / "shaders"
GOL_ASM = assemble((SHADERS / "gol.hnyh27.asm").read_text(encoding="utf-8"))
GOL_SOURCE = compile_source(
    (SHADERS / "gol.hnyh27.scipt").read_text(encoding="utf-8")
)
GOL = assemble(GOL_SOURCE)
INVERT = assemble((SHADERS / "invert.hnyh27.asm").read_text(encoding="utf-8"))
INVERT_SOURCE = assemble(compile_source("code:\nresult = ~pixel(0,0);"))
WAVES = assemble(compile_source((SHADERS / "waves.hnyh27.scipt").read_text(encoding="utf-8")))

GLIDER = [(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)]  # (x, y)


def reference_step(image: Image) -> Image:
    """Unabhängige Umsetzung von Game of Life auf dem Torus (ab 128 lebendig)."""
    result = [[0] * SIZE for _ in range(SIZE)]
    for y in range(SIZE):
        for x in range(SIZE):
            neighbours = 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if (dx, dy) != (0, 0):
                        if image[(y + dy) % SIZE][(x + dx) % SIZE] >= 128:
                            neighbours += 1
            alive = image[y][x] >= 128
            if neighbours == 3 or (alive and neighbours == 2):
                result[y][x] = 255
    return result


def blank() -> Image:
    return [[0] * SIZE for _ in range(SIZE)]


def random_image(rng: random.Random) -> Image:
    return [[rng.choice((0, 255)) for _ in range(SIZE)] for _ in range(SIZE)]


def life_image(cells: list[tuple[int, int]]) -> Image:
    image = blank()
    for x, y in cells:
        image[y][x] = 255
    return image


def check_neighbourhoods(
    program, cx: int, cy: int, alive_range, dead_range, seed: int
) -> None:
    rng = random.Random(seed)
    offsets = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    for mask in range(512):
        image = blank()
        for bit, (dx, dy) in enumerate(offsets):
            low, high = alive_range if mask >> bit & 1 else dead_range
            image[(cy + dy) % SIZE][(cx + dx) % SIZE] = rng.randint(low, high)
        assert render(program, image) == reference_step(image), f"Belegung {mask}"


def test_all_neighbourhoods_center():
    check_neighbourhoods(GOL, 8, 8, (128, 255), (0, 127), seed=1)


def test_all_neighbourhoods_corner():
    check_neighbourhoods(GOL, 0, 0, (128, 255), (0, 127), seed=2)


def test_threshold_127_and_128():
    check_neighbourhoods(GOL, 8, 8, (128, 128), (127, 127), seed=3)
    check_neighbourhoods(GOL, 0, 0, (128, 128), (127, 127), seed=4)


def test_compiled_shader_neighbourhoods_match_reference_and_assembly():
    for cx, cy, seed in ((8, 8, 51), (0, 0, 52)):
        rng = random.Random(seed)
        offsets = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
        for mask in range(512):
            image = blank()
            for bit, (dx, dy) in enumerate(offsets):
                image[(cy + dy) % SIZE][(cx + dx) % SIZE] = (
                    rng.randint(128, 255) if mask >> bit & 1 else rng.randint(0, 127)
                )
            result = render(GOL, image)
            assert result == reference_step(image), f"Belegung {mask}"
            assert result == render(GOL_ASM, image), f"Unterschied bei Belegung {mask}"


def test_random_images_50_generations():
    rng = random.Random(42)
    for _ in range(20):
        gpu_image = random_image(rng)
        expected = [row[:] for row in gpu_image]
        for generation in range(50):
            gpu_image = render(GOL, gpu_image)
            expected = reference_step(expected)
            assert gpu_image == expected, f"Generation {generation + 1}"


def test_compiled_shader_matches_assembly_for_random_generations():
    rng = random.Random(142)
    for _ in range(20):
        shader_image = random_image(rng)
        assembly_image = [row[:] for row in shader_image]
        for _ in range(50):
            shader_image = render(GOL, shader_image)
            assembly_image = render(GOL_ASM, assembly_image)
            assert shader_image == assembly_image


def test_blinker_period_2():
    start = life_image([(5, 4), (5, 5), (5, 6)])
    once = render(GOL, start)
    assert once != start
    assert render(GOL, once) == start


def test_glider_returns_after_64_generations():
    start = life_image(GLIDER)
    image = start
    for _ in range(64):
        image = render(GOL, image)
    assert image == start
    assert render(GOL, start) != start


def test_invert_twice_is_identity():
    rng = random.Random(7)
    image = [[rng.randint(0, 255) for _ in range(SIZE)] for _ in range(SIZE)]
    inverted = render(INVERT, image)
    assert inverted != image
    assert render(INVERT, inverted) == image


def test_compiled_invert_matches_assembly():
    rng = random.Random(8)
    image = [[rng.randint(0, 255) for _ in range(SIZE)] for _ in range(SIZE)]
    assert render(INVERT_SOURCE, image) == render(INVERT, image)


def test_waves_all_pixel_values_and_neighbour_patterns():
    offsets = [(0, -1), (-1, 0), (1, 0), (0, 1)]
    for x, y in ((8, 8), (0, 0)):
        image = blank()
        image[(y + 1) % SIZE][(x + 1) % SIZE] = 255
        for mask in range(16):
            for bit, (dx, dy) in enumerate(offsets):
                image[(y + dy) % SIZE][(x + dx) % SIZE] = 255 if mask & (1 << bit) else 254
            for value in range(256):
                image[y][x] = value
                expected = (255 if mask else 0) if value == 0 else (value - 51) % 256
                assert run_pixel(WAVES, image, x, y) == expected


def test_wave_propagates_and_fades():
    image = blank()
    image[0][0] = 255
    image = render(WAVES, image)
    assert image[0][0] == 204
    assert image[0][1] == image[1][0] == image[0][SIZE - 1] == image[SIZE - 1][0] == 255
    assert image[1][1] == 0
    image = render(WAVES, image)
    assert image[0][0] == 153
    assert image[0][1] == 204
    assert image[1][1] == 255
