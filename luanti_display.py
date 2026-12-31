"""Schreibt GPU-Anzeigewerte als Blockwand in eine lokale Luanti-Testwelt."""

import time
from collections.abc import Callable, Generator
from contextlib import contextmanager

from arch.gpu import Image, SIZE

Position = tuple[int, int, int]
Block = tuple[Position, str]
WAVE_PALETTE = (
    "wool:black", "wool:brown", "wool:red", "wool:orange", "wool:yellow", "wool:white",
)
BINARY_PALETTE = (WAVE_PALETTE[0], WAVE_PALETTE[-1])
PLAYER_ALREADY_CONNECTED = 8  # Luanti access-denied reason code

# Szene: Der Spieler steht auf Gras und schaut nach Norden (+Z).
# Luanti ist linkshändig, deshalb liegt +X (Osten) dabei rechts.
BOT_PREFIX = "hnyh27-"
SCENE_GROUND = 4  # Grasoberfläche, knapp über dem Meeresspiegel y=1
SCENE_DISTANCE = 22  # Abstand Spieler -> Bildschirm
SCENE_SKY = 300  # bis hierher wird über der Szene altes Gelände entfernt
SCENE_EMERGE_TIMEOUT = 120.0
SCENE_NODES = (
    "default:dirt_with_grass", "default:dirt", "default:stone", "default:sand",
    "default:water_source", "default:snowblock", "default:steelblock",
)
SCENE_AREA_LUA = """
local S = {cx = %d, cz = %d, ground = %d, distance = %d, size = %d, sky = %d}
local G, CX, CZ, DIST, SIZE = S.ground, S.cx, S.cz, S.distance, S.size
local p1 = {x = CX - 110, y = -16, z = CZ - 30}
local p2 = {x = CX + 190, y = S.sky, z = CZ + 150}
"""
SCENE_LUA = """
local WATER_LEVEL, BEACH, SEABED = 1, 30, -8
local id = minetest.get_content_id
local AIR, GRASS, DIRT, STONE = id("air"), id("default:dirt_with_grass"), id("default:dirt"), id("default:stone")
local SAND, WATER, SNOW = id("default:sand"), id("default:water_source"), id("default:snowblock")
local FRAME = id("default:steelblock")
local PLANTS = {}
for i = 1, 5 do
  if minetest.registered_nodes["default:grass_" .. i] then PLANTS[#PLANTS + 1] = id("default:grass_" .. i) end
end

local function mountain(u, v, mu, mv, radius, peak)
  local d = math.sqrt((u - mu) ^ 2 + (v - mv) ^ 2) / radius
  if d >= 1 then return 0 end
  return peak * (1 - d) ^ 1.3
end

-- Durchgehender Kamm am hinteren Rand verdeckt das Gelände der Welt hinter der Szene.
local function ridge(u, v)
  if v < 95 then return 0 end
  local t = math.min(1, (v - 95) / 40)
  return (68 + 10 * math.sin(u * 0.07) + 6 * math.sin(u * 0.19 + 1)) * t ^ 1.5
end

local function height(u, v)
  local h = G
  if u > BEACH then h = math.max(SEABED, G - math.floor((u - BEACH) / 2)) end
  local m = math.max(mountain(u, v, -50, 85, 45, 50), mountain(u, v, -18, 110, 35, 38),
                     mountain(u, v, -85, 60, 30, 32), ridge(u, v))
  if m > 0 then
    m = m + 2 * math.sin(u * 0.35) * math.cos(v * 0.3) * math.min(1, m / 6)
    h = math.max(h, G + math.floor(m))
  end
  return h
end

local function noise(x, z)
  local s = math.sin(x * 12.9898 + z * 78.233) * 43758.5453
  return s - math.floor(s)
end

local wall_x1, wall_x2, wall_z = CX - SIZE / 2 - 1, CX + SIZE / 2, CZ + DIST
-- In Scheiben entlang Z bauen, damit der VoxelManip-Speicher klein bleibt.
-- Jede Säule wird bis p2.y beschrieben; darüber liegende alte Berggipfel verschwinden so mit.
for z1 = p1.z, p2.z, 16 do
  local z2 = math.min(z1 + 15, p2.z)
  local vm = VoxelManip()
  local emin, emax = vm:read_from_map({x = p1.x, y = p1.y, z = z1}, {x = p2.x, y = p2.y, z = z2})
  local area = VoxelArea:new{MinEdge = emin, MaxEdge = emax}
  local data = vm:get_data()
  for z = z1, z2 do
    for x = p1.x, p2.x do
      local u, v = x - CX, z - CZ
      local h = height(u, v)
      local snowline = G + 22 + math.floor(3 * math.sin(u * 0.21 + v * 0.17))
      local top, under = GRASS, DIRT
      if h <= G and u > BEACH - 4 then top, under = SAND, SAND
      elseif h >= snowline then top, under = SNOW, STONE
      elseif h >= G + 8 then top, under = STONE, STONE end
      local vi = area:index(x, p1.y, z)
      for y = p1.y, p2.y do
        local n = STONE
        if y > h then n = y <= WATER_LEVEL and WATER or AIR
        elseif y == h then n = top
        elseif y >= h - 2 then n = under end
        data[vi] = n
        vi = vi + area.ystride
      end
      local near_wall = x >= wall_x1 and x <= wall_x2 and math.abs(z - wall_z) <= 1
      if top == GRASS and #PLANTS > 0 and not near_wall and noise(x, z) < 0.12 then
        data[area:index(x, h + 1, z)] = PLANTS[1 + math.floor(noise(z, x) * #PLANTS)]
      end
    end
  end

  -- Bildschirmrahmen mit Rückwand; die Fläche dazwischen beschreibt die Anzeige.
  for y = G + 1, G + SIZE + 2 do
    for x = wall_x1, wall_x2 do
      if wall_z + 1 >= z1 and wall_z + 1 <= z2 then data[area:index(x, y, wall_z + 1)] = FRAME end
      local edge = x == wall_x1 or x == wall_x2 or y == G + 1 or y == G + SIZE + 2
      if edge and wall_z >= z1 and wall_z <= z2 then data[area:index(x, y, wall_z)] = FRAME end
    end
  end

  vm:set_data(data)
  vm:write_to_map(true)
end
minetest.set_timeofday(0.5)
return true
"""


class LuantiDisplayError(RuntimeError):
    pass


def block_position(origin: Position, x: int, y: int) -> Position:
    return origin[0] + x, origin[1] - y, origin[2]


class Wall:
    def __init__(
        self, origin: Position, palette: tuple[str, ...], write: Callable[[list[Block]], None],
    ) -> None:
        self.origin = origin
        self.palette = palette
        self.write = write
        self.previous: list[str] = []

    def draw(self, levels: Image) -> int:
        last = len(self.palette) - 1
        frame = [self.palette[(value * last + 127) // 255] for row in levels for value in row]
        changes = [
            (block_position(self.origin, i % SIZE, i // SIZE), name)
            for i, name in enumerate(frame)
            if not self.previous or self.previous[i] != name
        ]
        if changes:
            self.write(changes)
            self.previous = frame
        return len(changes)


def scene_wall_origin(cx: int, cz: int) -> Position:
    return cx - SIZE // 2, SCENE_GROUND + SIZE + 1, cz + SCENE_DISTANCE


def build_scene(connection, player) -> Position:
    """Baut Landschaft und Bildschirmrahmen und stellt den Spieler davor."""
    import miney

    pos = player.position
    cx, cz = round(pos.x), round(pos.z)
    area = SCENE_AREA_LUA % (cx, cz, SCENE_GROUND, SCENE_DISTANCE, SIZE, SCENE_SKY)
    lua = connection.lua
    # Noch nie besuchte Gebiete muss die Mapgen erst erzeugen, sonst überschreibt sie die Szene später.
    lua.run(area + """
        scene_pending = true
        minetest.emerge_area(p1, p2, function(_, _, remaining)
            if remaining == 0 then scene_pending = false end
        end)
    """)
    deadline = time.monotonic() + SCENE_EMERGE_TIMEOUT
    while lua.run("return scene_pending"):
        if time.monotonic() > deadline:
            raise LuantiDisplayError("Luanti hat das Gebiet für die Szene nicht rechtzeitig erzeugt.")
        time.sleep(0.2)
    lua.run(area + SCENE_LUA, timeout=120)

    origin = scene_wall_origin(cx, cz)
    center_x = cx - 0.5
    player.move(
        destination=miney.Point(center_x, SCENE_GROUND + 0.5, cz),
        look_at=miney.Point(center_x, origin[1] - (SIZE - 1) / 2, origin[2]),
    )
    return origin


@contextmanager
def open_wall(origin: Position | None, waves: bool = False) -> Generator[Wall, None, None]:
    try:
        import miney
    except ModuleNotFoundError as error:
        if error.name != "miney":
            raise
        raise LuantiDisplayError(
            "Miney fehlt. Installiere es mit: python -m pip install -r requirements.txt"
        ) from error

    palette = WAVE_PALETTE if waves else BINARY_PALETTE
    try:
        with miney.Luanti(playername=f"{BOT_PREFIX}display", autostart=False) as connection:
            nodes = connection.nodes
            missing = set((*palette, *SCENE_NODES)).difference(nodes.names)
            if missing:
                raise LuantiDisplayError(
                    f"Benötigte Blöcke fehlen: {', '.join(sorted(missing))}. Verwende Minetest Game."
                )
            if origin is None:
                # Eigene Hilfsverbindungen (hnyh27-*) sind keine Spieler.
                players = [player for player in connection.players if not player.name.startswith(BOT_PREFIX)]
                if len(players) != 1:
                    raise LuantiDisplayError(
                        "Öffne die lokale Testwelt als einzelner Spieler oder gib --luanti-origin X Y Z an."
                    )
                print("Baue die Szene um den Bildschirm ...", flush=True)
                origin = build_scene(connection, players[0])
                corner = block_position(origin, SIZE - 1, SIZE - 1)
            else:
                corner = block_position(origin, SIZE - 1, SIZE - 1)
                existing = nodes.get((miney.Point(*origin), miney.Point(*corner)))
                if not isinstance(existing, list) or len(existing) != SIZE * SIZE:
                    raise LuantiDisplayError("Miney hat keine vollständige 16x16-Blockwand zurückgegeben.")
                occupied = next((node for node in existing if node.name not in ("air", *WAVE_PALETTE)), None)
                if occupied is not None:
                    raise LuantiDisplayError(
                        f"Wandfläche nicht frei: {occupied.name} bei {(occupied.x, occupied.y, occupied.z)}. "
                        "Wähle eine freie, bereits geladene Fläche mit --luanti-origin X Y Z."
                    )

            def write(blocks: list[Block]) -> None:
                nodes.set([miney.Node(*pos, name=name) for pos, name in blocks])

            # Vor dem ersten Bild einen Block setzen und die Verbindung per Rücklesen prüfen.
            write([(origin, palette[0])])
            probe = nodes.get(miney.Point(*origin))
            if not isinstance(probe, miney.Node) or probe.name != palette[0]:
                raise LuantiDisplayError(f"Der Testblock bei {origin} konnte nicht bestätigt werden.")

            print(
                f"Luanti verbunden ({connection.server}:{connection.port}). "
                f"Wand: {origin} bis {corner}; Vorderseite auf der Seite mit kleinerem Z.",
                flush=True,
            )
            yield Wall(origin, palette, write)
    except (
        miney.AuthenticationError, miney.DataError, miney.LuaError, miney.LuaResultTimeout,
        miney.LuantiConnectionError, miney.LuantiPermissionError, miney.LuantiTimeoutError,
        miney.MineyRunError, miney.PlayerOffline, OSError,
    ) as error:
        if isinstance(error, miney.LuantiConnectionError) and error.reason_code == PLAYER_ALREADY_CONNECTED:
            raise LuantiDisplayError(
                "Eine Luanti-Anzeige ist bereits verbunden. Beende die laufende Python-Anzeige "
                "(Strg+C im Terminal oder Debugger stoppen), warte nach einem erzwungenen Stopp "
                "kurz und starte erneut. Luanti selbst kann geöffnet bleiben."
            ) from error
        raise LuantiDisplayError(
            f"{error}\nPrüfe die lokale Testwelt und den Miney-Mod mit: miney check"
        ) from error
