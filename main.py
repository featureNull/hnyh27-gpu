"""Fenster, Bedienung und LED-Test für das Game of Life auf der Mini-GPU."""

import argparse
import random
import sys
import time
from pathlib import Path

import pygame

import display
from arch.gpu import SIZE, Image, render
from arch.instruction import Instruction
from assembler import AssemblerError, assemble
from compiler import CompileError, compile_source

SHADER_DIR = Path(__file__).resolve().parent / "shaders"
SHADER_FILES = {
    pygame.K_1: "gol.hnyh27.asm",
    pygame.K_2: "invert.hnyh27.asm",
    pygame.K_3: "gol.hnyh27.scipt",
    pygame.K_4: "waves.hnyh27.scipt",
}
GLIDER = [(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)]  # (x, y)
WAVE_SPARKS = [(2, 3), (7, 2), (12, 4), (4, 10), (10, 9), (14, 13)]

FPS = 60
START_SPEED = 8  # Generationen pro Sekunde
MIN_SPEED, MAX_SPEED = 1, 60
LED_STEP_MS = 20
LED_ALL_MS = 600
MAX_STEPS_PER_FRAME = 4


def empty_image() -> Image:
    return [[0] * SIZE for _ in range(SIZE)]


def glider_image() -> Image:
    image = empty_image()
    for x, y in GLIDER:
        image[y + 1][x + 1] = 255
    return image


def load_shader(name: str) -> list[Instruction]:
    """Liest und assembliert einen Shader. Fehler werden mit Dateiname gemeldet."""
    path = SHADER_DIR / name
    try:
        source = path.read_text(encoding="utf-8")
        if path.suffix in {".shader", ".scipt"}:
            source = compile_source(source)
        return assemble(source)
    except (AssemblerError, CompileError) as error:
        print(f"Fehler in {name}: {error}", file=sys.stderr)
        sys.exit(1)
    except OSError as error:
        print(f"Shader {name} kann nicht gelesen werden: {error}", file=sys.stderr)
        sys.exit(1)


class LedTest:
    """Alle LEDs einzeln zeilenweise, danach kurz alle gemeinsam (ohne Überblenden)."""

    def __init__(self) -> None:
        self.index = 0
        self.started = False
        self.step_ms = 0.0
        self.all_ms = 0.0

    def update(self, dt_ms: float) -> Image | None:
        """Gibt die Helligkeiten für dieses Bild zurück, None wenn der Test endet.

        Pro Bild geht es höchstens eine LED weiter, damit keine LED übersprungen wird.
        """
        if self.started and self.index < SIZE * SIZE:
            self.step_ms = min(self.step_ms + dt_ms, 2 * LED_STEP_MS)
            if self.step_ms >= LED_STEP_MS:
                self.step_ms -= LED_STEP_MS
                self.index += 1
        self.started = True
        if self.index >= SIZE * SIZE:
            self.all_ms += dt_ms
            if self.all_ms >= LED_ALL_MS:
                return None
            return [[255] * SIZE for _ in range(SIZE)]
        levels = empty_image()
        levels[self.index // SIZE][self.index % SIZE] = 255
        return levels


class App:
    def __init__(self) -> None:
        self.programs = {name: load_shader(name) for name in SHADER_FILES.values()}
        self.shader = "gol.hnyh27.asm"
        self.image = glider_image()
        self.generation = 0
        self.speed = START_SPEED
        self.paused = False
        self.timer_ms = 0.0
        self.fader = display.Fader(self.image)
        self.led_test: LedTest | None = None
        self.running = True

    def start_led_test(self) -> None:
        self.led_test = LedTest()

    def step(self) -> None:
        self.image = render(self.programs[self.shader], self.image)
        self.generation += 1
        self.fader.set_target(self.image)

    def set_image(self, image: Image) -> None:
        self.image = image
        self.generation = 0
        self.fader.set_target(self.image)

    def handle_key(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            self.running = False
        if self.led_test is not None:
            return
        if key == pygame.K_SPACE:
            self.paused = not self.paused
        elif key == pygame.K_n and self.paused:
            self.step()
        elif key == pygame.K_UP:
            self.speed = min(MAX_SPEED, self.speed + 1)
        elif key == pygame.K_DOWN:
            self.speed = max(MIN_SPEED, self.speed - 1)
        elif key == pygame.K_r:
            self.set_image([[random.choice((0, 255)) for _ in range(SIZE)] for _ in range(SIZE)])
        elif key == pygame.K_c:
            self.set_image(empty_image())
        elif key == pygame.K_g:
            self.set_image(glider_image())
        elif key in SHADER_FILES:
            self.shader = SHADER_FILES[key]
        elif key == pygame.K_t:
            self.start_led_test()

    def handle_click(self, position: tuple[int, int]) -> None:
        if self.led_test is not None:
            return
        x = (position[0] - display.MARGIN) // display.PITCH
        y = (position[1] - display.MARGIN) // display.PITCH
        if 0 <= x < SIZE and 0 <= y < SIZE:
            self.image[y][x] = 0 if self.image[y][x] >= 128 else 255
            self.fader.set_target(self.image)

    def update(self, dt_ms: float) -> Image:
        """Rechnet einen Bildschirm-Frame weiter und gibt die anzuzeigenden Werte zurück."""
        if self.led_test is not None:
            levels = self.led_test.update(dt_ms)
            if levels is not None:
                return levels
            # Test vorbei: Game of Life läuft unverändert weiter
            self.led_test = None
            self.timer_ms = 0.0
            self.fader.set_target(self.image, instant=True)
            return self.fader.update(0)
        if not self.paused:
            self.timer_ms += dt_ms
            interval = 1000.0 / self.speed
            steps = 0
            while self.timer_ms >= interval and steps < MAX_STEPS_PER_FRAME:
                self.timer_ms -= interval
                self.step()
                steps += 1
            if self.timer_ms >= interval:
                self.timer_ms = 0.0
        return self.fader.update(dt_ms)

    def status_text(self) -> str:
        if self.led_test is not None:
            return "LED-Test"
        state = "pausiert" if self.paused else "läuft"
        return (
            f"Shader: {self.shader}   Generation: {self.generation}   "
            f"Tempo: {self.speed}/s   {state}"
        )


def create_app(waves: bool, led_test: bool, *, luanti: bool = False) -> App:
    app = App()
    if waves:
        app.shader = SHADER_FILES[pygame.K_4]
        image = empty_image()
        for x, y in WAVE_SPARKS:
            image[y][x] = 255
        app.set_image(image)
    elif luanti:
        app.shader = SHADER_FILES[pygame.K_3]
    if led_test:
        app.start_led_test()
    return app


def run_pygame(app: App) -> None:
    pygame.init()
    screen = pygame.display.set_mode((display.WIDTH, display.HEIGHT))
    pygame.display.set_caption("Mini-GPU: Game of Life")
    display.prepare()
    clock = pygame.time.Clock()
    while app.running:
        dt_ms = clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                app.running = False
            elif event.type == pygame.KEYDOWN:
                app.handle_key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                app.handle_click(event.pos)
        levels = app.update(dt_ms)
        display.draw_matrix(screen, levels)
        display.draw_status(screen, app.status_text())
        pygame.display.flip()
    pygame.quit()


def run_luanti(
    origin: tuple[int, int, int] | None, waves: bool, led_test: bool, debug: bool,
) -> None:
    from luanti_display import LuantiDisplayError, open_wall

    try:
        with open_wall(origin, waves) as wall:
            if debug:
                pattern = empty_image()
                for x, y in ((0, 0), (1, 0), (2, 0), (0, 1), (SIZE - 1, SIZE - 1)):
                    pattern[y][x] = 255
                print(f"Eckmuster: {wall.draw(pattern)} Blöcke geschrieben.", flush=True)
                time.sleep(2)
                test = LedTest()
                while (levels := test.update(100)) is not None:
                    changed = wall.draw(levels)
                    if changed:
                        print(f"LED-Test: {changed} Blöcke geändert.", flush=True)
                    time.sleep(0.1)
                return

            app = create_app(waves, led_test, luanti=True)
            if not led_test:
                wall.draw(app.image)
            print("Luanti-Simulation läuft. Beenden mit Strg+C.", flush=True)
            previous = time.monotonic()
            while True:
                now = time.monotonic()
                wall.draw(app.update((now - previous) * 1000))
                previous = now
                time.sleep(max(0, 1 / 20 - (time.monotonic() - now)))
    except KeyboardInterrupt:
        print("\nLuanti-Anzeige beendet.", flush=True)
    except LuantiDisplayError as error:
        print(f"Luanti-Anzeige: {error}", file=sys.stderr)
        sys.exit(1)


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(description="16x16-Anzeige der Mini-GPU")
    parser.add_argument("--display", choices=("pygame", "luanti"), default="pygame")
    parser.add_argument("--waves", action="store_true", help="Mit dem Wellen-Shader starten")
    parser.add_argument("--led-test", action="store_true", help="Mit dem LED-Test starten")
    parser.add_argument("--debug-display", action="store_true", help="Luanti ohne Shader testen")
    parser.add_argument(
        "--luanti-origin", nargs=3, type=int, metavar=("X", "Y", "Z"),
        help="Luanti-Koordinaten der linken oberen Ecke",
    )
    args = parser.parse_args(argv)
    if args.display == "luanti":
        if args.debug_display and (args.waves or args.led_test):
            parser.error("--debug-display kann nicht mit --waves oder --led-test kombiniert werden")
        origin = None
        if args.luanti_origin is not None:
            x, y, z = args.luanti_origin
            origin = (x, y, z)
        run_luanti(origin, args.waves, args.led_test, args.debug_display)
    else:
        if args.debug_display or args.luanti_origin is not None:
            parser.error("--debug-display und --luanti-origin benötigen --display luanti")
        run_pygame(create_app(args.waves, args.led_test))


if __name__ == "__main__":
    main(sys.argv[1:])
