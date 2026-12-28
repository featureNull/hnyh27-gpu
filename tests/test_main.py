import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
import pytest

import main
from arch.gpu import SIZE


@pytest.fixture(autouse=True, scope="module")
def pygame_session():
    pygame.init()
    yield
    pygame.quit()


def lit_positions(levels) -> list[tuple[int, int]]:
    return [(x, y) for y in range(SIZE) for x in range(SIZE) if levels[y][x] == 255]


def test_led_test_order_at_60_fps():
    test = main.LedTest()
    seen: list[tuple[int, int]] = []
    frames = 0
    while (levels := test.update(1000 / 60)) is not None:
        frames += 1
        positions = lit_positions(levels)
        if len(positions) == 1:
            if not seen or seen[-1] != positions[0]:
                seen.append(positions[0])
        else:
            assert len(positions) == SIZE * SIZE
    assert seen == [(x, y) for y in range(SIZE) for x in range(SIZE)]
    assert 256 * 1000 / 60 * 0.9 < frames * 1000 / 60 < 256 * 25 + 1000


def test_led_test_pauses_game_and_resumes():
    app = main.App()
    before = [row[:] for row in app.image]
    app.handle_key(pygame.K_t)
    for _ in range(200):
        app.update(1000 / 60)
    assert app.image == before and app.generation == 0
    while app.led_test is not None:
        app.update(1000 / 60)
    assert app.image == before
    app.update(1000)
    assert app.generation > 0


def test_pause_step_speed_and_toggle():
    app = main.App()
    app.handle_key(pygame.K_n)  # nur bei Pause
    assert app.generation == 0
    app.handle_key(pygame.K_SPACE)
    app.handle_key(pygame.K_n)
    assert app.generation == 1 and app.paused
    for _ in range(100):
        app.handle_key(pygame.K_UP)
    assert app.speed == 60
    for _ in range(100):
        app.handle_key(pygame.K_DOWN)
    assert app.speed == 1
    app.handle_click((main.display.MARGIN + 3, main.display.MARGIN + 3))
    first = app.image[0][0]
    app.handle_click((main.display.MARGIN + 3, main.display.MARGIN + 3))
    assert {first, app.image[0][0]} == {0, 255}


def test_shader_error_is_reported(tmp_path, monkeypatch, capsys):
    (tmp_path / "bad.asm").write_text("OUT\nFOO\n", encoding="utf-8")
    monkeypatch.setattr(main, "SHADER_DIR", tmp_path)
    with pytest.raises(SystemExit):
        main.load_shader("bad.asm")
    assert "bad.asm" in capsys.readouterr().err


def test_compile_error_is_reported_with_filename(tmp_path, monkeypatch, capsys):
    (tmp_path / "bad.scipt").write_text("code:\nresult = unknown;", encoding="utf-8")
    monkeypatch.setattr(main, "SHADER_DIR", tmp_path)
    with pytest.raises(SystemExit):
        main.load_shader("bad.scipt")
    assert "bad.scipt" in capsys.readouterr().err


def test_key_three_selects_compiled_shader():
    app = main.App()
    app.handle_key(pygame.K_3)
    assert app.shader == "gol.hnyh27.scipt"


def test_key_four_selects_wave_shader():
    app = main.App()
    app.handle_key(pygame.K_4)
    assert app.shader == "waves.hnyh27.scipt"


def test_wave_start_option(monkeypatch):
    app = main.App()
    monkeypatch.setattr(main, "App", lambda: app)
    monkeypatch.setattr(main.display, "prepare", lambda: None)
    monkeypatch.setattr(main.display, "draw_matrix", lambda *args: None)
    monkeypatch.setattr(main.display, "draw_status", lambda *args: None)
    monkeypatch.setattr(pygame.event, "get", lambda: [pygame.event.Event(pygame.QUIT)])
    main.main(["--waves"])
    assert app.shader == "waves.hnyh27.scipt"
    assert set(lit_positions(app.image)) == set(main.WAVE_SPARKS)
    assert len(lit_positions(app.image)) > 1
