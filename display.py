"""Anzeige: zeichnet das 16x16-Bild als LED-Matrix (Bernstein, additiver Leuchthof)."""

import math

import pygame

from arch.gpu import SIZE, Image

PITCH = 34  # Abstand der LEDs in Pixeln
MARGIN = 30  # Rand der Platine um die Matrix
BOARD = SIZE * PITCH + 2 * MARGIN
STATUS_HEIGHT = 32
WIDTH = BOARD
HEIGHT = BOARD + STATUS_HEIGHT

LED_RADIUS = 12
GLOW_RADIUS = 46
FADE_MS = 120

BACKDROP = (3, 3, 4)
BOARD_COLOR = (10, 11, 13)
TRACE_COLOR = (17, 19, 22)
PAD_COLOR = (30, 32, 34)
FRAME_COLOR = (34, 36, 40)

_lit_images: list[pygame.Surface] = []  # LED-Kern je Helligkeit 0..255
_glow_images: list[pygame.Surface] = []  # Leuchthof je Helligkeit 0..255
_background: pygame.Surface | None = None


def led_center(x: int, y: int) -> tuple[int, int]:
    """Mittelpunkt der LED in Fensterkoordinaten."""
    return MARGIN + x * PITCH + PITCH // 2, MARGIN + y * PITCH + PITCH // 2


def _coverage(radius: float, distance: float) -> float:
    """Weicher Rand (Antialiasing) eines Kreises, 0.0 bis 1.0."""
    return max(0.0, min(1.0, radius - distance + 0.5))


def _make_lit_led() -> pygame.Surface:
    """Eingeschaltete LED bei voller Helligkeit: heller Kern, Bernstein aussen."""
    size = 2 * LED_RADIUS + 2
    surface = pygame.Surface((size, size))
    center = (size - 1) / 2
    for py in range(size):
        for px in range(size):
            distance = math.hypot(px - center, py - center)
            cover = _coverage(LED_RADIUS, distance)
            t = min(1.0, distance / LED_RADIUS)
            core = max(0.0, 1.0 - distance / 6.0) ** 1.5
            red = 255
            green = 150 + 70 * (1 - t) ** 2 + 35 * core - 40 * t**3
            blue = 25 + 190 * core
            edge = 1.0 - 0.45 * t**3
            colour = (
                min(255, red * edge * cover),
                min(255, green * edge * cover),
                min(255, blue * edge * cover),
            )
            surface.set_at((px, py), tuple(int(c) for c in colour))
    return surface


def _make_glow() -> pygame.Surface:
    """Weicher, warmer Leuchthof bei voller Helligkeit."""
    size = 2 * GLOW_RADIUS
    surface = pygame.Surface((size, size))
    center = (size - 1) / 2
    for py in range(size):
        for px in range(size):
            distance = math.hypot(px - center, py - center)
            strength = math.exp(-((distance / (GLOW_RADIUS * 0.45)) ** 2)) * 0.45
            if distance > GLOW_RADIUS - 1:
                strength = 0.0
            surface.set_at(
                (px, py),
                (int(255 * strength), int(140 * strength), int(25 * strength)),
            )
    return surface


def _make_off_lens() -> pygame.Surface:
    """Ausgeschaltete LED: dunkle Linse mit kleinem Glanzpunkt."""
    size = 2 * LED_RADIUS + 2
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (size - 1) / 2
    for py in range(size):
        for px in range(size):
            distance = math.hypot(px - center, py - center)
            cover = _coverage(LED_RADIUS, distance)
            t = min(1.0, distance / LED_RADIUS)
            # dunkle Linse, zum Rand hin etwas heller (Wölbung), ganz aussen ein Ring
            red = 26 + 22 * t**2
            green = 14 + 10 * t**2
            blue = 10 + 7 * t**2
            if t > 0.88:
                red, green, blue = 12, 9, 8
            highlight = math.hypot(px - (center - 4.5), py - (center - 5.0))
            glint = max(0.0, 1.0 - highlight / 2.6) ** 2 * 0.55
            red += (255 - red) * glint
            green += (255 - green) * glint
            blue += (255 - blue) * glint
            surface.set_at((px, py), (int(red), int(green), int(blue), int(255 * cover)))
    return surface


def _make_background() -> pygame.Surface:
    """Platine mit Rahmen, feiner Struktur und den ausgeschalteten LEDs."""
    surface = pygame.Surface((WIDTH, HEIGHT))
    surface.fill(BACKDROP)

    board = pygame.Rect(0, 0, BOARD, BOARD)
    pygame.draw.rect(surface, FRAME_COLOR, board, border_radius=26)
    pygame.draw.rect(surface, BOARD_COLOR, board.inflate(-6, -6), border_radius=23)

    # feine Leiterbahnen zwischen den LED-Reihen und Lötpunkte an den Kreuzungen
    for i in range(SIZE + 1):
        offset = MARGIN + i * PITCH
        pygame.draw.line(surface, TRACE_COLOR, (offset, MARGIN // 2), (offset, BOARD - MARGIN // 2))
        pygame.draw.line(surface, TRACE_COLOR, (MARGIN // 2, offset), (BOARD - MARGIN // 2, offset))
    for i in range(SIZE + 1):
        for j in range(SIZE + 1):
            pygame.draw.circle(surface, PAD_COLOR, (MARGIN + i * PITCH, MARGIN + j * PITCH), 2)

    # Befestigungslöcher in den Ecken
    for cx, cy in ((13, 13), (BOARD - 14, 13), (13, BOARD - 14), (BOARD - 14, BOARD - 14)):
        pygame.draw.circle(surface, FRAME_COLOR, (cx, cy), 5)
        pygame.draw.circle(surface, BACKDROP, (cx, cy), 3)

    lens = _make_off_lens()
    for y in range(SIZE):
        for x in range(SIZE):
            cx, cy = led_center(x, y)
            surface.blit(lens, lens.get_rect(center=(cx, cy)))
    return surface


def _scaled(base: pygame.Surface, level: int) -> pygame.Surface:
    image = base.copy()
    image.fill((level, level, level), special_flags=pygame.BLEND_RGB_MULT)
    return image


def prepare() -> None:
    """Berechnet Hintergrund, LED-Bilder und Leuchthöfe einmal vor."""
    global _background
    if _background is not None:
        return
    lit = _make_lit_led()
    glow = _make_glow()
    _lit_images.extend(_scaled(lit, level) for level in range(256))
    _glow_images.extend(_scaled(glow, level) for level in range(256))
    _background = _make_background()


def draw_matrix(surface: pygame.Surface, levels: Image) -> None:
    """Zeichnet die ganze Matrix mit Helligkeiten von 0 bis 255."""
    prepare()
    assert _background is not None
    surface.blit(_background, (0, 0), (0, 0, WIDTH, BOARD))
    lit: list[tuple[int, int, int]] = []
    for y in range(SIZE):
        for x in range(SIZE):
            level = max(0, min(255, int(levels[y][x])))
            if level:
                cx, cy = led_center(x, y)
                lit.append((cx, cy, level))
    # erst alle Kerne, dann alle Höfe: so überlagern sich die Höfe additiv
    for cx, cy, level in lit:
        image = _lit_images[level]
        surface.blit(image, image.get_rect(center=(cx, cy)), special_flags=pygame.BLEND_RGB_ADD)
    for cx, cy, level in lit:
        image = _glow_images[level]
        surface.blit(image, image.get_rect(center=(cx, cy)), special_flags=pygame.BLEND_RGB_ADD)


def draw_status(surface: pygame.Surface, text: str) -> None:
    """Zeichnet die schlichte Statuszeile unter der Matrix."""
    if not pygame.font.get_init():
        pygame.font.init()
    font = pygame.font.Font(None, 24)
    area = pygame.Rect(0, BOARD, WIDTH, STATUS_HEIGHT)
    surface.fill(BACKDROP, area)
    label = font.render(text, True, (200, 150, 70))
    surface.blit(label, label.get_rect(midleft=(MARGIN, area.centery)))


class Fader:
    """Blendet die angezeigten Helligkeiten weich zum Ziel (nur Anzeige-Effekt)."""

    def __init__(self, levels: Image) -> None:
        self.shown: list[list[float]] = [[float(v) for v in row] for row in levels]
        self.target: Image = [row[:] for row in levels]

    def set_target(self, levels: Image, instant: bool = False) -> None:
        self.target = [row[:] for row in levels]
        if instant:
            self.shown = [[float(v) for v in row] for row in levels]

    def update(self, dt_ms: float) -> Image:
        """Bewegt alle Pixel um dt_ms zum Ziel und gibt die Anzeigewerte zurück."""
        step = 255.0 * dt_ms / FADE_MS
        for y in range(SIZE):
            for x in range(SIZE):
                diff = self.target[y][x] - self.shown[y][x]
                self.shown[y][x] += max(-step, min(step, diff))
        return [[int(round(v)) for v in row] for row in self.shown]
