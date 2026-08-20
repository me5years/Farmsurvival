# -*- coding: utf-8 -*-
"""UI-арт: пиксельный шрифт (спрайт на каждую букву и цифру), кнопки с обводкой,
сердца/мана/иконки, фон лобби со спящими слизнями, логотип, превью установки,
и предметы в руках персонажа (оверлеи для каждой позы).

Всё рисуется кодом через engine.core.Cv — ни одного внешнего файла.
"""
import math

from engine.core import Cv, H, WHITE, lighten, darken, mix, reg, get

# --------------------------------------------------------------- палитра UI
UI_DARK = H('20202e')
UI_EDGE = H('12111c')
UI_PANEL = H('3a3448')
UI_PANEL_HI = H('544c68')
UI_PANEL_LO = H('262234')
GOLD = H('e8b13a')
GOLD_DK = H('a87421')
WOOD = H('7a5230')
STEEL = H('c9d4e4')
IRON = H('9aa3b0')
LEAF = H('4f8c3f')

# =========================================================================
#                          ПИКСЕЛЬНЫЙ ШРИФТ 5x7
# =========================================================================
# '#' — пиксель, '.' — пусто. Ширина строк = 5, высота = 7.
F = {
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#..##", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#.#.#", "#..##", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    # --- уникальные кириллические ---
    "Б": ("#####", "#....", "#....", "####.", "#...#", "#...#", "####."),
    "Г": ("#####", "#....", "#....", "#....", "#....", "#....", "#...."),
    "Д": ("..##.", ".#.#.", ".#.#.", ".#.#.", ".#.#.", "#####", "#...#"),
    "Ж": ("#.#.#", "#.#.#", "#.#.#", "#####", "#.#.#", "#.#.#", "#.#.#"),
    "З": (".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."),
    "И": ("#...#", "#...#", "#..##", "#.#.#", "##..#", "#...#", "#...#"),
    "Й": (".#.#.", "..#..", "#...#", "#..##", "#.#.#", "##..#", "#...#"),
    "Л": ("..###", ".#..#", ".#..#", ".#..#", ".#..#", "#...#", "#...#"),
    "П": ("#####", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#"),
    "У": ("#...#", "#...#", ".#.#.", "..#..", "..#..", ".#...", "##..."),
    "Ф": ("..#..", ".###.", "#.#.#", "#.#.#", ".###.", "..#..", "..#.."),
    "Ц": ("#...#", "#...#", "#...#", "#...#", "#...#", "#####", "....#"),
    "Ч": ("#...#", "#...#", "#...#", ".####", "....#", "....#", "....#"),
    "Ш": ("#.#.#", "#.#.#", "#.#.#", "#.#.#", "#.#.#", "#.#.#", "#####"),
    "Щ": ("#.#.#", "#.#.#", "#.#.#", "#.#.#", "#.#.#", "#####", "....#"),
    "Ъ": ("##...", ".#...", ".#...", ".###.", ".#..#", ".#..#", ".###."),
    "Ы": ("#...#", "#...#", "#...#", "###.#", "#..##", "#...#", "###.#"),
    "Ь": ("#....", "#....", "#....", "####.", "#...#", "#...#", "####."),
    "Э": (".###.", "#...#", "....#", "..###", "....#", "#...#", ".###."),
    "Ю": ("#..#.", "#.#.#", "#.#.#", "###.#", "#.#.#", "#.#.#", "#..#."),
    "Я": (".####", "#...#", "#...#", ".####", "..#.#", ".#..#", "#...#"),
    "Ё": ("#.#.#", ".....", "#####", "#....", "####.", "#....", "#####"),
    # --- знаки ---
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "\\": ("#....", "#....", ".#...", "..#..", "...#.", "....#", "....#"),
    "(": ("..##.", ".#...", ".#...", ".#...", ".#...", ".#...", "..##."),
    ")": (".##..", "...#.", "...#.", "...#.", "...#.", "...#.", ".##.."),
    "[": (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
    "]": (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
    "<": ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    ">": (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    "*": (".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#.##."),
    "#": (".#.#.", "#####", ".#.#.", ".#.#.", "#####", ".#.#.", "....."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    "\"": (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "|": ("..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "~": (".....", ".....", ".#..#", "#.##.", ".....", ".....", "....."),
    "·": (".....", ".....", ".....", "..#..", ".....", ".....", "....."),
    "×": (".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "....."),
    "↑": ("..#..", ".###.", "#.#.#", "..#..", "..#..", "..#..", "..#.."),
    "↓": ("..#..", "..#..", "..#..", "..#..", "#.#.#", ".###.", "..#.."),
    "←": (".....", "..#..", ".#...", "#####", ".#...", "..#..", "....."),
    "→": (".....", "..#..", "...#.", "#####", "...#.", "..#..", "....."),
    "°": (".##..", "#..#.", ".##..", ".....", ".....", ".....", "....."),
    "…": (".....", ".....", ".....", ".....", ".....", ".....", "#.#.#"),
    "«": (".....", "..#.#", ".#.#.", "#.#..", ".#.#.", "..#.#", "....."),
    "»": (".....", "#.#..", ".#.#.", "..#.#", ".#.#.", "#.#..", "....."),
}

# буквы, которые совпадают по форме с латинскими
ALIAS = {"А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O",
         "Р": "P", "С": "C", "Т": "T", "Х": "X"}
for _k, _v in ALIAS.items():
    F[_k] = F[_v]


def glyph_rows(ch):
    up = ch.upper()
    return F.get(ch) or F.get(up)


def glyph_cv(ch, col=WHITE):
    """Спрайт одной буквы: обрезан по ширине, высота 7."""
    rows = glyph_rows(ch)
    if rows is None:
        return None
    cols = [x for x in range(5) if any(r[x] == '#' for r in rows)]
    if not cols:
        c = Cv(3, 7)
        return c
    x0, x1 = min(cols), max(cols)
    c = Cv(x1 - x0 + 1, 7)
    for y, r in enumerate(rows):
        for x in range(x0, x1 + 1):
            if r[x] == '#':
                c.set(x - x0, y, col)
    return c


def build_font():
    """Каждая буква/цифра/знак — свой спрайт (белый, тонируется в игре)."""
    n = 0
    for ch in sorted(F.keys()):
        cv = glyph_cv(ch)
        if cv is None:
            continue
        reg("font", "g%04x" % ord(ch), cv, do_shade=False, do_outline=False, tags=["font"])
        n += 1
    return n


def text_cv(text, col=WHITE, tracking=1, scale=1):
    """Строка как один канвас (для логотипа и вывесок)."""
    glyphs = [glyph_cv(ch) for ch in text]
    w = sum((g.w if g else 3) + tracking for g in glyphs) - tracking
    c = Cv(max(1, w * scale), 7 * scale)
    x = 0
    for g in glyphs:
        if g:
            for (gx, gy), _ in g.p.items():
                for sy in range(scale):
                    for sx in range(scale):
                        c.set((x + gx) * scale + sx, gy * scale + sy, col)
            x += g.w + tracking
        else:
            x += 3 + tracking
    return c


# =========================================================================
#                        КНОПКИ / ПАНЕЛИ (nine-patch)
# =========================================================================
def button(state="norm", w=48, h=18):
    """Кнопка с пиксельной обводкой. Растягивается в игре как nine-patch."""
    c = Cv(w, h)
    if state == "press":
        base, hi, lo = darken(UI_PANEL, .18), UI_PANEL, UI_EDGE
    elif state == "hover":
        base, hi, lo = mix(UI_PANEL, GOLD, .22), lighten(UI_PANEL_HI, .12), UI_PANEL_LO
    elif state == "dis":
        base, hi, lo = H('2f2c3a'), H('3a3648'), UI_EDGE
    else:
        base, hi, lo = UI_PANEL, UI_PANEL_HI, UI_PANEL_LO
    c.rect(1, 1, w - 2, h - 2, base)
    c.rect(1, 1, w - 2, 2, hi)                       # верхний блик
    c.rect(1, h - 3, w - 2, h - 2, lo)               # нижняя тень
    c.rect(1, 1, 2, h - 2, lighten(base, .10))
    c.rect(w - 3, 1, w - 2, h - 2, darken(base, .12))
    # обводка 1px + скошенные углы (пиксельный стиль)
    edge = GOLD if state in ("hover", "press") else UI_EDGE
    c.rect(2, 0, w - 3, 0, edge)
    c.rect(2, h - 1, w - 3, h - 1, edge)
    c.rect(0, 2, 0, h - 3, edge)
    c.rect(w - 1, 2, w - 1, h - 3, edge)
    for (x, y) in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
        c.set(x, y, edge)
    if state == "hover":                              # уголки-«стрелки» выбора
        for (x, y) in ((2, 2), (3, 2), (2, 3), (w - 3, 2), (w - 4, 2), (w - 3, 3),
                       (2, h - 3), (3, h - 3), (2, h - 4), (w - 3, h - 3), (w - 4, h - 3),
                       (w - 3, h - 4)):
            c.set(x, y, lighten(GOLD, .35))
    return c


def panel(kind="normal", w=32, h=32):
    c = Cv(w, h)
    base = UI_PANEL if kind == "normal" else (H('1c1a26') if kind == "dark" else UI_PANEL_LO)
    c.rect(2, 2, w - 3, h - 3, base)
    c.rect(2, 2, w - 3, 3, lighten(base, .12))
    c.rect(2, h - 4, w - 3, h - 3, darken(base, .22))
    frame = GOLD if kind == "gold" else UI_EDGE
    c.rect(1, 1, w - 2, 1, frame)
    c.rect(1, h - 2, w - 2, h - 2, frame)
    c.rect(1, 1, 1, h - 2, frame)
    c.rect(w - 2, 1, w - 2, h - 2, frame)
    if kind == "gold":
        c.rect(2, 2, w - 3, 2, darken(GOLD, .35))
        for (x, y) in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
            c.set(x, y, lighten(GOLD, .4))
    else:
        c.rect(0, 2, 0, h - 3, UI_EDGE)
        c.rect(w - 1, 2, w - 1, h - 3, UI_EDGE)
        c.rect(2, 0, w - 3, 0, UI_EDGE)
        c.rect(2, h - 1, w - 3, h - 1, UI_EDGE)
    return c


# =========================================================================
#                       ИНДИКАТОРЫ: СЕРДЦА, МАНА, ИКОНКИ
# =========================================================================
def heart(state="full", col=H('e04358')):
    c = Cv(13, 12)
    dead = H('43394f')
    base = col if state != "empty" else dead
    c.ellipse(4, 4, 3.2, 3.0, base)
    c.ellipse(8.5, 4, 3.2, 3.0, base)
    c.tri((1, 5.5), (11.5, 5.5), (6.2, 11), base)
    if state == "half":
        for (x, y) in list(c.p.keys()):
            if x > 6:
                c.p[(x, y)] = dead
    if state != "empty":
        c.rect(3, 2, 4, 2, lighten(base, .55))
        c.set(2, 3, lighten(base, .35))
        c.rect(7, 8, 8, 8, darken(base, .25))
    return c


def mana_orb(state="full", col=H('4f8fe8')):
    c = Cv(11, 12)
    dead = H('333047')
    base = col if state != "empty" else dead
    c.tri((5, 0), (0, 6), (10, 6), base)
    c.tri((0, 6), (10, 6), (5, 11), base)
    if state == "half":
        for (x, y) in list(c.p.keys()):
            if x > 5:
                c.p[(x, y)] = dead
    if state != "empty":
        c.line(3, 4, 4, 7, lighten(base, .5))
        c.set(7, 7, darken(base, .3))
    return c


def icon(kind):
    c = Cv(14, 14)
    if kind == "coin":
        c.ellipse(7, 7, 5.4, 5.4, GOLD)
        c.ellipse(7, 7, 3.4, 3.4, lighten(GOLD, .25))
        c.rect(6, 4, 7, 10, GOLD_DK)
        c.set(4, 4, WHITE)
    elif kind == "armor":
        c.trapezoid(2, 11, 9, 3, 7, IRON)
        c.rect(3, 2, 10, 3, lighten(IRON, .3))
        c.line(7, 3, 7, 10, darken(IRON, .25))
    elif kind == "clock":
        c.ellipse(7, 7, 5.6, 5.6, H('cfd6e4'))
        c.ring(7, 7, 6, 6, UI_EDGE)
        c.line(7, 7, 7, 3, UI_EDGE)
        c.line(7, 7, 10, 8, UI_EDGE)
    elif kind == "level":
        c.tri((7, 1), (1, 8), (13, 8), GOLD)
        c.tri((1, 8), (13, 8), (7, 13), darken(GOLD, .2))
        c.set(5, 5, WHITE)
    elif kind == "bag":
        c.rect(2, 5, 11, 12, WOOD)
        c.rect(2, 5, 11, 6, lighten(WOOD, .25))
        c.line(5, 2, 5, 5, darken(WOOD, .3))
        c.line(8, 2, 8, 5, darken(WOOD, .3))
        c.rect(6, 8, 7, 10, GOLD)
    elif kind == "mob":
        c.ellipse(7, 8, 5.4, 4.4, H('7a3f5b'))
        c.set(5, 7, WHITE)
        c.set(9, 7, WHITE)
        c.rect(4, 10, 10, 10, darken(H('7a3f5b'), .3))
    elif kind == "save":
        c.rect(1, 1, 12, 12, H('4f6b8c'))
        c.rect(4, 1, 9, 5, H('cfd6e4'))
        c.rect(3, 8, 10, 12, lighten(H('4f6b8c'), .25))
        c.rect(6, 2, 7, 4, H('4f6b8c'))
    elif kind == "gear":
        c.ellipse(7, 7, 5.2, 5.2, IRON)
        c.ellipse(7, 7, 2.2, 2.2, UI_PANEL_LO)
        for i in range(8):
            ang = i / 8.0 * math.tau
            c.set(7 + math.cos(ang) * 6, 7 + math.sin(ang) * 6, lighten(IRON, .2))
    elif kind == "sound":
        c.tri((2, 7), (6, 3), (6, 11), H('cfd6e4'))
        c.rect(1, 5, 3, 9, H('cfd6e4'))
        c.ring(8, 7, 3, 4, H('7fe3ff'))
        c.ring(8, 7, 5, 6, mix(H('7fe3ff'), UI_EDGE, .4))
    return c


def ghost_marker(ok=True):
    """Рамка-превью установки постройки: показывает клетку, куда встанет объект."""
    c = Cv(32, 32)
    col = H('7fe86b') if ok else H('e8554f')
    for (x0, y0, x1, y1) in ((0, 0, 7, 1), (0, 0, 1, 7), (24, 0, 31, 1), (30, 0, 31, 7),
                             (0, 30, 7, 31), (0, 24, 1, 31), (24, 30, 31, 31), (30, 24, 31, 31)):
        c.rect(x0, y0, x1, y1, col)
    for x in range(2, 30, 4):
        c.set(x, 15, mix(col, UI_EDGE, .45))
        c.set(x, 16, mix(col, UI_EDGE, .45))
    return c


def checkbox(on=False):
    c = Cv(14, 14)
    c.rect(0, 0, 13, 13, UI_EDGE)
    c.rect(1, 1, 12, 12, UI_PANEL_LO)
    c.rect(1, 1, 12, 2, UI_PANEL)
    if on:
        c.line(3, 7, 6, 10, H('7fe86b'), 2)
        c.line(6, 10, 11, 3, H('7fe86b'), 2)
    return c


def slider_part(part="track"):
    if part == "track":
        c = Cv(16, 8)
        c.rect(0, 3, 15, 4, UI_EDGE)
        c.rect(1, 3, 14, 3, UI_PANEL_HI)
        return c
    c = Cv(8, 12)
    c.rect(1, 0, 6, 11, GOLD)
    c.rect(1, 0, 6, 1, lighten(GOLD, .4))
    c.rect(1, 10, 6, 11, GOLD_DK)
    c.rect(0, 2, 0, 9, UI_EDGE)
    c.rect(7, 2, 7, 9, UI_EDGE)
    return c


def arrow(dirn="right"):
    c = Cv(10, 10)
    if dirn == "right":
        c.tri((2, 1), (2, 9), (8, 5), GOLD)
    elif dirn == "left":
        c.tri((8, 1), (8, 9), (2, 5), GOLD)
    elif dirn == "up":
        c.tri((1, 8), (9, 8), (5, 2), GOLD)
    else:
        c.tri((1, 2), (9, 2), (5, 8), GOLD)
    return c


# =========================================================================
#                      ФОН ЛОББИ: СПЯЩИЕ СЛИЗНИ И ПЕЙЗАЖ
# =========================================================================
def slime_sleeping(col=H('6bc94a'), frame=0):
    """Милый спящий слизень: дышит (2 кадра), закрытые глаза, улыбка."""
    c = Cv(34, 24)
    squash = 0 if frame == 0 else 1
    body = col
    cx, cy = 17, 16 + squash
    c.ellipse(cx, cy, 13, 7.5 - squash, body)
    c.ellipse(cx, cy - 2, 11.5, 6.0 - squash, lighten(body, .10))
    c.rect(cx - 13, cy + 6 - squash, cx + 13, cy + 7 - squash, darken(body, .22))
    # блик и «желе»
    c.ellipse(cx - 6, cy - 4, 3.6, 2.0, lighten(body, .45))
    c.ellipse(cx + 7, cy - 1, 2.0, 1.2, lighten(body, .25))
    # закрытые глаза (дуги) и румянец
    for ex in (cx - 5, cx + 5):
        c.line(ex - 2, cy, ex, cy + 1, UI_EDGE)
        c.line(ex, cy + 1, ex + 2, cy, UI_EDGE)
    c.line(cx - 2, cy + 4, cx, cy + 5, UI_EDGE)
    c.line(cx, cy + 5, cx + 2, cy + 4, UI_EDGE)
    c.ellipse(cx - 8, cy + 3, 1.6, 1.0, mix(body, H('ff7a9e'), .55))
    c.ellipse(cx + 8, cy + 3, 1.6, 1.0, mix(body, H('ff7a9e'), .55))
    # капелька на макушке
    c.ellipse(cx + 10, cy - 6 + squash, 1.4, 2.0, lighten(body, .3))
    return c


def zzz(size=0):
    c = Cv(8, 8)
    col = H('dfe6ff')
    if size == 0:
        c.rect(1, 1, 5, 1, col)
        c.line(5, 1, 1, 5, col)
        c.rect(1, 5, 5, 5, col)
    elif size == 1:
        c.rect(1, 2, 6, 2, col)
        c.line(6, 2, 1, 6, col)
        c.rect(1, 6, 6, 6, col)
    else:
        c.rect(0, 0, 7, 1, col)
        c.line(7, 1, 0, 6, col)
        c.rect(0, 6, 7, 7, col)
    return c


def cloud(variant=0):
    c = Cv(48, 18)
    col = H('2f3a5b') if variant == 2 else H('3b4870')
    hi = lighten(col, .18)
    c.ellipse(14, 11, 12, 5.5, col)
    c.ellipse(26, 9, 10, 6.5, col)
    c.ellipse(36, 12, 9, 4.5, col)
    c.ellipse(20, 7, 7, 4.0, hi)
    c.rect(4, 13, 42, 14, darken(col, .18))
    return c


def hill(near=True):
    c = Cv(96, 40)
    base = H('2f5b3a') if near else H('27455b')
    for x in range(96):
        h = 18 + int(math.sin(x / 13.0) * 6 + math.sin(x / 5.0 + 1.7) * 2)
        c.rect(x, 40 - h, x, 39, base)
        c.rect(x, 40 - h, x, 40 - h, lighten(base, .22))
    if near:
        for x in range(3, 94, 7):
            c.set(x, 40 - (18 + int(math.sin(x / 13.0) * 6)) + 2, LEAF)
    return c


def moon():
    c = Cv(24, 24)
    c.ellipse(12, 12, 10, 10, H('f2eec9'))
    c.ellipse(12, 12, 8, 8, H('fffbe0'))
    c.ellipse(8, 9, 2.0, 1.6, H('e6dfba'))
    c.ellipse(15, 15, 2.6, 2.0, H('e6dfba'))
    c.ellipse(14, 7, 1.4, 1.2, H('e6dfba'))
    return c


def lantern_post():
    c = Cv(16, 40)
    c.rect(7, 10, 8, 39, H('4a4030'))
    c.rect(4, 38, 11, 39, H('3a3226'))
    c.rect(4, 4, 11, 10, H('ffd873'))
    c.rect(3, 3, 12, 4, H('6b5b3c'))
    c.rect(3, 10, 12, 11, H('6b5b3c'))
    c.ellipse(7.5, 7, 2.2, 2.6, H('fff4c0'))
    return c


def signboard(text="FARM"):
    """Деревянная табличка с надписью — на такие можно писать в игре."""
    body = H('a8763c')
    c = Cv(max(28, len(text) * 6 + 10), 22)
    w = c.w
    c.rect(1, 1, w - 2, 14, body)
    c.rect(1, 1, w - 2, 2, lighten(body, .28))
    c.rect(1, 13, w - 2, 14, darken(body, .28))
    c.rect(w // 2 - 1, 14, w // 2, 21, darken(body, .35))
    t = text_cv(text.upper(), darken(body, .62))
    c.blit(t, (w - t.w) // 2, 5)
    return c


def logo(word="FARM", col=GOLD, scale=3):
    """Крупная надпись для лобби: градиент, обводка, тень."""
    t = text_cv(word.upper(), col, tracking=1, scale=scale)
    c = Cv(t.w + 6, t.h + 8)
    for (x, y), _ in t.p.items():
        k = y / float(max(1, t.h - 1))
        c.set(x + 3, y + 2, mix(lighten(col, .45), darken(col, .35), k))
    # тень
    for (x, y) in list(c.p.keys()):
        if (x, y + 2) not in c.p:
            c.set(x, y + 2, H('3a2410'))
    return c


# =========================================================================
#                  ПРЕДМЕТ В РУКАХ: ПОЗЫ И ОВЕРЛЕИ
# =========================================================================
CW = CH = 32
WALK = ((0, 0, 0, 0, 0), (-1, 1, 2, 0, -1), (0, 0, 0, 0, 0), (2, 0, -1, 1, -1))
WALK_SIDE = ((0, 0, 0, 0, 0), (-2, 1, 3, 0, -1), (0, 0, 0, 0, 0), (3, 0, -2, 1, -1))
IDLE = ((0, 0, 0, 0, 0), (0, 0, 0, 0, -1))
DIRS = ("front", "side", "back")
ANIMS = {"idle": 2, "walk": 4, "attack": 2}


def pose(dirn, anim, frame):
    if anim == "walk":
        tbl = WALK_SIDE if dirn == "side" else WALK
    elif anim == "attack":
        return (1, 0, -1, 0, -1) if frame else (0, 0, 0, 0, 0)
    else:
        tbl = IDLE
    return tbl[frame % len(tbl)]


def hand_anchor(dirn, anim, frame):
    """Точка кисти в спрайте 32x32 — совпадает с art_chars.humanoid."""
    lx, lsh, rx, rsh, bob = pose(dirn, anim, frame)
    swing = -lx
    if dirn == "side":
        ax = 18 if anim != "attack" else 19
        return (ax + 3, 22 + bob + swing)
    if dirn == "front":
        return (23, 21 + bob - swing)
    return (9, 21 + bob + swing)


def _grip(c, x, y0, y1, col=WOOD):
    c.rect(x - 1, y0, x, y1, col)
    c.rect(x - 1, y0, x - 1, y1, darken(col, .3))


def hand_item(c, fam, x, y, p, angle="fwd"):
    """Рисует предмет в кисти. fam — семейство, p — параметры (цвета)."""
    tilt = {"fwd": 0, "up": -3, "strike": 3}[angle]
    blade = p.get("blade", STEEL)
    wood = p.get("wood", WOOD)
    gem = p.get("gem", H('7fe3ff'))
    metal = p.get("metal", IRON)
    L = p.get("len", 12)

    if fam == "sword":
        if angle == "strike":
            xe = min(x + int(L * .7), c.w - 2)
            c.rect(x - 1, y - 1, xe, y, blade)
            c.rect(x - 1, y - 2, xe - 1, y - 2, lighten(blade, .35))
            c.rect(x - 2, y - 3, x - 1, y + 2, p.get("guard", GOLD))
            _grip(c, x - 3, y - 1, y + 2, wood)
            if gem and p.get("jewel"):
                c.set(x - 4, y + 1, gem)
        else:
            top = y - L + tilt
            c.rect(x - 1, top, x, y, blade)
            c.rect(x - 1, top, x - 1, y, lighten(blade, .38))
            c.set(x, top, lighten(blade, .5))
            c.rect(x - 3, y + 1, x + 2, y + 1, p.get("guard", GOLD))
            _grip(c, x, y + 2, y + 5, wood)
            if p.get("jewel"):
                c.set(x - 1, y + 3, gem)
    elif fam == "dagger":
        top = y - 6 + tilt
        c.rect(x - 1, top, x, y, blade)
        c.rect(x - 2, y + 1, x + 1, y + 1, metal)
        _grip(c, x, y + 2, y + 4, wood)
    elif fam == "axe":
        c.line(x, y - L + tilt, x, y + 5, wood)
        head = y - L + 2 + tilt
        c.tri((x + 1, head - 2), (x + 1, head + 5), (x + 6, head + 1), blade)
        c.line(x + 1, head - 2, x + 6, head + 1, lighten(blade, .3))
        if p.get("double"):
            c.tri((x - 1, head - 2), (x - 1, head + 5), (x - 6, head + 1), darken(blade, .12))
    elif fam == "pick":
        c.line(x, y - L + tilt, x, y + 5, wood)
        head = y - L + tilt
        c.line(x - 5, head + 3, x + 5, head + 3, blade)
        c.line(x - 6, head + 5, x - 4, head + 2, blade)
        c.line(x + 6, head + 5, x + 4, head + 2, blade)
        c.set(x, head + 2, lighten(blade, .35))
    elif fam == "hoe":
        c.line(x, y - 11 + tilt, x, y + 5, wood)
        c.rect(x, y - 13 + tilt, x + 4, y - 12 + tilt, blade)
        c.rect(x + 3, y - 12 + tilt, x + 4, y - 10 + tilt, darken(blade, .2))
    elif fam == "scythe":
        c.line(x, y - 14 + tilt, x, y + 5, wood)
        c.crescent(x - 4, y - 13 + tilt, 7, 5, 2, blade, quad=(-1, 1))
    elif fam == "hammer":
        c.line(x, y - 10 + tilt, x, y + 5, wood)
        hy = y - 14 + tilt
        c.rect(x - 4, hy, x + 4, hy + 4, metal)
        c.rect(x - 4, hy, x + 4, hy, lighten(metal, .35))
        c.rect(x - 4, hy + 4, x + 4, hy + 4, darken(metal, .3))
    elif fam == "mace":
        c.line(x, y - 8 + tilt, x, y + 5, wood)
        hy = y - 11 + tilt
        c.ellipse(x, hy, 3.6, 3.6, metal)
        for i in range(6):
            ang = i / 6.0 * math.tau
            c.set(x + math.cos(ang) * 5, hy + math.sin(ang) * 5, lighten(metal, .25))
    elif fam == "spear":
        c.line(x, y - 15 + tilt, x, y + 6, wood)
        c.tri((x - 2, y - 15 + tilt), (x + 2, y - 15 + tilt), (x, y - 20 + tilt), blade)
        c.rect(x - 1, y - 15 + tilt, x, y - 14 + tilt, metal)
    elif fam == "bow":
        c.line(x + 1, y - 10 + tilt, x + 3, y - 3, wood)
        c.line(x + 3, y - 3, x + 1, y + 4, wood)
        c.line(x, y - 11 + tilt, x, y + 5, H('e8e0cf'))
        c.set(x + 4, y - 3, lighten(wood, .3))
    elif fam == "crossbow":
        c.rect(x - 1, y - 4, x + 5, y - 3, wood)
        c.rect(x - 4, y - 5, x + 1, y - 4, metal)
        c.line(x - 4, y - 8, x - 4, y - 1, H('e8e0cf'))
        c.rect(x, y - 3, x + 1, y + 3, wood)
    elif fam == "staff":
        top = y - 15 + tilt
        c.line(x, y + 5, x, top + 2, wood)
        c.line(x - 1, y + 4, x - 1, top + 3, darken(wood, .28))
        c.ellipse(x, top, 2.6, 2.6, gem)
        c.ring(x, top, 3.8, 3.8, mix(gem, WHITE, .25))
        c.set(x - 1, top - 1, lighten(gem, .55))
        if p.get("aura"):
            for i in range(4):
                ang = i / 4.0 * math.tau + .4
                c.set(x + math.cos(ang) * 5.5, top + math.sin(ang) * 5.5, gem)
    elif fam == "torch":
        c.line(x, y + 4, x, y - 6 + tilt, wood)
        c.ellipse(x, y - 9 + tilt, 2.2, 3.0, H('ff8a3c'))
        c.ellipse(x, y - 10 + tilt, 1.2, 1.8, H('ffe07a'))
    elif fam == "lantern":
        c.line(x, y - 7, x, y - 5, metal)
        c.rect(x - 2, y - 5, x + 2, y, H('ffd873'))
        c.ring(x, y - 2.5, 3, 3.4, metal)
        c.set(x, y - 3, H('fff4c0'))
    elif fam == "bucket":
        c.rect(x - 3, y - 2, x + 3, y + 4, metal)
        c.rect(x - 3, y - 2, x + 3, y - 2, lighten(metal, .3))
        c.rect(x - 2, y - 1, x + 2, y, p.get("fill", H('dfe8f5')))
        c.line(x - 3, y - 4, x + 3, y - 4, darken(metal, .2))
    elif fam == "can":
        c.rect(x - 3, y - 3, x + 2, y + 3, metal)
        c.line(x + 2, y - 2, x + 6, y - 4, metal)
        c.rect(x - 1, y - 5, x + 1, y - 4, darken(metal, .2))
        c.set(x + 6, y - 3, H('7fc9ff'))
    elif fam == "rod":
        c.line(x, y + 4, x + 1, y - 13 + tilt, wood)
        c.line(x + 1, y - 13 + tilt, x + 6, y - 8, H('e8e0cf'))
        c.set(x + 6, y - 7, H('9fe8ff'))
    elif fam == "pitchfork":
        c.line(x, y - 12 + tilt, x, y + 5, wood)
        c.rect(x - 3, y - 14 + tilt, x + 3, y - 13 + tilt, metal)
        for dx in (-3, 0, 3):
            c.line(x + dx, y - 18 + tilt, x + dx, y - 14 + tilt, metal)
    elif fam == "shield":
        c.trapezoid(y - 6, y + 4, 9, 4, x, p.get("base", WOOD))
        c.rect(x - 4, y - 6, x + 4, y - 5, p.get("band", IRON))
        c.ellipse(x, y - 1, 1.8, 1.8, p.get("boss", GOLD))
    return c


#   предмет -> (семейство, параметры). Ключ = ключ предмета в data.ITEMS.
HAND_ITEMS = {
    "axe_wood": ("axe", dict(blade=H('b9c4d4'), len=11)),
    "axe_battle": ("axe", dict(blade=H('d8e2f0'), len=13, double=True)),
    "pickaxe_iron": ("pick", dict(blade=IRON, len=12)),
    "pickaxe_diamond": ("pick", dict(blade=H('bff5ff'), len=13)),
    "hoe_iron": ("hoe", dict(blade=IRON)),
    "scythe_harvest": ("scythe", dict(blade=H('d8e2f0'))),
    "hammer_smith": ("hammer", dict(metal=H('8f98a8'))),
    "warhammer": ("hammer", dict(metal=H('cfd6e4'))),
    "mace_spiked": ("mace", dict(metal=H('9aa3b0'))),
    "pitchfork": ("pitchfork", dict(metal=STEEL)),
    "watering_can": ("can", dict(metal=H('b9c4d4'))),
    "fishing_rod": ("rod", dict()),
    "torch": ("torch", dict()),
    "lantern": ("lantern", dict(metal=H('8f98a8'))),
    "bucket": ("bucket", dict(metal=H('b9c4d4'))),
    "sword_iron": ("sword", dict(blade=H('b9c4d4'), len=11)),
    "sword_steel": ("sword", dict(blade=H('d8e2f0'), len=12)),
    "sword_gold": ("sword", dict(blade=H('f0cf6b'), guard=H('a87421'), len=12, jewel=True)),
    "sword_flame": ("sword", dict(blade=H('ff8a3c'), guard=GOLD, len=13, jewel=True,
                                  gem=H('ffd23c'))),
    "sword_frost": ("sword", dict(blade=H('cfeeff'), guard=H('7fb0d4'), len=13, jewel=True,
                                  gem=H('9fe8ff'))),
    "sword_void": ("sword", dict(blade=H('b06bff'), guard=H('3a2f5b'), len=14, jewel=True,
                                 gem=H('e0b0ff'))),
    "sword_diamond": ("sword", dict(blade=H('bff5ff'), guard=H('7fe3ff'), len=14, jewel=True)),
    "greatsword": ("sword", dict(blade=H('e2eaf5'), guard=GOLD, len=16)),
    "dagger_bone": ("dagger", dict(blade=H('e6e2d0'))),
    "spear_iron": ("spear", dict(blade=STEEL)),
    "spear_jungle": ("spear", dict(blade=H('9adf6b'), wood=H('5b7a3a'))),
    "bow_hunter": ("bow", dict()),
    "crossbow": ("crossbow", dict()),
    "shield_wood": ("shield", dict(base=WOOD, band=IRON)),
    "shield_iron": ("shield", dict(base=H('9aa3b0'), band=H('cfd6e4'))),
    "shield_royal": ("shield", dict(base=H('4a5bbf'), band=GOLD, boss=H('bff5ff'))),
    "staff_apprentice": ("staff", dict(gem=H('7fe3ff'))),
    "staff_fire": ("staff", dict(gem=H('ff8a3c'), aura=True)),
    "staff_frost": ("staff", dict(gem=H('9fe8ff'), aura=True)),
    "staff_nature": ("staff", dict(gem=H('a8f06b'), wood=H('5b7a3a'), aura=True)),
    "staff_void": ("staff", dict(gem=H('b06bff'), wood=H('3a2f4a'), aura=True)),
    "staff_sun": ("staff", dict(gem=H('fff2a8'), aura=True)),
    "staff_storm": ("staff", dict(gem=H('fff06b'), aura=True)),
    "staff_blood": ("staff", dict(gem=H('ff2f4f'), wood=H('4a2020'), aura=True)),
    "staff_sand": ("staff", dict(gem=H('ffd23c'), wood=H('a8926b'), aura=True)),
    "staff_bog": ("staff", dict(gem=H('9aff6b'), wood=H('4a5b3a'), aura=True)),
    "staff_crystal": ("staff", dict(gem=H('bff5ff'), aura=True)),
    "staff_archmage": ("staff", dict(gem=H('e0b0ff'), wood=H('6b4fa8'), aura=True)),
}


def build_hands():
    """Оверлеи «предмет в руке» для каждой позы: hands/<item>_<dir>_<anim>_<frame>."""
    n = 0
    for key, (fam, params) in sorted(HAND_ITEMS.items()):
        for dirn in DIRS:
            for anim, nf in ANIMS.items():
                for f in range(nf):
                    hx, hy = hand_anchor(dirn, anim, f)
                    angle = "fwd"
                    if anim == "attack":
                        angle = "up" if f == 0 else "strike"
                    c = Cv(CW, CH)
                    hand_item(c, fam, hx, hy, params, angle)
                    reg("hands", "%s_%s_%s_%d" % (key, dirn, anim, f), c,
                        do_shade=False, do_outline=True, tags=["hand", dirn, anim])
                    n += 1
    return n


# =========================================================================
UI = {
    "btn_norm": lambda: button("norm"), "btn_hover": lambda: button("hover"),
    "btn_press": lambda: button("press"), "btn_dis": lambda: button("dis"),
    "panel_frame": lambda: panel("normal"), "panel_dark": lambda: panel("dark"),
    "panel_gold": lambda: panel("gold"),
    "hp_heart_full": lambda: heart("full"), "hp_heart_half": lambda: heart("half"),
    "hp_heart_empty": lambda: heart("empty"),
    "mp_orb_full": lambda: mana_orb("full"), "mp_orb_half": lambda: mana_orb("half"),
    "mp_orb_empty": lambda: mana_orb("empty"),
    "icon_coin": lambda: icon("coin"), "icon_armor": lambda: icon("armor"),
    "icon_clock": lambda: icon("clock"), "icon_level": lambda: icon("level"),
    "icon_bag": lambda: icon("bag"), "icon_mob": lambda: icon("mob"),
    "icon_save": lambda: icon("save"), "icon_gear": lambda: icon("gear"),
    "icon_sound": lambda: icon("sound"),
    "ghost_ok": lambda: ghost_marker(True), "ghost_bad": lambda: ghost_marker(False),
    "check_on": lambda: checkbox(True), "check_off": lambda: checkbox(False),
    "slider_track": lambda: slider_part("track"), "slider_knob": lambda: slider_part("knob"),
    "arrow_left": lambda: arrow("left"), "arrow_right": lambda: arrow("right"),
    "arrow_up": lambda: arrow("up"), "arrow_down": lambda: arrow("down"),
    "menu_cloud_0": lambda: cloud(0), "menu_cloud_1": lambda: cloud(1),
    "menu_cloud_2": lambda: cloud(2),
    "menu_hill_near": lambda: hill(True), "menu_hill_far": lambda: hill(False),
    "menu_moon": moon, "menu_lantern": lantern_post,
    "slime_sleep_green_0": lambda: slime_sleeping(H('6bc94a'), 0),
    "slime_sleep_green_1": lambda: slime_sleeping(H('6bc94a'), 1),
    "slime_sleep_blue_0": lambda: slime_sleeping(H('5b9fe8'), 0),
    "slime_sleep_blue_1": lambda: slime_sleeping(H('5b9fe8'), 1),
    "slime_sleep_pink_0": lambda: slime_sleeping(H('e87fb0'), 0),
    "slime_sleep_pink_1": lambda: slime_sleeping(H('e87fb0'), 1),
    "zzz_0": lambda: zzz(0), "zzz_1": lambda: zzz(1), "zzz_2": lambda: zzz(2),
    "sign_blank": lambda: signboard("   "),
    "logo_farm": lambda: logo("FARM", GOLD, 3),
    "logo_survival": lambda: logo("SURVIVAL", H('e8e2d0'), 2),
}

NO_OUTLINE = ("panel", "btn", "slider", "check", "menu_hill", "logo", "sign_blank")


def build():
    build_font()
    for n, fn in sorted(UI.items()):
        out = n.startswith(("hp_heart", "mp_orb", "icon_", "arrow_", "slime_", "zzz",
                            "menu_cloud", "menu_moon", "menu_lantern"))
        reg("ui", n, fn(), do_shade=False, do_outline=out, tags=["ui"])
    build_hands()
