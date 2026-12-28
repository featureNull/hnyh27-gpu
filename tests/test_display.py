import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
import pytest

import display
from arch.gpu import SIZE


@pytest.fixture(scope="module")
def surface():
    pygame.init()
    yield pygame.Surface((display.WIDTH, display.HEIGHT))
    pygame.quit()


def brightness(surface: pygame.Surface, position: tuple[int, int]) -> int:
    r, g, b, _ = surface.get_at(position)
    return r + g + b


def test_each_led_is_brightest_at_its_own_center(surface):
    centers = {(x, y): display.led_center(x, y) for y in range(SIZE) for x in range(SIZE)}
    for (x, y), center in centers.items():
        levels = [[0] * SIZE for _ in range(SIZE)]
        levels[y][x] = 255
        display.draw_matrix(surface, levels)
        own = brightness(surface, center)
        for other, position in centers.items():
            if other != (x, y):
                assert own > brightness(surface, position), f"LED {(x, y)} gegen {other}"


def test_fader_blends_in_about_120_ms():
    black = [[0] * SIZE for _ in range(SIZE)]
    white = [[255] * SIZE for _ in range(SIZE)]
    fader = display.Fader(black)
    fader.set_target(white)
    assert 120 <= fader.update(60)[0][0] <= 135
    assert fader.update(60)[5][5] == 255
    fader.set_target(black, instant=True)
    assert fader.update(0) == black
