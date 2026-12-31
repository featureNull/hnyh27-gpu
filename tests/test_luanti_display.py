import sys
from contextlib import contextmanager

import pytest

import luanti_display
import main
from arch.gpu import SIZE


def test_wall_writes_full_frame_then_only_changed_blocks():
    batches: list[list[luanti_display.Block]] = []
    dark, light = luanti_display.BINARY_PALETTE
    wall = luanti_display.Wall((4, 25, -8), (dark, light), batches.append)
    frame = main.empty_image()
    frame[0][0] = 128
    frame[-1][-1] = 127

    assert wall.draw(frame) == SIZE * SIZE
    assert len(batches) == 1
    assert len({pos for pos, _ in batches[0]}) == SIZE * SIZE
    assert batches[0][0] == ((4, 25, -8), light)
    assert batches[0][-1] == ((19, 10, -8), dark)
    assert wall.draw(frame) == 0
    frame[3][9] = 255
    assert wall.draw(frame) == 1
    assert batches[1:] == [[((13, 22, -8), light)]]


def test_wave_levels_use_distinct_blocks_and_ignore_same_color():
    batches: list[list[luanti_display.Block]] = []
    palette = luanti_display.WAVE_PALETTE
    wall = luanti_display.Wall((0, 20, 0), palette, batches.append)
    frame = main.empty_image()
    frame[0][:6] = [0, 51, 102, 153, 204, 255]
    wall.draw(frame)
    assert tuple(name for _, name in batches[0][:6]) == palette
    frame[0][1] = 50
    assert wall.draw(frame) == 0


def test_display_debug_runs_every_pixel_without_app_or_pygame(monkeypatch, capsys):
    positions: list[list[tuple[int, int]]] = []

    class DebugWall:
        def draw(self, frame):
            lit = [(x, y) for y, row in enumerate(frame) for x, value in enumerate(row) if value]
            positions.append(lit)
            return len(lit)

    @contextmanager
    def open_wall(origin, waves):
        assert origin == (3, 20, -25)
        assert not waves
        yield DebugWall()

    def unexpected(*args):
        pytest.fail("Der Display-Debug darf weder App noch Pygame starten")

    monkeypatch.setattr(luanti_display, "open_wall", open_wall)
    monkeypatch.setattr(main, "create_app", unexpected)
    monkeypatch.setattr(main.pygame, "init", unexpected)
    monkeypatch.setattr(main.time, "sleep", lambda _: None)
    main.main(["--display", "luanti", "--debug-display", "--luanti-origin", "3", "20", "-25"])

    assert positions[0] == [(0, 0), (1, 0), (2, 0), (0, 1), (15, 15)]
    assert positions[1:257] == [[(x, y)] for y in range(SIZE) for x in range(SIZE)]
    assert positions[257:] and all(len(frame) == SIZE * SIZE for frame in positions[257:])
    assert "Eckmuster" in capsys.readouterr().out


def test_luanti_live_sends_initial_and_updated_gpu_frame(monkeypatch, capsys):
    frames = []

    class LiveWall:
        def draw(self, frame):
            frames.append(frame)

    @contextmanager
    def open_wall(origin, waves):
        assert origin is None and not waves
        yield LiveWall()

    def stop(_):
        raise KeyboardInterrupt

    times = iter((0.0, 0.15, 0.16))
    monkeypatch.setattr(luanti_display, "open_wall", open_wall)
    monkeypatch.setattr(main.time, "monotonic", lambda: next(times))
    monkeypatch.setattr(main.time, "sleep", stop)
    main.main(["--display", "luanti"])

    initial = main.glider_image()
    next_frame = main.render(main.load_shader("gol.hnyh27.scipt"), initial)
    assert next_frame != initial
    assert frames == [initial, next_frame]
    assert "beendet" in capsys.readouterr().out


def test_missing_miney_has_actionable_error(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "miney", None)
    with pytest.raises(SystemExit) as error:
        main.main(["--display", "luanti", "--debug-display"])
    assert error.value.code == 1
    assert "pip install -r requirements.txt" in capsys.readouterr().err


def test_duplicate_miney_login_tells_user_to_stop_existing_display(monkeypatch, capsys):
    import miney

    def already_connected(**kwargs):
        raise miney.LuantiConnectionError("Another client is already connected", reason_code=8)

    monkeypatch.setattr(miney, "Luanti", already_connected)
    with pytest.raises(SystemExit) as error:
        main.main(["--display", "luanti", "--debug-display"])
    assert error.value.code == 1
    message = capsys.readouterr().err
    assert "Beende die laufende Python-Anzeige" in message
    assert "miney check" not in message
