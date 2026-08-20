# -*- coding: utf-8 -*-
"""Оружие/инструменты (с лицевой и обратной стороной), предметы-иконки,
флора биомов, бесшовные тайлы, UI."""
import random

from engine.core import Cv, H, WHITE, lighten, darken, mix, reg

STEEL, IRON, WOOD, GOLD, DARK = H('c9d4e4'), H('9aa3b0'), H('7a5230'), H('e8b13a'), H('2b2b38')
WS, IS, FS, TS = 32, 16, 32, 32


def _grip(c, x, y0, y1, wood=WOOD, wrap=None):
    c.rect(x - 1, y0, x + 1, y1, wood)
    c.rect(x - 1, y0, x - 1, y1, lighten(wood, .22))
    if wrap:
        for y in range(int(y0), int(y1), 2):
            c.rect(x - 1, y, x + 1, y, wrap)


# ============================== оружие ==============================
def sword(blade=STEEL, guard=GOLD, grip=WOOD, gem=None, length=16, width=2, wave=False):
    c = Cv(WS, WS)
    cx, top = 15, 26 - length
    for y in range(top, 26):
        w = width if y > top + 2 else max(0, width - (top + 2 - y))
        off = (1 if (y % 4 < 2) else -1) if wave else 0
        c.rect(cx - w + off, y, cx + w - 1 + off, y, blade)
        c.rect(cx - w + off, y, cx - w + off, y, lighten(blade, .35))
        c.rect(cx + w - 1 + off, y, cx + w - 1 + off, y, darken(blade, .22))
    c.rect(cx - 1, top + 1, cx, 25, lighten(blade, .16))
    c.rect(cx - 4, 26, cx + 3, 27, guard)
    c.rect(cx - 4, 26, cx + 3, 26, lighten(guard, .3))
    _grip(c, cx, 28, 30, grip)
    if gem:
        c.ellipse(cx - .5, 27, 1.4, 1.2, gem)
        c.ellipse(cx - .5, 24, 1.2, 1.2, gem)
    return c


def spear(head=STEEL, wood=WOOD):
    c = Cv(WS, WS)
    cx = 15
    c.tri((cx, 1), (cx - 3, 8), (cx + 3, 8), head)
    c.rect(cx - 1, 6, cx, 10, lighten(head, .2))
    c.rect(cx - 2, 9, cx + 2, 10, darken(head, .12))
    _grip(c, cx, 10, 30, wood, wrap=H('4a3a2f'))
    return c


def axe(big=False, blade=STEEL):
    c = Cv(WS, WS)
    cx = 14
    _grip(c, cx, 8, 30, WOOD)
    c.tri((cx + 1, 6), (cx + 1, 16), (cx + 10, 11), blade)
    c.ellipse(cx + 4, 11, 4.0, 5.4, blade)
    c.rect(cx + 1, 6, cx + 2, 16, darken(blade, .25))
    c.line(cx + 8, 7, cx + 9, 15, lighten(blade, .35))
    if big:
        c.tri((cx - 1, 6), (cx - 1, 16), (cx - 10, 11), blade)
        c.ellipse(cx - 4, 11, 4.0, 5.4, blade)
        c.line(cx - 8, 7, cx - 9, 15, lighten(blade, .3))
    return c


def pickaxe(head=IRON):
    c = Cv(WS, WS)
    cx = 15
    _grip(c, cx, 8, 30, WOOD)
    c.line(6, 12, 25, 12, head, 2)
    c.line(6, 12, 4, 8, head)
    c.line(25, 12, 27, 8, head)
    c.line(7, 11, 24, 11, lighten(head, .3))
    return c


def hoe(head=IRON):
    c = Cv(WS, WS)
    cx = 16
    _grip(c, cx, 6, 30, WOOD)
    c.rect(17, 8, 25, 9, head)
    c.rect(22, 8, 25, 13, head)
    c.rect(22, 8, 25, 8, lighten(head, .3))
    return c


def scythe():
    c = Cv(WS, WS)
    _grip(c, 21, 5, 31, H('6b4a2f'), wrap=H('4a3a2f'))
    c.crescent(21, 7, 16, 14, 3, IRON, quad=(-1, 1))
    c.crescent(21, 7, 16, 14, 1, lighten(IRON, .45), quad=(-1, 1))
    c.rect(19, 6, 23, 8, H('4a3a2f'))
    c.rect(18, 16, 24, 17, H('4a3a2f'))
    return c


def hammer(war=False):
    c = Cv(WS, WS)
    cx = 15
    _grip(c, cx, 10, 30, WOOD, wrap=H('4a3a2f') if war else None)
    head = IRON if not war else H('8f98a8')
    c.rect(cx - 6, 6, cx + 6, 12, head)
    c.rect(cx - 6, 6, cx + 6, 7, lighten(head, .32))
    c.rect(cx - 6, 12, cx + 6, 12, darken(head, .28))
    if war:
        c.rect(cx - 8, 7, cx - 7, 11, darken(head, .15))
        c.rect(cx + 7, 7, cx + 8, 11, darken(head, .15))
        c.set(cx, 9, GOLD)
    return c


def mace():
    c = Cv(WS, WS)
    cx = 15
    _grip(c, cx, 12, 30, H('4a3a2f'))
    c.ellipse(cx, 9, 6, 6, IRON)
    for (dx, dy) in ((0, -8), (-8, -1), (8, -1), (-6, -6), (6, -6), (-6, 5), (6, 5), (0, 8)):
        c.line(cx + dx * .55, 9 + dy * .55, cx + dx, 9 + dy, darken(IRON, .1), 2)
    c.ellipse(cx - 2, 7, 2.2, 1.8, lighten(IRON, .4))
    return c


def bow(cross=False):
    c = Cv(WS, WS)
    if not cross:
        c.line(12, 3, 20, 9, WOOD, 2)
        c.line(20, 9, 20, 22, WOOD, 2)
        c.line(20, 22, 12, 28, WOOD, 2)
        c.line(12, 3, 12, 28, H('efe6d0'))
        c.rect(19, 13, 21, 18, H('4a3a2f'))
    else:
        c.line(6, 10, 26, 10, WOOD, 2)
        c.line(6, 10, 4, 14, WOOD)
        c.line(26, 10, 28, 14, WOOD)
        c.rect(14, 8, 17, 26, H('5b3f28'))
        c.rect(15, 6, 16, 14, IRON)
        c.line(6, 11, 15, 14, H('efe6d0'))
        c.line(26, 11, 16, 14, H('efe6d0'))
        c.rect(13, 24, 18, 27, H('4a3a2f'))
    return c


def staff(gem=H('7fe3ff'), wood=H('6b4a2f'), style="orb", aura=None):
    c = Cv(WS, WS)
    cx = 15
    c.rect(cx - 1, 8, cx + 1, 31, wood)
    c.rect(cx - 1, 8, cx - 1, 31, lighten(wood, .22))
    for y in range(12, 30, 5):
        c.rect(cx - 1, y, cx + 1, y, darken(wood, .3))
    if style == "orb":
        c.ellipse(cx, 6, 5.2, 5.2, gem)
        c.ellipse(cx - 2, 4, 2.0, 1.6, lighten(gem, .5))
        c.ring(cx, 6, 6.6, 6.6, mix(gem, WHITE, .2))
    elif style == "crystal":
        c.tri((cx, 0), (cx - 4, 8), (cx + 4, 8), gem)
        c.tri((cx, 0), (cx - 1, 8), (cx + 1, 8), lighten(gem, .4))
    elif style == "skull":
        c.ellipse(cx, 6, 5, 4.6, H('e6e2d0'))
        c.rect(cx - 3, 8, cx + 2, 10, H('e6e2d0'))
        c.set(cx - 2, 6, H('c9302f'))
        c.set(cx + 1, 6, H('c9302f'))
        c.rect(cx - 1, 9, cx, 10, DARK)
    elif style == "claw":
        for s_ in (-1, 1):
            c.line(cx, 8, cx + s_ * 5, 1, H('e0d6bc'))
            c.line(cx + s_ * 5, 1, cx + s_ * 4, 4, H('e0d6bc'))
        c.ellipse(cx, 6, 2.6, 2.6, gem)
    elif style == "leaf":
        c.ellipse(cx, 5, 3.0, 5.4, gem)
        c.line(cx, 1, cx, 9, darken(gem, .3))
        for i in range(3):
            c.line(cx, 4 + i * 2, cx - 3, 2 + i * 2, darken(gem, .2))
            c.line(cx, 4 + i * 2, cx + 3, 2 + i * 2, darken(gem, .2))
    elif style == "rune":
        c.rect(cx - 4, 2, cx + 4, 10, darken(wood, .1))
        c.ring(cx, 6, 4.4, 4.4, gem)
        c.line(cx - 2, 4, cx + 2, 8, gem)
        c.line(cx + 2, 4, cx - 2, 8, gem)
    if aura:
        for (ax, ay) in ((cx - 7, 3), (cx + 7, 5), (cx - 6, 11), (cx + 6, 12)):
            c.set(ax, ay, aura)
            c.set(ax + 1, ay + 1, mix(aura, WHITE, .4))
    return c


def shield(base=WOOD, band=IRON, boss=GOLD):
    c = Cv(WS, WS)
    c.ellipse(15.5, 14, 9, 10, base)
    c.tri((6, 18), (25, 18), (15.5, 29), base)
    c.ring(15.5, 14, 9, 10, band)
    c.line(6, 20, 25, 20, band)
    c.line(15, 5, 15, 28, band)
    c.ellipse(15.5, 15, 2.6, 2.6, boss)
    c.ellipse(12, 9, 2.6, 2.0, lighten(base, .25))
    return c


def torch():
    c = Cv(WS, WS)
    _grip(c, 15, 12, 30, H('5b3f28'), wrap=H('3a2a20'))
    c.ellipse(15.5, 8, 4.2, 6.0, H('ff8a2f'))
    c.ellipse(15.5, 9, 2.6, 4.0, H('ffd23c'))
    c.ellipse(15.5, 10, 1.4, 2.2, H('fff6c9'))
    return c


def watering_can():
    c = Cv(WS, WS)
    body = H('8f98a8')
    c.ellipse(15, 20, 7, 6, body)
    c.rect(9, 14, 21, 22, body)
    c.rect(9, 14, 21, 15, lighten(body, .3))
    c.line(21, 16, 27, 12, body, 2)
    c.rect(25, 10, 28, 12, darken(body, .12))
    c.ring(8, 15, 4, 5, body)
    c.rect(11, 12, 18, 13, darken(body, .2))
    return c


def fishing_rod():
    c = Cv(WS, WS)
    c.line(6, 28, 24, 4, H('6b4a2f'), 2)
    c.line(24, 4, 26, 14, H('e0e6ff'))
    c.ellipse(26, 15, 1.6, 2.0, H('c9302f'))
    c.ring(10, 24, 3, 3, IRON)
    return c


def pitchfork():
    c = Cv(WS, WS)
    c.rect(14, 10, 16, 31, WOOD)
    c.rect(9, 8, 22, 9, IRON)
    for x in (9, 14, 20):
        c.rect(x, 2, x + 1, 8, IRON)
    return c


WEAPONS = {
    "sword_iron": lambda: sword(),
    "sword_steel": lambda: sword(blade=H('dce6f2'), guard=H('b9c4d4'), grip=H('4a3a2f'), length=18),
    "sword_gold": lambda: sword(blade=H('f0d26b'), guard=H('c9922f'), grip=H('7a2f2f'), gem=H('ff5f8a')),
    "sword_flame": lambda: sword(blade=H('ff8a3c'), guard=H('7a2f1f'), grip=H('4a2016'), gem=H('ffd23c'),
                                 wave=True),
    "sword_frost": lambda: sword(blade=H('9fe8ff'), guard=H('4f7f9e'), grip=H('2f4a5b'), gem=H('dff7ff')),
    "sword_void": lambda: sword(blade=H('8c6bff'), guard=H('3a2f5b'), grip=H('241d38'), gem=H('ff5fd2'),
                                wave=True),
    "sword_diamond": lambda: sword(blade=H('bff5ff'), guard=H('e8f6ff'), grip=H('3f5b6b'),
                                   gem=H('7fe3ff'), length=19),
    "greatsword": lambda: sword(blade=H('b9c4d4'), guard=H('8c6b3c'), grip=H('3a2f26'), length=21,
                                width=3),
    "dagger_bone": lambda: sword(blade=H('e6e2d0'), guard=H('7a6b4f'), grip=H('4a3a2f'), length=9),
    "spear_iron": lambda: spear(),
    "spear_jungle": lambda: spear(head=H('e6e2d0'), wood=H('4f6b2f')),
    "axe_wood": lambda: axe(False, H('b9c4d4')),
    "axe_battle": lambda: axe(True, H('dce6f2')),
    "pickaxe_wood": lambda: pickaxe(H('9c7a4a')),
    "pickaxe_iron": lambda: pickaxe(),
    "pickaxe_diamond": lambda: pickaxe(H('bff5ff')),
    "hoe_iron": lambda: hoe(),
    "scythe_harvest": scythe,
    "hammer_smith": lambda: hammer(False),
    "warhammer": lambda: hammer(True),
    "mace_spiked": mace,
    "bow_hunter": lambda: bow(False),
    "crossbow": lambda: bow(True),
    # ---------------- посохи (много!) ----------------
    "staff_apprentice": lambda: staff(H('7fe3ff'), H('6b4a2f'), "crystal"),
    "staff_fire": lambda: staff(H('ff8a3c'), H('7a3f24'), "orb", H('ff5f2f')),
    "staff_frost": lambda: staff(H('9fe8ff'), H('4a5b6b'), "crystal", H('dff7ff')),
    "staff_nature": lambda: staff(H('a8f06b'), H('5b4a2f'), "leaf", H('6bc94a')),
    "staff_void": lambda: staff(H('b06bff'), H('35284a'), "skull", H('c46bff')),
    "staff_sun": lambda: staff(H('ffe07a'), H('8c6b3c'), "orb", H('fff2a8')),
    "staff_storm": lambda: staff(H('fff06b'), H('4a4f6b'), "rune", H('bfd6ff')),
    "staff_blood": lambda: staff(H('ff2f4f'), H('3a1418'), "skull", H('ff5f6b')),
    "staff_sand": lambda: staff(H('ffd23c'), H('a8926b'), "orb", H('e0c48c')),
    "staff_bog": lambda: staff(H('9aff6b'), H('3a4a2f'), "claw", H('6bc94a')),
    "staff_crystal": lambda: staff(H('bff5ff'), H('5b6b8c'), "crystal", H('e8fbff')),
    "staff_archmage": lambda: staff(H('e8b1ff'), H('35284a'), "rune", H('ff9aff')),
    # ---------------- защита / прочее ----------------
    "shield_wood": lambda: shield(),
    "shield_iron": lambda: shield(H('9aa3b0'), H('6b7280'), GOLD),
    "shield_royal": lambda: shield(H('4a5bbf'), GOLD, H('ff5f8a')),
    "torch": torch,
    "watering_can": watering_can,
    "fishing_rod": fishing_rod,
    "pitchfork": pitchfork,
}


def back_view(cv):
    """Обратная сторона предмета: зеркалим и приглушаем блики."""
    out = cv.flipped()
    for k in list(out.p.keys()):
        out.p[k] = darken(out.p[k], .12)
    return out


# ============================== предметы ==============================
def _it():
    return Cv(IS, IS)


def it_coin():
    c = _it()
    c.ellipse(8, 8, 5.4, 5.4, GOLD)
    c.ring(8, 8, 5.4, 5.4, darken(GOLD, .3))
    c.rect(7, 5, 8, 11, lighten(GOLD, .45))
    c.rect(5, 7, 10, 8, lighten(GOLD, .25))
    return c


def it_gem(col=H('7fe3ff')):
    c = _it()
    c.tri((8, 1), (2, 7), (14, 7), col)
    c.tri((2, 7), (14, 7), (8, 15), col)
    c.tri((8, 1), (5, 7), (8, 15), lighten(col, .3))
    c.line(3, 7, 13, 7, lighten(col, .5))
    return c


def it_potion(col=H('e0304f')):
    c = _it()
    c.ellipse(8, 10, 4.6, 4.4, col)
    c.rect(6, 4, 9, 7, mix(col, H('cfe0f0'), .55))
    c.rect(5, 2, 10, 3, WOOD)
    c.ellipse(6, 9, 1.4, 1.2, lighten(col, .55))
    return c


def it_log(col=WOOD):
    c = _it()
    c.rect(2, 6, 13, 11, col)
    c.ellipse(13, 8.5, 2.0, 2.8, lighten(col, .3))
    c.ring(13, 8.5, 1.2, 1.6, darken(col, .1))
    c.line(3, 7, 11, 7, lighten(col, .2))
    c.line(3, 10, 11, 10, darken(col, .2))
    return c


def it_plank():
    c = _it()
    c.rect(1, 5, 14, 8, H('b8863c'))
    c.rect(1, 9, 14, 11, H('a8763c'))
    c.line(1, 5, 14, 5, lighten(H('b8863c'), .25))
    for x in (4, 9):
        c.set(x, 6, darken(H('b8863c'), .3))
        c.set(x, 10, darken(H('b8863c'), .3))
    return c


def it_stone():
    c = _it()
    c.ellipse(7, 10, 5.4, 4.2, H('8f98a8'))
    c.ellipse(11, 7, 3.2, 2.8, H('a8b0bc'))
    c.speckle((2, 5, 15, 14), darken(H('8f98a8'), .2), .18, 5)
    return c


def it_ore(col=H('b87a3c')):
    c = it_stone()
    for (x, y) in ((5, 9), (8, 11), (10, 8), (6, 12)):
        c.ellipse(x, y, 1.4, 1.2, col)
        c.set(x, y - 1, lighten(col, .5))
    return c


def it_ingot(col=IRON):
    c = _it()
    c.trapezoid(7, 12, 8, 13, 8, col)
    c.rect(3, 7, 12, 8, lighten(col, .3))
    c.rect(2, 12, 13, 12, darken(col, .3))
    return c


def it_egg():
    c = _it()
    c.ellipse(8, 9, 4.2, 5.4, H('f6efe0'))
    c.ellipse(6, 6, 1.6, 1.8, WHITE)
    return c


def it_milk():
    c = _it()
    c.rect(4, 4, 11, 13, H('efe6d0'))
    c.rect(4, 4, 11, 5, H('cfd6c0'))
    c.rect(6, 7, 9, 10, H('8fb8d4'))
    return c


def it_cheese():
    c = _it()
    c.tri((2, 12), (14, 12), (14, 4), H('e8c04f'))
    c.line(2, 12, 14, 12, darken(H('e8c04f'), .25))
    for (x, y) in ((8, 10), (11, 8), (12, 11)):
        c.ellipse(x, y, 1.2, 1.0, darken(H('e8c04f'), .3))
    return c


def it_bread():
    c = _it()
    c.ellipse(8, 9, 6.0, 4.0, H('c9922f'))
    c.ellipse(8, 8, 5.0, 3.0, H('e0b04a'))
    for x in (5, 8, 11):
        c.line(x, 6, x + 1, 9, darken(H('c9922f'), .25))
    return c


def it_apple():
    c = _it()
    c.ellipse(8, 10, 4.6, 4.4, H('c9302f'))
    c.ellipse(6, 8, 1.6, 1.4, H('ff8a8a'))
    c.line(8, 4, 8, 6, H('5b3f28'))
    c.ellipse(10, 4, 2.0, 1.2, H('4f8c4a'))
    return c


def it_pumpkin():
    c = _it()
    c.ellipse(8, 10, 6.0, 4.6, H('e07f2f'))
    for dx in (-3.5, 0, 3.5):
        c.line(8 + dx, 6, 8 + dx, 14, darken(H('e07f2f'), .2))
    c.line(8, 3, 8, 5, H('4f8c4a'))
    return c


def it_carrot():
    c = _it()
    c.tri((8, 15), (5, 6), (11, 6), H('e07f2f'))
    c.line(6, 8, 10, 8, darken(H('e07f2f'), .25))
    for dx in (-2, 0, 2):
        c.line(8 + dx, 2, 8, 6, H('4f8c4a'))
    return c


def it_wheat():
    c = _it()
    for dx in (-3, 0, 3):
        c.line(8 + dx, 15, 8 + dx, 6, H('c9a24f'))
        for y in range(4, 9):
            c.set(8 + dx - 1, y, GOLD)
            c.set(8 + dx + 1, y, GOLD)
    c.rect(4, 12, 12, 13, H('8c6b3c'))
    return c


def it_tomato():
    c = _it()
    c.ellipse(8, 10, 5.0, 4.4, H('d43b3b'))
    c.ellipse(6, 8, 1.6, 1.2, H('ff8a8a'))
    c.ellipse(8, 5, 2.6, 1.2, H('4f8c4a'))
    return c


def it_cabbage():
    c = _it()
    c.ellipse(8, 10, 5.6, 5.0, H('6bc94a'))
    c.ring(8, 10, 5.6, 5.0, darken(H('6bc94a'), .25))
    c.ellipse(8, 9, 3.4, 3.0, lighten(H('6bc94a'), .22))
    c.ring(8, 9, 2.0, 1.8, H('4f8c4a'))
    c.set(6, 7, lighten(H('6bc94a'), .5))
    return c


def it_corn():
    c = _it()
    c.ellipse(8, 9, 3.4, 6.0, H('e8c04f'))
    for y in range(4, 15, 2):
        c.line(5, y, 11, y, darken(H('e8c04f'), .2))
    c.tri((5, 12), (2, 4), (7, 8), H('4f8c4a'))
    c.tri((11, 12), (14, 4), (9, 8), H('5f9e4a'))
    return c


def it_seed(col=H('6b4a2f')):
    c = _it()
    c.ellipse(8, 10, 5.4, 4.8, H('c9b48c'))
    c.rect(5, 4, 10, 6, H('a8926b'))
    c.line(5, 5, 10, 5, H('7a6b4f'))
    for (x, y) in ((7, 10), (9, 11), (8, 8)):
        c.set(x, y, col)
    return c


def it_fertilizer():
    c = _it()
    c.ellipse(8, 11, 5.6, 3.6, H('5b4630'))
    c.speckle((2, 7, 14, 14), H('3f3020'), .3, 2)
    c.set(11, 8, H('6bc94a'))
    c.set(12, 7, H('6bc94a'))
    return c


def it_fish():
    c = _it()
    c.ellipse(8, 8, 5.4, 3.4, H('6f9ec9'))
    c.tri((13, 8), (15, 4), (15, 12), H('4f7fa8'))
    c.set(6, 7, DARK)
    c.line(4, 6, 10, 6, lighten(H('6f9ec9'), .3))
    return c


def it_meat(cooked=False):
    c = _it()
    base = H('d4635b') if not cooked else H('9e5b3a')
    c.ellipse(9, 8, 4.6, 4.0, base)
    c.ellipse(9, 7, 3.0, 2.2, lighten(base, .25))
    c.rect(2, 9, 6, 11, H('efe6d0'))
    return c


def it_honey():
    c = _it()
    c.rect(4, 5, 11, 13, H('e8b13a'))
    c.rect(4, 3, 11, 4, H('c9922f'))
    c.rect(5, 7, 10, 9, H('efe6d0'))
    return c


def it_key(col=GOLD):
    c = _it()
    c.ring(5, 5, 3, 3, col)
    c.rect(5, 7, 6, 14, col)
    c.rect(6, 11, 9, 12, col)
    c.rect(6, 13, 8, 14, col)
    return c


def it_scroll():
    c = _it()
    c.rect(3, 4, 12, 12, H('efe6d0'))
    c.rect(2, 3, 13, 4, H('c9b48c'))
    c.rect(2, 12, 13, 13, H('c9b48c'))
    for y in (6, 8, 10):
        c.line(5, y, 10, y, H('8c7a5b'))
    return c


def it_bucket():
    c = _it()
    c.trapezoid(6, 13, 10, 7, 8, H('8f98a8'))
    c.ring(8, 4, 5, 3, H('7a828f'))
    c.rect(3, 6, 12, 7, H('a8b0bc'))
    c.rect(4, 8, 11, 9, H('4f8fd4'))
    return c


def it_lantern():
    c = _it()
    c.rect(6, 2, 9, 3, IRON)
    c.ring(8, 3, 3, 2, IRON)
    c.rect(4, 5, 11, 12, H('ffd873'))
    c.rect(4, 5, 11, 5, IRON)
    c.rect(4, 12, 11, 13, IRON)
    c.ellipse(7.5, 9, 2.0, 2.6, H('fff6c9'))
    return c


def it_hide():
    c = _it()
    c.ellipse(8, 8, 6.0, 5.0, H('a8763c'))
    c.rect(2, 4, 4, 6, H('a8763c'))
    c.rect(12, 4, 14, 6, H('a8763c'))
    c.speckle((3, 4, 13, 12), darken(H('a8763c'), .18), .2, 3)
    return c


def it_bone():
    c = _it()
    c.rect(4, 7, 11, 9, H('e6e2d0'))
    for (x, y) in ((3, 6), (3, 10), (12, 6), (12, 10)):
        c.ellipse(x, y, 2.0, 1.8, H('efeade'))
    return c


def it_silk():
    c = _it()
    c.ellipse(8, 9, 5.4, 4.6, H('efeade'))
    for i in range(4):
        c.line(3, 6 + i * 2, 13, 5 + i * 2, H('d9d3c0'))
    return c


def it_slime_gel(col=H('6bc94a')):
    c = _it()
    c.ellipse(8, 10, 5.4, 4.2, col)
    c.ellipse(6, 8, 1.8, 1.4, lighten(col, .5))
    return c


def it_crystal(col=H('bff5ff')):
    c = _it()
    for (x, h) in ((5, 6), (8, 3), (11, 7)):
        c.tri((x, h), (x - 2, 14), (x + 2, 14), col)
        c.line(x, h, x, 13, lighten(col, .4))
    return c


def it_frost_shard():
    c = _it()
    for ang in range(3):
        c.line(8 - 5 + ang * 5, 3, 8 + 5 - ang * 5, 13, H('9fe8ff'))
    c.line(2, 8, 14, 8, H('cfeeff'))
    c.line(8, 2, 8, 14, H('cfeeff'))
    return c


def it_ember():
    c = _it()
    c.ellipse(8, 10, 4.4, 4.0, H('7a2f1f'))
    c.ellipse(8, 9, 2.6, 2.4, H('ff8a3c'))
    c.set(8, 8, H('ffe07a'))
    return c


ITEMS = {
    "coin": it_coin,
    "gem_sapphire": lambda: it_gem(H('4f8fd4')), "gem_ruby": lambda: it_gem(H('d43b5b')),
    "gem_emerald": lambda: it_gem(H('4fbf7a')), "gem_amethyst": lambda: it_gem(H('a86bff')),
    "gem_diamond": lambda: it_gem(H('bff5ff')),
    "potion_health": lambda: it_potion(H('e0304f')), "potion_mana": lambda: it_potion(H('3c6be0')),
    "potion_stamina": lambda: it_potion(H('4fbf5b')), "potion_sanity": lambda: it_potion(H('b06bff')),
    "log": it_log, "log_jungle": lambda: it_log(H('5b6b2f')), "log_frozen": lambda: it_log(H('7a8f9e')),
    "plank": it_plank, "stone": it_stone,
    "ore_copper": lambda: it_ore(H('c9762f')), "ore_iron": lambda: it_ore(H('c9c4bc')),
    "ore_gold": lambda: it_ore(GOLD), "ore_diamond": lambda: it_ore(H('bff5ff')),
    "ingot_iron": lambda: it_ingot(IRON), "ingot_gold": lambda: it_ingot(GOLD),
    "ingot_copper": lambda: it_ingot(H('c9762f')),
    "egg": it_egg, "milk": it_milk, "cheese": it_cheese, "bread": it_bread, "apple": it_apple,
    "pumpkin": it_pumpkin, "carrot": it_carrot, "wheat": it_wheat, "tomato": it_tomato,
    "corn": it_corn, "cabbage": it_cabbage,
    "seed_wheat": lambda: it_seed(H('c9a24f')), "seed_carrot": lambda: it_seed(H('e07f2f')),
    "seed_pumpkin": lambda: it_seed(H('e0a03a')), "seed_corn": lambda: it_seed(H('e8c04f')),
    "seed_tomato": lambda: it_seed(H('d43b3b')), "seed_cabbage": lambda: it_seed(H('6bc94a')),
    "fertilizer": it_fertilizer, "fish": it_fish, "meat": it_meat,
    "meat_cooked": lambda: it_meat(True), "honey": it_honey,
    "key_gold": lambda: it_key(GOLD), "key_diamond": lambda: it_key(H('bff5ff')),
    "scroll": it_scroll, "bucket": it_bucket, "lantern_item": it_lantern,
    "hide": it_hide, "bone": it_bone, "silk": it_silk,
    "gel_green": lambda: it_slime_gel(H('6bc94a')), "gel_blue": lambda: it_slime_gel(H('7fc4e8')),
    "gel_void": lambda: it_slime_gel(H('8c6bff')),
    "crystal": it_crystal, "frost_shard": it_frost_shard, "ember": it_ember,
}


# ============================== флора ==============================
def crop(kind, stage):
    c = Cv(FS, FS)
    soil = H('5b4630')
    c.ellipse(15.5, 29, 9, 2.6, soil)
    c.rect(7, 28, 24, 30, soil)
    c.speckle((7, 27, 24, 30), darken(soil, .25), .25, 4)
    green = H('4f8c4a')
    h = (5, 10, 15, 18)[stage]
    if kind == "wheat":
        for x in (10, 15, 20):
            c.line(x, 28, x, 28 - h, green if stage < 3 else H('c9a24f'))
            if stage >= 2:
                col = H('e0c04f') if stage == 3 else lighten(green, .2)
                for y in range(28 - h, 28 - h + 6):
                    c.set(x - 1, y, col)
                    c.set(x + 1, y, col)
    elif kind == "carrot":
        for dx in (-4, 0, 4):
            c.line(15 + dx, 28, 15, 28 - h, green)
        if stage == 3:
            c.tri((15, 30), (12, 24), (18, 24), H('e07f2f'))
    elif kind == "pumpkin":
        c.ellipse(15.5, 26, 6 + stage, 2.4 + stage * .6, green)
        if stage >= 2:
            r = 3 + stage * 1.6
            c.ellipse(15.5, 26, r, r * .78, H('e07f2f'))
            for dx in (-r * .55, 0, r * .55):
                c.line(15.5 + dx, 26 - r * .7, 15.5 + dx, 26 + r * .7, darken(H('e07f2f'), .2))
            top = 26 - r * .78
            c.line(15, top - 3, 15, top + 1, H('3f6b34'))
            c.speckle((int(15.5 - r), int(26 - r), int(15.5 + r), int(26 + r)),
                      darken(H('e07f2f'), .12), .1, 6)
    elif kind == "corn":
        c.line(15, 28, 15, 28 - h, green)
        for i in range(stage + 1):
            c.line(15, 26 - i * 4, 15 - 6 + i, 22 - i * 4, green)
            c.line(15, 26 - i * 4, 15 + 6 - i, 22 - i * 4, lighten(green, .15))
        if stage == 3:
            c.ellipse(17, 18, 2.4, 4.4, H('e8c04f'))
    elif kind == "tomato":
        c.line(15, 28, 15, 28 - h, green)
        for i in range(stage + 1):
            c.ellipse(11 + (i % 2) * 8, 24 - i * 3, 3.0, 2.2, green)
        if stage == 3:
            for (x, y) in ((11, 20), (19, 22), (15, 16)):
                c.ellipse(x, y, 2.4, 2.2, H('d43b3b'))
    elif kind == "cabbage":
        r = 2 + stage * 2.2
        c.ellipse(15.5, 26 - stage, r + 2, r * .7 + 1, darken(green, .1))
        c.ellipse(15.5, 25 - stage, r, r * .8, lighten(green, .18))
        c.ring(15.5, 25 - stage, max(1, r - 2), max(1, r * .8 - 2), green)
    return c


def bush(berry=H('c93a5b'), leaf=H('4f8c4a'), full=True):
    c = Cv(FS, FS)
    c.ellipse(15.5, 22, 9, 7, leaf)
    c.ellipse(11, 19, 3.4, 2.6, lighten(leaf, .2))
    c.dither_shade((6, 14, 25, 29), .12, 3, False, "green")
    if full:
        for (x, y) in ((10, 22), (16, 19), (20, 23), (14, 25), (18, 15)):
            c.ellipse(x, y, 1.6, 1.6, berry)
            c.set(x - 1, y - 1, lighten(berry, .4))
    return c


def tree(kind="oak"):
    c = Cv(48, 48)
    bark = H('6b4a2f')
    if kind == "pine":
        c.rect(21, 34, 26, 45, bark)
        for (w, y) in ((14, 34), (12, 27), (9, 20), (6, 13)):
            c.tri((23.5, y - 10), (23.5 - w, y), (23.5 + w, y), H('3f7a4a'))
        c.dither_shade((0, 0, 47, 36), .1, 4, False, "green")
    elif kind == "pine_snow":
        c.rect(21, 34, 26, 45, H('5b4a3c'))
        for (w, y) in ((14, 34), (12, 27), (9, 20), (6, 13)):
            c.tri((23.5, y - 10), (23.5 - w, y), (23.5 + w, y), H('2f5f44'))
            c.tri((23.5, y - 9), (23.5 - w * .8, y - 1), (23.5 + w * .8, y - 1), H('e6f0f7'))
    elif kind == "dead":
        c.rect(21, 26, 26, 45, H('5b4a3c'))
        c.line(22, 30, 12, 20, H('5b4a3c'), 2)
        c.line(25, 26, 34, 16, H('5b4a3c'), 2)
        c.line(12, 20, 8, 14, H('5b4a3c'))
        c.line(34, 16, 38, 10, H('5b4a3c'))
    elif kind == "apple":
        c.rect(20, 32, 27, 45, bark)
        c.ellipse(23.5, 20, 15, 12, H('4f8c4a'))
        c.ellipse(16, 15, 6, 5, lighten(H('4f8c4a'), .18))
        for (x, y) in ((14, 22), (22, 14), (30, 20), (26, 27), (18, 28)):
            c.ellipse(x, y, 2.0, 2.0, H('c9302f'))
        c.dither_shade((0, 0, 47, 34), .1, 5, False, "green")
    elif kind == "palm":
        c.line(24, 45, 20, 18, bark, 3)
        for (ex, ey) in ((6, 12), (10, 6), (30, 6), (36, 13), (20, 4)):
            c.line(20, 18, ex, ey, H('4fa85b'), 2)
            c.ellipse(ex, ey, 4, 2.4, H('4fa85b'))
        c.ellipse(23, 20, 2.0, 1.8, H('8c6333'))
    elif kind == "jungle":
        c.rect(19, 28, 28, 45, H('5b4a2f'))
        for y in range(30, 45, 4):
            c.line(19, y, 28, y - 2, darken(H('5b4a2f'), .2))
        c.ellipse(23.5, 16, 17, 12, H('357f3a'))
        c.ellipse(13, 12, 7, 5, lighten(H('357f3a'), .2))
        c.ellipse(34, 18, 7, 5, darken(H('357f3a'), .16))
        for (vx, vy) in ((10, 24), (18, 26), (30, 24), (38, 22)):
            c.line(vx, vy, vx + 1, vy + 10, H('4f8c3a'))
            c.ellipse(vx + 1, vy + 11, 1.6, 2.2, H('5f9e4a'))
        c.dither_shade((0, 0, 47, 30), .12, 6, False, "green")
    elif kind == "cactus":
        c.rect(21, 20, 26, 45, H('4f8c5b'))
        c.rect(21, 20, 22, 45, lighten(H('4f8c5b'), .2))
        c.rect(14, 28, 20, 31, H('4f8c5b'))
        c.rect(14, 22, 16, 30, H('4f8c5b'))
        c.rect(27, 34, 32, 37, H('4f8c5b'))
        c.rect(31, 26, 33, 36, H('4f8c5b'))
        for y in range(21, 45, 3):
            c.set(23, y, H('e6e2d0'))
            c.set(25, y + 1, H('e6e2d0'))
        c.ellipse(23.5, 18, 2.4, 2.0, H('e04f7a'))
    elif kind == "swamp":
        c.rect(20, 24, 27, 45, H('4a4030'))
        c.line(21, 28, 10, 22, H('4a4030'), 2)
        c.line(26, 26, 38, 20, H('4a4030'), 2)
        c.ellipse(23.5, 18, 14, 8, H('3f5b3a'))
        for (mx, my) in ((12, 26), (34, 24), (23, 30)):
            c.line(mx, my, mx, my + 8, H('6b7f4a'))
        c.dither_shade((0, 0, 47, 30), .14, 7, False, "green")
    elif kind == "mushroom_giant":
        c.rect(21, 24, 26, 45, H('e0d6bc'))
        c.ellipse(23.5, 20, 16, 9, H('a84f6b'))
        for (dx, dy, r) in ((16, 16, 3.0), (24, 14, 3.4), (31, 19, 2.6)):
            c.ellipse(dx, dy, r, r * .8, H('efe6d0'))
        c.rect(15, 22, 32, 23, darken(H('a84f6b'), .25))
    else:  # oak
        c.rect(20, 32, 27, 45, bark)
        c.rect(20, 32, 21, 45, lighten(bark, .18))
        c.line(21, 36, 15, 32, bark, 2)
        c.line(26, 34, 32, 30, bark, 2)
        c.ellipse(23.5, 19, 16, 13, H('47823f'))
        c.ellipse(13, 16, 7, 6, lighten(H('47823f'), .2))
        c.ellipse(33, 22, 7, 5, darken(H('47823f'), .14))
        c.ellipse(23.5, 8, 9, 5, lighten(H('47823f'), .1))
        c.dither_shade((0, 0, 47, 34), .1, 8, False, "green")
        c.dither_shade((0, 0, 47, 34), .08, 9, True, "green")
    c.ellipse(23.5, 45, 11, 2.6, H('4f6b3a'))
    return c


def grass_tuft(variant=0):
    c = Cv(FS, 24)
    g = (H('5fa84a'), H('4f8c4a'), H('8cbf5b'), H('c9a24f'), H('cfe0f0'), H('6b7f3a'))[variant]
    rnd = random.Random(variant + 1)
    for i in range(9):
        x = 6 + i * 2 + rnd.randint(0, 1)
        h = rnd.randint(6, 13)
        bend = rnd.choice((-2, -1, 1, 2))
        c.line(x, 21, x + bend, 21 - h, g if i % 2 else lighten(g, .16))
    c.ellipse(15.5, 21, 8, 1.8, darken(g, .3))
    return c


def flower(col=H('e04f7a')):
    c = Cv(16, 20)
    c.line(8, 19, 8, 9, H('4f8c4a'))
    c.line(8, 14, 5, 12, H('4f8c4a'))
    c.line(8, 12, 11, 10, H('4f8c4a'))
    for (dx, dy) in ((0, -3), (-3, 0), (3, 0), (0, 3), (-2, -2), (2, -2), (-2, 2), (2, 2)):
        c.ellipse(8 + dx, 7 + dy, 1.8, 1.8, col)
    c.ellipse(8, 7, 2.0, 2.0, H('ffd23c'))
    return c


def rock(size=0, ore=None):
    c = Cv(FS, FS)
    base = H('8f98a8')
    r = 6 + size * 3
    c.ellipse(15.5, 26 - size, r, r * .62, base)
    c.ellipse(13, 22 - size, r * .5, r * .38, lighten(base, .18))
    c.speckle((4, 14, 28, 30), darken(base, .22), .16, size + 1)
    c.speckle((4, 14, 28, 30), lighten(base, .2), .1, size + 5)
    if ore:
        for (x, y) in ((11, 24), (19, 26), (15, 22), (13, 27)):
            c.ellipse(x, y - size, 1.6, 1.4, ore)
            c.set(x, y - 1 - size, lighten(ore, .5))
    return c


def stump():
    c = Cv(FS, FS)
    b = H('6b4a2f')
    c.rect(9, 20, 22, 28, b)
    c.ellipse(15.5, 20, 7, 3.4, H('b8863c'))
    c.ring(15.5, 20, 4.4, 2.2, H('8c6333'))
    c.ring(15.5, 20, 2.2, 1.2, H('8c6333'))
    c.ellipse(15.5, 29, 9, 2.2, H('4f6b3a'))
    return c


def sapling():
    c = Cv(FS, FS)
    c.ellipse(15.5, 29, 7, 2.2, H('5b4630'))
    c.line(15, 28, 15, 20, H('6b4a2f'))
    c.ellipse(12, 18, 4, 3, H('5fa84a'))
    c.ellipse(19, 20, 3.4, 2.6, H('4f8c4a'))
    c.ellipse(15, 15, 3.4, 2.6, lighten(H('5fa84a'), .15))
    return c


def reed():
    c = Cv(FS, FS)
    for (x, h) in ((11, 14), (15, 20), (19, 16), (23, 12)):
        c.line(x, 29, x, 29 - h, H('6b7f4a'))
        c.ellipse(x, 29 - h - 1, 1.4, 2.6, H('8c7a3c'))
    c.ellipse(15.5, 29, 9, 2.2, H('3f4a2f'))
    return c


def crystal_cluster(col=H('bff5ff')):
    c = Cv(FS, FS)
    c.ellipse(15.5, 28, 8, 2.4, darken(col, .55))
    for (x, top, w) in ((11, 16, 2.4), (16, 10, 3.0), (21, 18, 2.0)):
        c.tri((x, top), (x - w, 28), (x + w, 28), col)
        c.line(x, top, x, 27, lighten(col, .45))
        c.line(x - w, 27, x + w, 27, darken(col, .25))
    return c


def bones_pile():
    c = Cv(FS, FS)
    c.ellipse(15.5, 27, 9, 3.0, H('c9c4bc'))
    for (x, y, ln) in ((9, 24, 7), (14, 22, 8), (18, 25, 6)):
        c.rect(x, y, x + ln, y + 1, H('e6e2d0'))
        c.ellipse(x, y + .5, 1.6, 1.6, H('efeade'))
        c.ellipse(x + ln, y + .5, 1.6, 1.6, H('efeade'))
    c.ellipse(21, 21, 3.4, 3.0, H('efeade'))
    c.set(20, 21, DARK)
    c.set(22, 21, DARK)
    return c


FLORA = {}
for _k in ("wheat", "carrot", "pumpkin", "corn", "tomato", "cabbage"):
    for _s in range(4):
        FLORA["crop_%s_%d" % (_k, _s)] = (lambda kk=_k, ss=_s: crop(kk, ss))
for _t in ("oak", "pine", "pine_snow", "dead", "apple", "palm", "jungle", "cactus", "swamp",
           "mushroom_giant"):
    FLORA["tree_%s" % _t] = (lambda tt=_t: tree(tt))
FLORA["bush_berry"] = lambda: bush()
FLORA["bush_empty"] = lambda: bush(full=False)
FLORA["bush_jungle"] = lambda: bush(H('ffd23c'), H('357f3a'))
FLORA["bush_winter"] = lambda: bush(H('cfeeff'), H('4f6b6b'))
for _v in range(6):
    FLORA["grass_tuft_%d" % _v] = (lambda vv=_v: grass_tuft(vv))
for _i, _c in enumerate((H('e04f7a'), H('f0d24f'), H('7f6bff'), H('ff8a3c'), H('9fe8ff'))):
    FLORA["flower_%d" % _i] = (lambda cc=_c: flower(cc))
for _i in range(3):
    FLORA["rock_%d" % _i] = (lambda ii=_i: rock(ii))
FLORA["rock_copper"] = lambda: rock(1, H('c9762f'))
FLORA["rock_iron"] = lambda: rock(1, H('c9c4bc'))
FLORA["rock_gold"] = lambda: rock(2, GOLD)
FLORA["rock_diamond"] = lambda: rock(2, H('bff5ff'))
FLORA["stump"] = stump
FLORA["sapling"] = sapling
FLORA["reed"] = reed
FLORA["crystal_cluster"] = crystal_cluster
FLORA["crystal_cluster_void"] = lambda: crystal_cluster(H('b06bff'))
FLORA["bones_pile"] = bones_pile


# ============================== тайлы ==============================
def tile_flat(base, spots=(), seed=1):
    c = Cv(TS, TS)
    c.rect(0, 0, TS - 1, TS - 1, base)
    rnd = random.Random(seed)
    for col, dens in spots:
        for _ in range(int(TS * TS * dens)):
            c.set(rnd.randrange(TS), rnd.randrange(TS), col)
    return c


def tile_grass(base=H('4f8c3f'), blades=26, seed=11):
    c = tile_flat(base, ((lighten(base, .14), .12), (darken(base, .12), .12)), seed)
    rnd = random.Random(seed + 1)
    for _ in range(blades):
        x, y = rnd.randrange(TS), rnd.randrange(TS)
        for i in range(rnd.randint(2, 4)):
            c.set(x, (y - i) % TS, lighten(base, .22) if i else darken(base, .18))
    return c


def tile_tilled(wet=False):
    d = H('5b4028') if wet else H('7a5b3c')
    c = tile_flat(d, ((lighten(d, .1), .08), (darken(d, .18), .1)), 31)
    for y in range(2, TS, 6):
        c.rect(0, y, TS - 1, y, darken(d, .3))
        c.rect(0, y + 1, TS - 1, y + 1, lighten(d, .16))
    if wet:
        for x in range(0, TS, 7):
            c.set(x, (x * 3) % TS, mix(d, H('4f8fd4'), .35))
    return c


def tile_cobble(s=H('8f98a8')):
    c = Cv(TS, TS)
    c.rect(0, 0, TS - 1, TS - 1, darken(s, .4))
    rnd = random.Random(7)
    for gy in range(0, TS, 8):
        off = 4 if (gy // 8) % 2 else 0
        for gx in range(-8, TS, 8):
            x0 = gx + off
            col = mix(s, WHITE, rnd.random() * .2) if rnd.random() < .5 else darken(s, rnd.random() * .2)
            for y in range(gy + 1, gy + 7):
                for x in range(x0 + 1, x0 + 7):
                    c.set(x % TS, y % TS, col)
            for x in range(x0 + 1, x0 + 7):
                c.set(x % TS, (gy + 1) % TS, lighten(col, .22))
    return c


def tile_water(frame=0, w=H('3f6b9e')):
    c = tile_flat(w, ((lighten(w, .12), .08), (darken(w, .12), .08)), 51 + frame)
    for i in range(6):
        y = (i * 6 + frame * 2) % TS
        for x in range(0, TS, 2):
            c.set((x + (y % 4)) % TS, y, lighten(w, .3))
            c.set((x + 1 + (y % 4)) % TS, (y + 1) % TS, lighten(w, .16))
    return c


def tile_wood_floor(w=H('a8763c')):
    c = Cv(TS, TS)
    c.rect(0, 0, TS - 1, TS - 1, w)
    for y in range(0, TS, 8):
        c.rect(0, y, TS - 1, y, darken(w, .35))
        c.rect(0, y + 1, TS - 1, y + 1, lighten(w, .18))
        off = 0 if (y // 8) % 2 else 16
        c.rect(off, y, off, y + 7, darken(w, .35))
    c.speckle((0, 0, TS - 1, TS - 1), darken(w, .1), .08, 12)
    return c


def tile_cave_wall():
    s = H('4a4557')
    c = tile_flat(s, ((lighten(s, .18), .1), (darken(s, .3), .14)), 91)
    for gy in range(0, TS, 10):
        for gx in range(0, TS, 10):
            c.ring((gx + 5) % TS, (gy + 5) % TS, 4, 4, darken(s, .35))
    return c


def tile_lava():
    base = H('8c2f1f')
    c = tile_flat(base, ((H('ff8a3c'), .1), (H('ffd23c'), .05)), 101)
    for i in range(5):
        y = (i * 7) % TS
        for x in range(0, TS, 3):
            c.set(x, y, H('ff5f2f'))
            c.set((x + 1) % TS, (y + 1) % TS, H('ffb13a'))
    return c


TILES = {
    # ферма / равнина
    "tile_grass": lambda: tile_grass(),
    "tile_grass_dark": lambda: tile_grass(H('3f7a34'), 30, 13),
    "tile_tilled_dry": lambda: tile_tilled(False),
    "tile_tilled_wet": lambda: tile_tilled(True),
    "tile_path": lambda: tile_flat(H('b8a07a'), ((lighten(H('b8a07a'), .1), .12),
                                                 (darken(H('b8a07a'), .14), .14)), 71),
    "tile_dirt": lambda: tile_flat(H('7a5b3c'), ((lighten(H('7a5b3c'), .12), .1),
                                                 (darken(H('7a5b3c'), .16), .12)), 21),
    # лес
    "tile_forest_floor": lambda: tile_grass(H('47823f'), 34, 17),
    "tile_leaves": lambda: tile_flat(H('5b6b3a'), ((H('7a8f4a'), .18), (H('3f4a2f'), .16)), 23),
    # зима
    "tile_snow": lambda: tile_flat(H('e6f0f7'), ((WHITE, .12), (H('c9d8e6'), .1)), 81),
    "tile_ice": lambda: tile_flat(H('a8d8e8'), ((H('dff2ff'), .12), (H('7fa8c9'), .08)), 83),
    # джунгли
    "tile_jungle_grass": lambda: tile_grass(H('357f3a'), 40, 19),
    "tile_jungle_mud": lambda: tile_flat(H('5b4a2f'), ((H('7a6b3c'), .12), (H('3a2f1f'), .14)), 25),
    # пустыня
    "tile_sand": lambda: tile_flat(H('d9c48c'), ((lighten(H('d9c48c'), .12), .1),
                                                 (darken(H('d9c48c'), .12), .12)), 61),
    "tile_sand_dunes": lambda: tile_flat(H('c9b47a'), ((H('e0cf9e'), .14), (H('a8926b'), .12)), 63),
    # болото
    "tile_swamp_mud": lambda: tile_flat(H('4a4030'), ((H('6b5b3c'), .14), (H('2f2820'), .16)), 27),
    "tile_swamp_water": lambda: tile_water(0, H('3a5b4a')),
    # пещеры
    "tile_cave_floor": lambda: tile_cobble(H('6b6b7a')),
    "tile_cave_wall": tile_cave_wall,
    "tile_lava": tile_lava,
    # общее
    "tile_stone": lambda: tile_flat(H('7f8794'), ((lighten(H('7f8794'), .14), .1),
                                                  (darken(H('7f8794'), .16), .12)), 41),
    "tile_cobble": lambda: tile_cobble(),
    "tile_wood_floor": tile_wood_floor,
    "tile_water_0": lambda: tile_water(0), "tile_water_1": lambda: tile_water(1),
    "tile_water_2": lambda: tile_water(2), "tile_water_3": lambda: tile_water(3),
}


# ============================== UI ==============================
def ui_heart(state="full"):
    c = Cv(16, 16)
    col = H('d43b4f') if state != "empty" else H('4a3a45')
    c.ellipse(5.5, 6, 3.6, 3.4, col)
    c.ellipse(10.5, 6, 3.6, 3.4, col)
    c.tri((2, 8), (14, 8), (8, 14), col)
    c.ellipse(4.5, 5, 1.4, 1.2, lighten(col, .5))
    if state == "half":
        for (x, y) in list(c.p.keys()):
            if x > 8:
                c.p[(x, y)] = H('4a3a45')
    return c


def ui_gauge(kind):
    c = Cv(16, 16)
    if kind == "hunger":
        col = H('c9762f')
        c.ellipse(8, 9, 5.4, 5.0, col)
        c.rect(4, 4, 6, 8, H('efe6d0'))
        c.rect(9, 3, 10, 9, H('efe6d0'))
        c.rect(11, 3, 12, 9, H('efe6d0'))
    elif kind == "sanity":
        col = H('a86bff')
        c.ellipse(8, 8, 6, 6, col)
        c.ring(8, 8, 6, 6, darken(col, .3))
        c.line(5, 10, 8, 4, lighten(col, .5))
        c.line(8, 4, 11, 10, lighten(col, .5))
    elif kind == "stamina":
        col = H('e0c04f')
        c.tri((9, 1), (3, 9), (9, 9), col)
        c.tri((7, 15), (13, 7), (7, 7), lighten(col, .2))
    elif kind == "xp":
        col = H('7fe3ff')
        c.ellipse(8, 8, 4.4, 4.4, col)
        c.ellipse(6, 6, 1.6, 1.4, WHITE)
        c.ring(8, 8, 6, 6, mix(col, WHITE, .3))
    elif kind == "cold":
        col = H('9fe8ff')
        for ang in range(3):
            c.line(8 - 5 + ang * 5, 3, 8 + 5 - ang * 5, 13, col)
        c.line(2, 8, 14, 8, lighten(col, .4))
        c.line(8, 2, 8, 14, lighten(col, .4))
    return c


def ui_slot(sel=False):
    c = Cv(20, 20)
    c.rect(0, 0, 19, 19, H('3a3444') if not sel else H('4a4257'))
    c.ring(9.5, 9.5, 10, 10, H('20202a'))
    c.rect(0, 0, 19, 0, H('5b5468'))
    c.rect(0, 19, 19, 19, H('20202a'))
    if sel:
        for (x0, y0, x1, y1) in ((0, 0, 4, 0), (0, 0, 0, 4), (15, 0, 19, 0), (19, 0, 19, 4),
                                 (0, 19, 4, 19), (0, 15, 0, 19), (15, 19, 19, 19), (19, 15, 19, 19)):
            c.rect(x0, y0, x1, y1, GOLD)
    return c


def ui_cursor():
    c = Cv(16, 16)
    c.tri((2, 1), (2, 13), (10, 9), WHITE)
    c.line(2, 1, 2, 13, DARK)
    c.line(2, 13, 10, 9, DARK)
    c.line(2, 1, 10, 9, DARK)
    return c


UI = {
    "heart_full": lambda: ui_heart("full"), "heart_half": lambda: ui_heart("half"),
    "heart_empty": lambda: ui_heart("empty"),
    "icon_hunger": lambda: ui_gauge("hunger"), "icon_sanity": lambda: ui_gauge("sanity"),
    "icon_stamina": lambda: ui_gauge("stamina"), "icon_xp": lambda: ui_gauge("xp"),
    "icon_cold": lambda: ui_gauge("cold"),
    "slot": lambda: ui_slot(False), "slot_selected": lambda: ui_slot(True),
    "cursor": ui_cursor,
}


def build():
    for n, fn in WEAPONS.items():
        cv = fn()
        reg("weapons", n, fn(), tags=["weapon", "front"])
        reg("weapons", n + "_back", back_view(cv), tags=["weapon", "back"])
    for n, fn in ITEMS.items():
        cv = fn()
        reg("items", n, fn(), tags=["item", "front"])
        reg("items", n + "_back", back_view(cv), tags=["item", "back"])
    for n, fn in FLORA.items():
        reg("flora", n, fn(), tags=["flora"])
    for n, fn in TILES.items():
        reg("tiles", n, fn(), do_shade=False, do_outline=False, tags=["tile"])
    for n, fn in UI.items():
        reg("ui", n, fn(), do_shade=False,
            do_outline=n.startswith("heart"), tags=["ui"])
