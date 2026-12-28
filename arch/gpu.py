"""GPU-Kern: führt ein Shader-Programm pro Pixel aus."""

from .instruction import Instruction, Op

SIZE = 16
Image = list[list[int]]  # Zugriff: image[y][x]


def run_pixel(program: list[Instruction], image: Image, x: int, y: int) -> int:
    """Führt das Programm für ein Pixel aus und gibt dessen neuen Wert zurück."""
    a = 0
    b = 0
    m = [0, 0, 0, 0]
    result = 0
    for instruction in program:
        op = instruction.op
        if op is Op.SEA:
            a = instruction.a1
        elif op is Op.SEB:
            b = instruction.a1
        elif op is Op.LDA:
            a = image[(y + instruction.a2) % SIZE][(x + instruction.a1) % SIZE]
        elif op is Op.LDB:
            b = image[(y + instruction.a2) % SIZE][(x + instruction.a1) % SIZE]
        elif op is Op.STB:
            m[instruction.a1] = b
        elif op is Op.LDM:
            a = m[instruction.a1]
        elif op is Op.SWP:
            a, b = b, a
        elif op is Op.ADD:
            b = (a + b) % 256
        elif op is Op.AND:
            b = a & b
        elif op is Op.OR:
            b = a | b
        elif op is Op.NOT:
            b = 255 - b
        elif op is Op.LT:
            b = instruction.a2 if a < instruction.a1 else 0
        elif op is Op.GT:
            b = instruction.a2 if a > instruction.a1 else 0
        elif op is Op.EQ:
            b = instruction.a2 if a == instruction.a1 else 0
        elif op is Op.OUT:
            result = b
    return result


def render(program: list[Instruction], image: Image) -> Image:
    """Berechnet das ganze Bild neu. Das Eingabebild bleibt unverändert."""
    buffer = [[0] * SIZE for _ in range(SIZE)]
    for y in range(SIZE):
        for x in range(SIZE):
            buffer[y][x] = run_pixel(program, image, x, y)
    return buffer
