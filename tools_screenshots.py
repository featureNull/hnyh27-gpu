"""Erzeugt Screenshots für die Dokumentation (headless)."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from pathlib import Path

import pygame

import display
import main

OUT = Path(__file__).resolve().parent / "docs" / "img"


def shot(screen: pygame.Surface, app: main.App, name: str, levels=None) -> None:
    if levels is None:
        levels = app.fader.update(0)
    display.draw_matrix(screen, levels)
    display.draw_status(screen, app.status_text())
    pygame.image.save(screen, str(OUT / name))


def main_() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pygame.init()
    screen = pygame.display.set_mode((display.WIDTH, display.HEIGHT))
    app = main.App()
    app.handle_key(pygame.K_r)
    app.update(1000 / 60 * 10)
    for _ in range(8):
        app.update(125)
    for _ in range(10):
        app.update(16)
    shot(screen, app, "gol_random.png")
    app.handle_key(pygame.K_g)
    for _ in range(30):
        app.update(16)
    shot(screen, app, "gol_glider.png")
    app.handle_key(pygame.K_2)
    app.handle_key(pygame.K_SPACE)
    app.handle_key(pygame.K_n)
    for _ in range(20):
        app.update(16)
    shot(screen, app, "invert.png")
    app.handle_key(pygame.K_2)
    app.shader = "gol.hnyh27.asm"
    app.paused = False
    app.handle_key(pygame.K_t)
    for _ in range(40):
        levels = app.update(1000 / 60)
    shot(screen, app, "led_test.png", levels)
    pygame.quit()


if __name__ == "__main__":
    main_()
