# -*- coding: utf-8 -*-
"""Генерация мира: биомы шумом, объекты, деревня, входы в пещеры, арены боссов,
и отдельные уровни пещер (клеточный автомат). Чистый Python, без pygame."""
import math
import random

from game import data

TILE = 32
OVERWORLD_W = OVERWORLD_H = 260      # тайлов (мир конечный: остров в море)
SHORE_STEPS = 720
CAVE_W = CAVE_H = 96


# --------------------------------------------------------------- шум
class Noise(object):
    """Простой value-noise с бикубическим сглаживанием (без внешних зависимостей)."""

    def __init__(self, seed=0, scale=24.0):
        self.seed = seed
        self.scale = scale

    def _h(self, x, y):
        n = x * 374761393 + y * 668265263 + self.seed * 1442695040888963407
        n = (n ^ (n >> 13)) * 1274126177
        n = n ^ (n >> 16)
        return (n % 100000) / 100000.0

    def _smooth(self, a, b, t):
        t = t * t * (3 - 2 * t)
        return a + (b - a) * t

    def at(self, x, y):
        fx, fy = x / self.scale, y / self.scale
        x0, y0 = int(math.floor(fx)), int(math.floor(fy))
        tx, ty = fx - x0, fy - y0
        v00, v10 = self._h(x0, y0), self._h(x0 + 1, y0)
        v01, v11 = self._h(x0, y0 + 1), self._h(x0 + 1, y0 + 1)
        return self._smooth(self._smooth(v00, v10, tx), self._smooth(v01, v11, tx), ty)

    def fbm(self, x, y, octaves=3):
        v, amp, norm, sc = 0.0, 1.0, 0.0, 1.0
        for _ in range(octaves):
            v += amp * Noise(self.seed + int(sc * 17), self.scale / sc).at(x, y)
            norm += amp
            amp *= .5
            sc *= 2.0
        return v / norm


# --------------------------------------------------------------- структуры
class Static(object):
    """Статический объект мира (дерево, камень, постройка, сундук, грядка...)."""
    __slots__ = ("kind", "sprite", "tx", "ty", "hp", "solid", "data")

    def __init__(self, kind, sprite, tx, ty, hp=10, solid=False, extra=None):
        self.kind = kind
        self.sprite = sprite
        self.tx, self.ty = tx, ty
        self.hp = hp
        self.solid = solid
        self.data = extra or {}

    @property
    def x(self):
        return self.tx * TILE + TILE // 2

    @property
    def y(self):
        return self.ty * TILE + TILE // 2

    def to_dict(self):
        return {"kind": self.kind, "sprite": self.sprite, "tx": self.tx, "ty": self.ty,
                "hp": self.hp, "solid": self.solid, "data": self.data}


SOLID_KINDS = {"tree", "rock", "building", "chest", "wall", "cave_entrance", "crystal"}


def _static_for_prop(prop, tx, ty):
    """Создаёт Static по имени спрайта флоры."""
    if prop in data.HARVESTABLES:
        tool, hp, drops, remains = data.HARVESTABLES[prop]
        if prop.startswith("tree_"):
            kind = "tree"
        elif prop.startswith("rock_"):
            kind = "rock"
        elif prop.startswith("crystal"):
            kind = "crystal"
        elif prop.startswith(("bush", "grass", "flower", "reed", "bones", "stump")):
            kind = "plant"
        else:
            kind = "plant"
        return Static(kind, "flora/" + prop, tx, ty, hp, kind in SOLID_KINDS,
                      {"tool": tool, "drops": drops, "remains": remains})
    return Static("plant", "flora/" + prop, tx, ty, 4, False,
                  {"tool": "hand", "drops": [], "remains": None})


def biome_at(nt, nm, dist_center, farm_r=26.0):
    """Биом по шуму температуры (nt) и влажности (nm). Центр карты — всегда ферма."""
    if dist_center < farm_r:
        return "farm"
    if nt < .40:
        return "winter"
    if nt > .60:
        return "jungle" if nm > .50 else "desert"
    if nm > .62:
        return "swamp"
    if nm < .40:
        return "farm"
    return "forest"


class Level(object):
    """Уровень: сетка тайлов + статики + метаданные (биом каждой клетки)."""

    def __init__(self, w, h, name="overworld"):
        self.w, self.h = w, h
        self.name = name
        self.floor = [[0] * w for _ in range(h)]        # индекс тайла в self.tilenames
        self.biome = [["farm"] * w for _ in range(h)]
        self.blocked = [[False] * w for _ in range(h)]  # стены пещер и т.п.
        self.tilenames = []
        self.statics = {}          # (tx,ty) -> Static
        self.spawn = (w // 2, h // 2)
        self.boss_spots = []       # [(boss_key, tx, ty)]
        self.cave_links = []       # [(tx, ty, cave_index)]
        self.up_link = None        # для пещер: (tx, ty)
        self.mob_budget = 95
        self.center = (w // 2, h // 2)
        self.radius = min(w, h) * .47      # радиус острова (для надземного мира)
        self.shore = None                  # [радиус берега по углу] — кромка мира
        self.pen = None                    # (tx, ty, w, h) — загон для скота
        self.market = []                   # [(tx, ty)] — прилавки, где торгуют NPC

    # ---- остров ----
    def shore_at(self, ang):
        if not self.shore:
            return self.radius
        return self.shore[int(ang / math.tau * len(self.shore)) % len(self.shore)]

    def danger(self, tx, ty):
        """0 у деревни, 1 у самого берега — по этому растёт уровень мобов."""
        cx, cy = self.center
        d = math.hypot(tx - cx, ty - cy)
        return max(0.0, min(1.0, (d - self.radius * .16) / max(1.0, self.radius * .84)))

    def on_land(self, tx, ty):
        if not (0 <= tx < self.w and 0 <= ty < self.h):
            return False
        cx, cy = self.center
        d = math.hypot(tx - cx, ty - cy)
        if self.shore is None:
            return True
        return d <= self.shore_at(math.atan2(ty - cy, tx - cx) % math.tau)

    # ---- служебное ----
    def tile_index(self, name):
        if name not in self.tilenames:
            self.tilenames.append(name)
        return self.tilenames.index(name)

    def add(self, st):
        if (st.tx, st.ty) not in self.statics and 0 <= st.tx < self.w and 0 <= st.ty < self.h:
            self.statics[(st.tx, st.ty)] = st
            return True
        return False

    def free(self, tx, ty):
        return (0 <= tx < self.w and 0 <= ty < self.h
                and not self.blocked[ty][tx] and (tx, ty) not in self.statics)

    def is_solid_at(self, tx, ty):
        if not (0 <= tx < self.w and 0 <= ty < self.h):
            return True
        if self.blocked[ty][tx]:
            return True
        st = self.statics.get((tx, ty))
        return bool(st and st.solid)


# --------------------------------------------------------------- надземный мир
def _shore_profile(seed, radius):
    """Кромка острова: круг с неровностями и бухтами (мир конечный, за ним море)."""
    ns = Noise(seed * 37 + 11, 3.1)
    out = []
    for i in range(SHORE_STEPS):
        a = i / float(SHORE_STEPS) * math.tau
        n = ns.fbm(math.cos(a) * 6.0 + 12.0, math.sin(a) * 6.0 + 12.0, 4)
        bay = math.sin(a * 3.0 + (seed % 11)) * .045 + math.sin(a * 6.0 + 1.7) * .028
        out.append(radius * (0.80 + 0.22 * n + bay))
    # сглаживаем, чтобы берег не рвался ступеньками
    sm = []
    for i in range(SHORE_STEPS):
        sm.append(sum(out[(i + k) % SHORE_STEPS] for k in (-2, -1, 0, 1, 2)) / 5.0)
    return sm


def gen_overworld(seed=1, size=None):
    """Большой конечный остров: круглая неровная кромка, вокруг — море."""
    size = int(size or OVERWORLD_W)
    rnd = random.Random(seed)
    lv = Level(size, size, "overworld")
    nt = Noise(seed * 7 + 1, 54.0)          # крупнее шум => крупнее биомы
    nm = Noise(seed * 13 + 5, 46.0)
    nd = Noise(seed * 23 + 9, 9.0)
    cx, cy = size // 2, size // 2
    lv.center = (cx, cy)
    lv.radius = size * .47
    lv.shore = _shore_profile(seed, lv.radius)
    lv.mob_budget = int(95 * (size / 176.0) ** 1.35)
    farm_r = max(20.0, size * .105)
    beach_w = 3.5

    water_deep = lv.tile_index("tiles/tile_water_2")
    water = lv.tile_index("tiles/tile_water_0")
    sand = lv.tile_index("tiles/tile_sand")

    for ty in range(lv.h):
        for tx in range(lv.w):
            dx, dy = tx - cx, ty - cy
            d = math.hypot(dx, dy)
            r = lv.shore_at(math.atan2(dy, dx) % math.tau)
            if d > r:                                    # ---- море ----
                lv.biome[ty][tx] = "beach"
                lv.floor[ty][tx] = water_deep if d > r + 6 else water
                lv.blocked[ty][tx] = True
                continue
            if d > r - beach_w:                          # ---- полоса пляжа ----
                lv.biome[ty][tx] = "beach"
                lv.floor[ty][tx] = sand
                continue
            b = biome_at(nt.fbm(tx, ty, 3), nm.fbm(tx, ty, 3), d, farm_r)
            lv.biome[ty][tx] = b
            floors = data.BIOMES[b]["floor"]
            f = floors[0] if (len(floors) == 1 or nd.at(tx, ty) < .72) else floors[1]
            lv.floor[ty][tx] = lv.tile_index("tiles/" + f)

    # вода: пятна в болоте и озёра
    for ty in range(lv.h):
        for tx in range(lv.w):
            if lv.biome[ty][tx] == "swamp" and nd.fbm(tx * 1.4, ty * 1.4, 2) > .74:
                lv.floor[ty][tx] = lv.tile_index("tiles/tile_swamp_water")
                lv.blocked[ty][tx] = True

    # флора по биомам
    for ty in range(lv.h):
        for tx in range(lv.w):
            if lv.blocked[ty][tx]:
                continue
            b = lv.biome[ty][tx]
            r = rnd.random()
            acc = 0.0
            for (prop, chance) in data.BIOMES[b]["props"]:
                acc += chance
                if r < acc:
                    lv.add(_static_for_prop(prop, tx, ty))
                    break

    # ---- деревня в центре ----
    _build_village(lv, cx, cy, rnd)

    # ---- сундуки в мире (чем дальше от деревни, тем богаче) ----
    for _ in range(int(70 * (size / 176.0) ** 2)):
        tx, ty = rnd.randrange(4, lv.w - 4), rnd.randrange(4, lv.h - 4)
        if lv.free(tx, ty) and lv.biome[ty][tx] != "beach" and math.hypot(tx - cx, ty - cy) > 18:
            kind = "gold" if rnd.random() < .12 + .3 * lv.danger(tx, ty) else "wood"
            lv.add(Static("chest", "buildings/chest_%s" % kind, tx, ty, 40, True,
                          {"loot": kind, "opened": False, "locked": False}))

    # ---- входы в пещеры ----
    tries, made = 0, 0
    want = 7 + int(4 * (size / 176.0 - 1))
    while made < want and tries < 8000:
        tries += 1
        tx, ty = rnd.randrange(6, lv.w - 6), rnd.randrange(6, lv.h - 6)
        if not lv.free(tx, ty) or lv.biome[ty][tx] == "beach":
            continue
        if math.hypot(tx - cx, ty - cy) < 20:
            continue
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                lv.statics.pop((tx + dx, ty + dy), None)
        lv.add(Static("cave_entrance", "buildings/cave_entrance", tx, ty, 999, True,
                      {"cave": made}))
        lv.cave_links.append((tx, ty, made))
        made += 1

    # ---- арены боссов по биомам ----
    for bkey, spec in data.BOSSES.items():
        if spec["biome"] == "cave":
            continue
        spot = _find_biome_spot(lv, spec["biome"], rnd, cx, cy)
        if spot:
            tx, ty = spot
            _clear_area(lv, tx, ty, 4)
            for i in range(8):                     # алтарь из костей и факелов
                ang = i / 8.0 * math.tau
                ax, ay = int(tx + math.cos(ang) * 4), int(ty + math.sin(ang) * 4)
                if lv.free(ax, ay):
                    lv.add(Static("plant", "flora/bones_pile" if i % 2 else "buildings/torch_stand",
                                  ax, ay, 12, False, {"tool": "hand", "drops": [("bone", 1, 2, .8)],
                                                      "remains": None}))
            lv.boss_spots.append((bkey, tx, ty))
    lv.spawn = (cx, cy + 3)
    return lv


def _find_biome_spot(lv, biome, rnd, cx, cy, min_dist=24):
    for _ in range(9000):
        tx, ty = rnd.randrange(8, lv.w - 8), rnd.randrange(8, lv.h - 8)
        if lv.biome[ty][tx] == biome and math.hypot(tx - cx, ty - cy) > min_dist:
            return (tx, ty)
    return None


def _clear_area(lv, tx, ty, r):
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            lv.statics.pop((tx + dx, ty + dy), None)
            if 0 <= tx + dx < lv.w and 0 <= ty + dy < lv.h:
                lv.blocked[ty + dy][tx + dx] = False


def _build_village(lv, cx, cy, rnd):
    _clear_area(lv, cx, cy, 10)
    path = lv.tile_index("tiles/tile_path")
    for dx in range(-10, 11):
        for dy in range(-10, 11):
            if abs(dx) <= 1 or abs(dy) <= 1:
                lv.floor[cy + dy][cx + dx] = path
    # ключевые постройки деревни
    plan = [("buildings/barn", "building", -6, -5), ("buildings/silo", "building", -3, -6),
            ("buildings/well", "building", 5, -5), ("buildings/workbench", "workbench", 2, 2),
            ("buildings/anvil", "anvil", 4, 2), ("buildings/alchemy_table", "alchemy", 6, 2),
            ("buildings/cooking_pot", "pot", 2, 4), ("buildings/campfire", "campfire", -2, 3),
            ("buildings/chest_wood", "chest", -4, 2), ("buildings/bed", "building", -6, 3),
            ("buildings/scarecrow", "building", -7, 6),
            ("buildings/torch_stand", "building", 3, -3), ("buildings/torch_stand", "building",
                                                           -3, -3)]
    for (spr, kind, dx, dy) in plan:
        st = Static(kind if kind not in ("building",) else "building", spr, cx + dx, cy + dy,
                    80, True, {"station": kind if kind in data.STATIONS else None,
                               "loot": "wood", "opened": False, "locked": False})
        lv.add(st)
    # таблички: на них можно писать (E)
    for (dx, dy, text) in ((0, 5, "ДЕРЕВНЯ"), (-9, 5, "ЗАГОН"), (7, 6, "ГРЯДКИ")):
        lv.add(Static("sign", "buildings/sign", cx + dx, cy + dy, 30, False, {"text": text}))
    # прилавки, у которых торгуют жители
    for (dx, dy) in ((-1, -4), (1, -4)):
        lv.add(Static("market", "buildings/market_stall", cx + dx, cy + dy, 60, True, {}))
        lv.market.append((cx + dx, cy + dy))
    # загон со скотом: забор по периметру + калитка (животные живут внутри)
    px, py, w, h = cx - 10, cy + 6, 9, 6
    lv.pen = (px, py, w, h)
    for i in range(w):
        for (yy, spr) in ((py, "buildings/fence_h"), (py + h, "buildings/fence_h")):
            if i == w // 2 and yy == py + h:
                lv.add(Static("gate", "buildings/fence_gate", px + i, yy, 30, False, {}))
            else:
                lv.add(Static("wall", "buildings/fence_h", px + i, yy, 30, True, {}))
    for j in range(1, h):
        lv.add(Static("wall", "buildings/fence_v", px, py + j, 30, True, {}))
        lv.add(Static("wall", "buildings/fence_v", px + w - 1, py + j, 30, True, {}))
    for (dx, dy) in ((2, 2), (5, 3)):
        lv.add(Static("trough", "buildings/trough", px + dx, py + dy, 30, False, {}))
    # грядки
    for i in range(6):
        for j in range(3):
            lv.add(Static("plot", "buildings/crop_plot", cx + 3 + i, cy + 7 + j, 20, False,
                          {"crop": None, "stage": 0, "t": 0.0, "watered": False}))


# --------------------------------------------------------------- пещеры
def gen_cave(seed=1, index=0, depth=1):
    """Клеточный автомат: пещерные залы, руды, сундуки, боссы, алмазный сундук."""
    rnd = random.Random(seed * 1000 + index)
    lv = Level(CAVE_W, CAVE_H, "cave%d" % index)
    floor_i = lv.tile_index("tiles/tile_cave_floor")
    wall_i = lv.tile_index("tiles/tile_cave_wall")
    lava_i = lv.tile_index("tiles/tile_lava")

    grid = [[1 if rnd.random() < .45 else 0 for _ in range(lv.w)] for _ in range(lv.h)]
    for _ in range(5):
        new = [row[:] for row in grid]
        for y in range(lv.h):
            for x in range(lv.w):
                n = 0
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == dy == 0:
                            continue
                        xx, yy = x + dx, y + dy
                        n += grid[yy][xx] if (0 <= xx < lv.w and 0 <= yy < lv.h) else 1
                new[y][x] = 1 if (n > 4 or n == 0) else 0
        grid = new
    for y in range(lv.h):
        for x in range(lv.w):
            if x < 2 or y < 2 or x >= lv.w - 2 or y >= lv.h - 2:
                grid[y][x] = 1

    # заливка: находим крупнейшую полость и оставляем только её
    seen = [[False] * lv.w for _ in range(lv.h)]
    best = []
    for y in range(lv.h):
        for x in range(lv.w):
            if grid[y][x] or seen[y][x]:
                continue
            stack, comp = [(x, y)], []
            seen[y][x] = True
            while stack:
                px, py = stack.pop()
                comp.append((px, py))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = px + dx, py + dy
                    if 0 <= xx < lv.w and 0 <= yy < lv.h and not grid[yy][xx] and not seen[yy][xx]:
                        seen[yy][xx] = True
                        stack.append((xx, yy))
            if len(comp) > len(best):
                best = comp
    cave_cells = set(best)
    for y in range(lv.h):
        for x in range(lv.w):
            inside = (x, y) in cave_cells
            lv.blocked[y][x] = not inside
            lv.floor[y][x] = floor_i if inside else wall_i
            lv.biome[y][x] = "cave"

    cells = sorted(cave_cells)
    lv.spawn = cells[len(cells) // 2]
    lv.up_link = lv.spawn
    lv.add(Static("ladder_up", "buildings/ladder_down", lv.spawn[0], lv.spawn[1] - 1, 999, False,
                  {"up": True}))

    # лава
    for (x, y) in cells:
        if rnd.random() < .006:
            lv.floor[y][x] = lava_i
            lv.blocked[y][x] = True

    # руды и кристаллы
    props = data.BIOMES["cave"]["props"]
    for (x, y) in cells:
        r = rnd.random()
        acc = 0.0
        for (prop, chance) in props:
            acc += chance * (1.0 + .2 * depth)
            if r < acc:
                lv.add(_static_for_prop(prop, x, y))
                break

    # сундуки: обычные, золотые и один алмазный (нужен алмазный ключ)
    spots = [c for c in cells if lv.free(*c)]
    rnd.shuffle(spots)
    for i, (x, y) in enumerate(spots[:14]):
        kind = "gold" if i % 3 == 0 else "wood"
        lv.add(Static("chest", "buildings/chest_%s" % kind, x, y, 40, True,
                      {"loot": kind, "opened": False, "locked": False}))
    if len(spots) > 40:
        dx, dy = spots[30]
        _clear_area(lv, dx, dy, 3)
        lv.add(Static("chest", "buildings/chest_diamond", dx, dy, 999, True,
                      {"loot": "diamond", "opened": False, "locked": True,
                       "key": "key_diamond"}))
        for i in range(6):                       # охрана: кристаллы вокруг
            ang = i / 6.0 * math.tau
            ax, ay = int(dx + math.cos(ang) * 3), int(dy + math.sin(ang) * 3)
            if lv.free(ax, ay):
                lv.add(_static_for_prop("crystal_cluster", ax, ay))

    # боссы пещер: голем всегда, кристальный змей — в глубоких пещерах
    if len(spots) > 60:
        bx, by = spots[50]
        _clear_area(lv, bx, by, 5)
        lv.boss_spots.append(("boss_stone_golem", bx, by))
    if index % 2 == 1 and len(spots) > 80:
        sx, sy = spots[70]
        _clear_area(lv, sx, sy, 5)
        lv.boss_spots.append(("boss_cave_serpent", sx, sy))
    lv.mob_budget = 90
    return lv


def free_spot_near(lv, tx, ty, radius=6, rnd=None):
    rnd = rnd or random
    for _ in range(200):
        x = tx + rnd.randint(-radius, radius)
        y = ty + rnd.randint(-radius, radius)
        if lv.free(x, y):
            return (x, y)
    return (tx, ty)
