# -*- coding: utf-8 -*-
"""Постройки: верстаки, сундуки (в т.ч. алмазный под ключ), заборы, кострища,
загоны, вход в пещеру, декор. У сундуков есть кадры закрыт/открыт."""
from engine.core import Cv, H, WHITE, lighten, darken, mix, reg

WOOD, PLANK, IRON, GOLD = H('7a5230'), H('a8763c'), H('9aa3b0'), H('e8b13a')
DIA = H('bff5ff')
BS = 32   # обычная постройка 32x32
LS = 48   # крупная 48x48


# ------------------------------ сундуки ------------------------------
def chest(kind="wood", open_=False, locked=False):
    c = Cv(BS, BS)
    if kind == "wood":
        body, lid, band = H('8c6333'), H('a8763c'), IRON
    elif kind == "gold":
        body, lid, band = H('c9922f'), H('e8b13a'), H('7a5b2f')
    else:  # diamond
        body, lid, band = H('4f8ca8'), H('7fd6ea'), DIA
    c.rect(5, 18, 26, 27, body)
    c.rect(5, 18, 6, 27, lighten(body, .2))
    c.rect(5, 27, 26, 28, darken(body, .3))
    if open_:
        # крышка откинута назад
        c.ellipse(15.5, 12, 11, 4.4, darken(lid, .12))
        c.rect(5, 10, 26, 13, darken(lid, .18))
        c.rect(6, 15, 25, 18, H('241d18'))          # тёмное «внутри»
        c.rect(7, 16, 24, 17, mix(H('241d18'), GOLD, .25))
    else:
        c.ellipse(15.5, 18, 11, 5.4, lid)
        c.rect(5, 18, 26, 19, lid)
        c.rect(5, 14, 26, 15, lighten(lid, .22))
        c.rect(5, 21, 26, 21, band)
    c.rect(5, 24, 26, 25, band)
    for x in (8, 23):
        c.rect(x, 18, x + 1, 27, band)
    # замок
    c.rect(14, 20, 17, 24, band)
    c.rect(15, 21, 16, 22, darken(band, .45))
    if kind == "diamond":
        for (gx, gy) in ((9, 22), (22, 22), (15, 16)):
            c.ellipse(gx, gy, 1.6, 1.6, DIA)
            c.set(gx, gy - 1, WHITE)
        c.ring(15.5, 22, 3.4, 3.4, mix(DIA, WHITE, .3))
    if locked:
        c.rect(12, 19, 19, 25, H('6b6b7a'))
        c.ring(15.5, 19, 3.0, 3.4, H('8f98a8'))
        c.rect(14, 21, 17, 23, GOLD)
        c.set(15, 22, H('3a2f26'))
        c.set(16, 22, H('3a2f26'))
    return c


# ------------------------------ верстаки ------------------------------
def workbench():
    c = Cv(BS, BS)
    c.rect(3, 14, 28, 18, PLANK)
    c.rect(3, 14, 28, 14, lighten(PLANK, .25))
    c.rect(3, 18, 28, 19, darken(PLANK, .3))
    c.rect(5, 19, 8, 28, WOOD)
    c.rect(23, 19, 26, 28, WOOD)
    # инструменты на столе
    c.line(9, 13, 15, 13, IRON)
    c.line(9, 12, 10, 13, IRON)
    c.rect(17, 10, 18, 13, WOOD)
    c.rect(15, 9, 20, 10, IRON)
    c.rect(21, 11, 25, 13, H('c9762f'))
    c.speckle((3, 14, 28, 18), darken(PLANK, .12), .1, 3)
    return c


def anvil():
    c = Cv(BS, BS)
    body = H('4a4f5b')
    c.rect(10, 22, 21, 27, darken(body, .2))
    c.rect(8, 27, 23, 29, darken(body, .35))
    c.rect(12, 17, 19, 22, body)
    c.rect(6, 12, 25, 17, body)
    c.rect(6, 12, 25, 13, lighten(body, .28))
    c.tri((25, 12), (30, 15), (25, 17), body)
    c.rect(9, 10, 13, 12, H('c9762f'))      # заготовка
    c.set(11, 9, H('ffb13a'))
    c.speckle((6, 12, 25, 29), lighten(body, .15), .07, 5)
    return c


def alchemy_table():
    c = Cv(BS, BS)
    c.rect(3, 16, 28, 20, H('5b4a6b'))
    c.rect(3, 16, 28, 16, lighten(H('5b4a6b'), .25))
    c.rect(5, 20, 8, 29, H('3f3550'))
    c.rect(23, 20, 26, 29, H('3f3550'))
    for (x, col) in ((9, H('c93a5b')), (14, H('4f8fd4')), (19, H('6bc94a'))):
        c.rect(x, 12, x + 2, 15, mix(col, H('cfe0f0'), .5))
        c.ellipse(x + 1, 14, 2.4, 2.2, col)
        c.set(x + 1, 11, H('efe6d0'))
    c.ellipse(24, 13, 3.4, 3.0, H('a86bff'))
    c.ring(24, 13, 4.4, 4.0, mix(H('a86bff'), WHITE, .3))
    return c


def cooking_pot():
    c = Cv(BS, BS)
    c.ellipse(15.5, 20, 9, 7, H('4a4f5b'))
    c.ellipse(15.5, 16, 8, 3.0, H('6b4226'))
    c.ellipse(15.5, 16, 6.4, 2.2, H('c9762f'))
    c.ring(15.5, 20, 9, 7, darken(H('4a4f5b'), .3))
    for s_ in (-1, 1):
        c.line(15.5 + s_ * 9, 18, 15.5 + s_ * 12, 15, IRON)
    # огонь под котлом
    for (fx, fh) in ((11, 3), (15, 5), (20, 3)):
        c.tri((fx, 27 - fh), (fx - 2, 29), (fx + 2, 29), H('ff8a2f'))
        c.set(fx, 28, H('ffd23c'))
    c.rect(6, 29, 25, 30, H('3a2f26'))
    return c


def campfire(lit=True):
    c = Cv(BS, BS)
    c.ellipse(15.5, 26, 10, 3.4, H('5b5b66'))
    for (x0, y0, x1, y1) in ((8, 25, 22, 22), (9, 22, 23, 25), (12, 26, 20, 20)):
        c.line(x0, y0, x1, y1, WOOD, 2)
    if lit:
        c.ellipse(15.5, 19, 5.0, 6.5, H('ff8a2f'))
        c.ellipse(15.5, 20, 3.2, 4.4, H('ffd23c'))
        c.ellipse(15.5, 21, 1.8, 2.6, H('fff6c9'))
        for (sx, sy) in ((11, 12), (20, 10), (15, 8)):
            c.set(sx, sy, H('ffb13a'))
    else:
        c.ellipse(15.5, 23, 4.0, 2.0, H('3a3340'))
        c.set(14, 23, H('7a3f2f'))
    return c


def fence(kind="post"):
    c = Cv(BS, BS)
    w = H('8c6333')
    if kind == "gate":
        c.rect(2, 8, 5, 30, w)
        c.rect(26, 8, 29, 30, w)
        c.rect(6, 12, 25, 14, lighten(w, .18))
        c.rect(6, 20, 25, 22, lighten(w, .12))
        c.line(7, 22, 24, 12, darken(w, .1), 2)
        c.rect(24, 16, 27, 18, IRON)
    elif kind == "h":     # горизонтальная секция
        c.rect(4, 8, 7, 30, w)
        c.rect(24, 8, 27, 30, w)
        c.rect(0, 12, 31, 14, lighten(w, .18))
        c.rect(0, 20, 31, 22, lighten(w, .12))
        c.rect(4, 8, 7, 9, lighten(w, .3))
        c.rect(24, 8, 27, 9, lighten(w, .3))
    else:                 # вертикальная секция
        c.rect(13, 0, 18, 31, w)
        c.rect(13, 0, 14, 31, lighten(w, .2))
        c.rect(10, 10, 21, 12, lighten(w, .12))
        c.rect(10, 22, 21, 24, lighten(w, .12))
    return c


def bed():
    c = Cv(BS, LS // 1)
    c.rect(6, 6, 25, 42, H('8c6333'))
    c.rect(8, 10, 23, 40, H('cfd6e0'))
    c.rect(8, 10, 23, 18, H('c93a5b'))
    c.rect(9, 11, 22, 13, lighten(H('c93a5b'), .25))
    c.rect(6, 6, 25, 8, H('a8763c'))
    c.rect(6, 40, 25, 42, H('a8763c'))
    c.rect(10, 20, 21, 22, H('e6ecf5'))
    return c


def scarecrow():
    c = Cv(BS, LS)
    c.rect(14, 20, 17, 44, WOOD)
    c.rect(6, 24, 25, 26, WOOD)
    c.ellipse(15.5, 16, 5, 5, H('d9b45c'))
    c.rect(9, 11, 22, 12, H('c9a24f'))
    c.ellipse(15.5, 10, 4, 2.4, H('c9a24f'))
    c.set(13, 16, H('2b2b38'))
    c.set(18, 16, H('2b2b38'))
    c.line(13, 18, 18, 18, H('2b2b38'))
    c.rect(11, 22, 20, 32, H('8c3f2f'))
    for x in (7, 24):
        c.line(x, 26, x, 30, H('d9b45c'))
    c.line(15, 44, 15, 46, H('5b4630'))
    return c


def well():
    c = Cv(LS, LS)
    st = H('8f98a8')
    c.ellipse(24, 34, 14, 8, st)
    c.ellipse(24, 33, 10, 5.4, H('2f3a4a'))
    c.ellipse(24, 34, 8, 4.0, H('3f6b9e'))
    c.rect(9, 28, 13, 40, st)
    c.rect(35, 28, 39, 40, st)
    c.rect(8, 10, 40, 14, H('8c3f2f'))
    c.tri((24, 4), (6, 14), (42, 14), H('8c3f2f'))
    c.rect(11, 14, 37, 15, darken(H('8c3f2f'), .3))
    c.line(24, 15, 24, 30, H('e0d6bc'))
    c.rect(21, 30, 27, 33, H('7a5230'))
    c.speckle((9, 26, 39, 41), darken(st, .2), .12, 4)
    return c


def barn():
    c = Cv(LS, LS)
    wall, roof = H('a8483c'), H('6b3a2f')
    c.rect(6, 20, 41, 44, wall)
    c.rect(6, 20, 41, 21, lighten(wall, .2))
    c.tri((24, 6), (2, 21), (46, 21), roof)
    c.rect(2, 20, 46, 22, darken(roof, .2))
    c.rect(18, 28, 29, 44, H('efe6d0'))
    c.rect(23, 28, 24, 44, darken(H('efe6d0'), .3))
    c.line(18, 28, 29, 44, darken(H('efe6d0'), .15))
    c.line(29, 28, 18, 44, darken(H('efe6d0'), .15))
    c.rect(20, 12, 27, 19, H('efe6d0'))
    c.ellipse(23.5, 15, 3.0, 3.0, H('8c6333'))
    for x in range(8, 41, 6):
        c.line(x, 22, x, 43, darken(wall, .12))
    return c


def silo():
    c = Cv(BS, LS)
    body = H('b9c4d4')
    c.rect(6, 14, 25, 45, body)
    for x in range(7, 25, 4):
        c.line(x, 14, x, 45, darken(body, .12))
    for y in range(16, 45, 6):
        c.line(6, y, 25, y, darken(body, .2))
    c.ellipse(15.5, 12, 11, 6, H('8f98a8'))
    c.ellipse(15.5, 9, 6, 3.4, H('7a828f'))
    c.rect(12, 38, 19, 45, H('5b4a3c'))
    return c


def cave_entrance():
    c = Cv(LS, LS)
    rock = H('6b6b7a')
    c.ellipse(24, 34, 22, 14, rock)
    c.rect(2, 34, 46, 45, rock)
    c.ellipse(24, 32, 14, 9, H('4a4557'))
    c.rect(10, 32, 38, 44, H('4a4557'))
    c.ellipse(24, 34, 11, 8, H('1a1622'))
    c.rect(13, 34, 35, 44, H('1a1622'))
    c.speckle((2, 20, 46, 45), darken(rock, .22), .12, 6)
    c.speckle((2, 20, 46, 45), lighten(rock, .18), .08, 7)
    for (sx, sy) in ((16, 34), (30, 35)):    # сталактиты
        c.tri((sx, 34), (sx + 3, 34), (sx + 1, 40), H('5b5b6b'))
    c.ellipse(20, 26, 5, 3, H('5f8c4a'))     # мох
    c.ellipse(32, 24, 4, 2.4, H('5f8c4a'))
    return c


def ladder_down():
    c = Cv(BS, BS)
    c.rect(4, 4, 27, 27, H('241d28'))
    c.rect(6, 6, 25, 25, H('120e18'))
    for y in range(8, 26, 5):
        c.rect(9, y, 22, y + 1, H('8c6333'))
    c.rect(9, 6, 10, 25, H('a8763c'))
    c.rect(21, 6, 22, 25, H('a8763c'))
    return c


def portal(col=H('b06bff')):
    c = Cv(BS, LS)
    st = H('5b5b6b')
    c.rect(4, 10, 9, 44, st)
    c.rect(22, 10, 27, 44, st)
    c.rect(4, 6, 27, 10, st)
    c.ellipse(15.5, 26, 7, 16, col)
    c.ellipse(15.5, 26, 5, 13, lighten(col, .25))
    c.ellipse(15.5, 26, 2.4, 8, WHITE)
    for (sx, sy) in ((11, 14), (20, 20), (13, 34), (19, 40)):
        c.set(sx, sy, WHITE)
    c.speckle((4, 6, 27, 44), lighten(st, .2), .08, 3)
    return c


def torch_stand():
    c = Cv(BS, BS)
    c.rect(13, 14, 18, 30, H('5b4a3c'))
    c.rect(13, 14, 14, 30, lighten(H('5b4a3c'), .2))
    c.ellipse(15.5, 12, 4.4, 3.0, IRON)
    c.ellipse(15.5, 8, 4.0, 5.4, H('ff8a2f'))
    c.ellipse(15.5, 9, 2.4, 3.4, H('ffd23c'))
    c.ellipse(15.5, 10, 1.2, 1.8, H('fff6c9'))
    return c


def sign(text_col=H('2b2b38')):
    c = Cv(BS, BS)
    c.rect(14, 18, 17, 30, WOOD)
    c.rect(5, 8, 26, 18, PLANK)
    c.rect(5, 8, 26, 9, lighten(PLANK, .25))
    for y in (12, 15):
        c.line(8, y, 23, y, text_col)
    return c


def stone_wall():
    c = Cv(BS, BS)
    s = H('7f8794')
    c.rect(0, 4, 31, 31, s)
    for gy in range(4, 32, 7):
        off = 0 if (gy // 7) % 2 else 5
        for gx in range(-5, 32, 10):
            c.ring(gx + off + 5, gy + 3, 5, 3.4, darken(s, .3))
    c.rect(0, 4, 31, 5, lighten(s, .25))
    c.speckle((0, 4, 31, 31), darken(s, .16), .1, 8)
    return c


def wood_wall():
    c = Cv(BS, BS)
    c.rect(0, 2, 31, 31, PLANK)
    for x in range(0, 32, 6):
        c.rect(x, 2, x + 1, 31, darken(PLANK, .28))
        c.rect(x + 2, 2, x + 2, 31, lighten(PLANK, .16))
        c.tri((x + 1, 2), (x + 5, 2), (x + 3, 0), PLANK)
    return c


def crop_plot():
    c = Cv(BS, BS)
    d = H('5b4028')
    c.rect(2, 8, 29, 29, d)
    c.rect(2, 8, 29, 9, lighten(d, .2))
    for y in range(11, 29, 5):
        c.rect(3, y, 28, y, darken(d, .3))
        c.rect(3, y + 1, 28, y + 1, lighten(d, .14))
    c.speckle((2, 8, 29, 29), darken(d, .18), .12, 9)
    return c


def market_stall():
    """Прилавок: тут NPC продают то, что вырастили и надоили."""
    c = Cv(LS, LS)
    w = H('a8763c')
    post = H('7a5230')
    # опоры
    c.rect(4, 16, 6, 45, post)
    c.rect(41, 16, 43, 45, post)
    # прилавок
    c.rect(3, 34, 44, 38, w)
    c.rect(3, 34, 44, 34, lighten(w, .3))
    c.rect(3, 38, 44, 39, darken(w, .3))
    c.rect(6, 39, 41, 45, darken(w, .18))
    # полосатый навес
    for i in range(0, 42, 6):
        col = H('c94a4a') if (i // 6) % 2 == 0 else H('efe6d0')
        c.trapezoid(12, 20, 0, 6, 5 + i + 3, col)
        c.rect(3 + i, 20, 3 + i + 5, 21, darken(col, .25))
    c.rect(2, 11, 45, 13, H('8c6333'))
    # товар на прилавке
    c.ellipse(14, 32, 3.2, 2.6, H('e04b4b'))
    c.ellipse(21, 32, 3.0, 2.4, H('e0a23a'))
    c.ellipse(28, 32, 3.2, 2.6, H('6bc94a'))
    c.rect(33, 29, 39, 33, H('efe6d0'))
    c.rect(33, 29, 39, 29, lighten(H('efe6d0'), .3))
    return c


def trough():
    """Кормушка для скота."""
    c = Cv(BS, BS // 2 + 6)
    w = H('8c6333')
    c.rect(2, 8, 29, 20, w)
    c.rect(2, 8, 29, 9, lighten(w, .28))
    c.rect(4, 10, 27, 15, H('c9a24f'))
    c.speckle((4, 10, 27, 15), H('e0c46b'), .35, seed=5)
    c.rect(2, 19, 29, 20, darken(w, .32))
    return c


BUILDINGS = {
    "chest_wood": lambda: chest("wood", False),
    "chest_wood_open": lambda: chest("wood", True),
    "chest_gold": lambda: chest("gold", False),
    "chest_gold_open": lambda: chest("gold", True),
    "chest_diamond": lambda: chest("diamond", False, True),
    "chest_diamond_open": lambda: chest("diamond", True),
    "workbench": workbench,
    "anvil": anvil,
    "alchemy_table": alchemy_table,
    "cooking_pot": cooking_pot,
    "campfire": lambda: campfire(True),
    "campfire_out": lambda: campfire(False),
    "fence_v": lambda: fence("post"),
    "fence_h": lambda: fence("h"),
    "fence_gate": lambda: fence("gate"),
    "bed": bed,
    "scarecrow": scarecrow,
    "well": well,
    "barn": barn,
    "silo": silo,
    "cave_entrance": cave_entrance,
    "ladder_down": ladder_down,
    "portal_void": lambda: portal(H('b06bff')),
    "portal_nature": lambda: portal(H('6bc94a')),
    "torch_stand": torch_stand,
    "sign": sign,
    "stone_wall": stone_wall,
    "wood_wall": wood_wall,
    "crop_plot": crop_plot,
    "market_stall": market_stall,
    "trough": trough,
}


def build():
    for n, fn in BUILDINGS.items():
        reg("buildings", n, fn(), shadow=n not in ("stone_wall", "wood_wall", "crop_plot",
                                                   "ladder_down", "fence_h", "fence_v"),
            tags=["building"])
