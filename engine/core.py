# -*- coding: utf-8 -*-
"""Мини-движок пиксель-арта: канвас на словаре пикселей, примитивы,
автоматический свет сверху-слева, контур, тень, упаковка атласа."""
import math
import random

from PIL import Image, ImageDraw

BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)
OUTLINE_TINT = (25, 21, 39, 255)


def H(s):
    """'ff8a3c' -> RGBA"""
    s = s.lstrip('#')
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


def mix(a, b, t):
    return (round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t),
            round(a[2] + (b[2] - a[2]) * t), max(a[3], 1))


def lighten(c, t=0.25):
    return mix(c, WHITE, t)


def darken(c, t=0.25):
    return mix(c, BLACK, t)


class Cv(object):
    """Пиксельный канвас. Пиксели хранятся в dict -> любые слои без блендинга."""

    __slots__ = ("w", "h", "p")

    def __init__(self, w, h):
        self.w, self.h = int(w), int(h)
        self.p = {}

    # ---------------- примитивы ----------------
    def set(self, x, y, c):
        if c is None:
            return
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[(x, y)] = c

    def get(self, x, y):
        return self.p.get((int(x), int(y)))

    def has(self, x, y):
        return (int(x), int(y)) in self.p

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = int(round(min(x0, x1))), int(round(max(x0, x1)))
        y0, y1 = int(round(min(y0, y1))), int(round(max(y0, y1)))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        if rx <= 0 or ry <= 0:
            return
        for y in range(int(math.floor(cy - ry)), int(math.ceil(cy + ry)) + 1):
            for x in range(int(math.floor(cx - rx)), int(math.ceil(cx + rx)) + 1):
                if ((x - cx) / float(rx)) ** 2 + ((y - cy) / float(ry)) ** 2 <= 1.02:
                    self.set(x, y, c)

    def ring(self, cx, cy, rx, ry, c):
        outer, inner = Cv(self.w, self.h), Cv(self.w, self.h)
        outer.ellipse(cx, cy, rx, ry, c)
        inner.ellipse(cx, cy, rx - 1, ry - 1, c)
        for k, v in outer.p.items():
            if k not in inner.p:
                self.p[k] = v

    def line(self, x0, y0, x1, y1, c, thick=1):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        r = thick // 2
        while True:
            if thick <= 1:
                self.set(x0, y0, c)
            else:
                for yy in range(y0 - r, y0 + r + 1):
                    for xx in range(x0 - r, x0 + r + 1):
                        self.set(xx, yy, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def tri(self, p0, p1, p2, c):
        xs, ys = (p0[0], p1[0], p2[0]), (p0[1], p1[1], p2[1])

        def side(a, b, px, py):
            return (b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])

        for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
            for x in range(int(math.floor(min(xs))), int(math.ceil(max(xs))) + 1):
                d0, d1, d2 = side(p0, p1, x, y), side(p1, p2, x, y), side(p2, p0, x, y)
                if (d0 >= -.5 and d1 >= -.5 and d2 >= -.5) or (d0 <= .5 and d1 <= .5 and d2 <= .5):
                    self.set(x, y, c)

    def trapezoid(self, ytop, ybot, wtop, wbot, cx, c):
        n = max(1, ybot - ytop)
        for i, y in enumerate(range(int(ytop), int(ybot) + 1)):
            w = wtop + (wbot - wtop) * (i / float(n))
            self.rect(cx - w / 2.0, y, cx + w / 2.0 - 0.01, y, c)

    def crescent(self, cx, cy, rx, ry, thick, col, quad=(-1, 1)):
        """Дуга-серп в заданном квадранте (для косы, клинков, рогов)."""
        inner = 1.0 - thick / float(max(1, min(rx, ry)))
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                d = math.hypot((x - cx) / float(rx), (y - cy) / float(ry))
                if inner <= d <= 1.0 and (x - cx) * quad[0] >= 0 and (y - cy) * quad[1] >= 0:
                    self.set(x, y, col if d < (1.0 + inner) / 2 else darken(col, .16))

    # ---------------- текстуры / правка ----------------
    def speckle(self, box, c, density=.2, seed=0, only_existing=True):
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                if rnd.random() < density and (self.has(x, y) or not only_existing):
                    self.set(x, y, c)

    def dither_shade(self, box=None, dens=.10, seed=1, up=False, only_hue=None):
        """Дизеринг для объёма: случайно осветляем/затемняем существующие пиксели."""
        rnd = random.Random(seed)
        x0, y0, x1, y1 = box or (0, 0, self.w - 1, self.h - 1)
        for (x, y) in list(self.p.keys()):
            if not (x0 <= x <= x1 and y0 <= y <= y1) or rnd.random() > dens:
                continue
            col = self.p[(x, y)]
            if only_hue == "green" and not (col[1] > col[0] and col[1] > col[2]):
                continue
            self.p[(x, y)] = lighten(col, .18) if up else darken(col, .16)

    def shade_area(self, box, t=.2, up=True):
        x0, y0, x1, y1 = box
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                cur = self.get(x, y)
                if cur:
                    self.set(x, y, lighten(cur, t) if up else darken(cur, t))

    def blit(self, other, ox=0, oy=0):
        for (x, y), c in other.p.items():
            self.set(x + ox, y + oy, c)

    def offset(self, dx, dy):
        np_ = {}
        for (x, y), c in self.p.items():
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.w and 0 <= ny < self.h:
                np_[(nx, ny)] = c
        self.p = np_

    def mirror_x(self, axis=None):
        ax = (self.w - 1) / 2.0 if axis is None else axis
        for (x, y), c in list(self.p.items()):
            nx = int(round(2 * ax - x))
            if 0 <= nx < self.w:
                self.p[(nx, y)] = c

    def flipped(self):
        out = Cv(self.w, self.h)
        for (x, y), c in self.p.items():
            out.p[(self.w - 1 - x, y)] = c
        return out

    # ---------------- пост-обработка ----------------
    def shade(self, up=.22, down=.20, side=.10):
        snap = dict(self.p)
        for (x, y), c in snap.items():
            if (x, y - 1) not in snap:
                self.p[(x, y)] = lighten(c, up)
            elif (x, y + 1) not in snap:
                self.p[(x, y)] = darken(c, down)
            elif (x - 1, y) not in snap:
                self.p[(x, y)] = lighten(c, side)
            elif (x + 1, y) not in snap:
                self.p[(x, y)] = darken(c, side)

    def outline(self, t=.68, diag=True, fixed=None):
        snap = dict(self.p)
        offs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diag:
            offs += [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        add = {}
        for (x, y), c in snap.items():
            for dx, dy in offs:
                px, py = x + dx, y + dy
                if (px, py) in snap or (px, py) in add:
                    continue
                if 0 <= px < self.w and 0 <= py < self.h:
                    add[(px, py)] = fixed if fixed else mix(darken(c, t), OUTLINE_TINT, .5)
        self.p.update(add)

    def drop_shadow(self, cx=None, cy=None, rx=None, ry=2, alpha=90):
        cx = (self.w - 1) / 2.0 if cx is None else cx
        ys = [y for (_, y) in self.p.keys()] or [self.h - 1]
        cy = max(ys) if cy is None else cy
        rx = self.w * .28 if rx is None else rx
        sh = Cv(self.w, self.h)
        sh.ellipse(cx, cy, rx, ry, (0, 0, 0, alpha))
        for k, v in sh.p.items():
            if k not in self.p:
                self.p[k] = v

    def to_image(self, scale=1):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        px = img.load()
        for (x, y), c in self.p.items():
            px[x, y] = c
        if scale != 1:
            img = img.resize((self.w * scale, self.h * scale), Image.NEAREST)
        return img


# ============================= реестр спрайтов =============================
SPRITES = []
_INDEX = {}


def reg(cat, name, cv, do_shade=True, do_outline=True, shadow=False, tags=None):
    if shadow:
        cv.drop_shadow()
    if do_shade:
        cv.shade()
    if do_outline:
        cv.outline()
    rec = {"cat": cat, "name": name, "img": cv.to_image(), "tags": tags or []}
    SPRITES.append(rec)
    _INDEX["%s/%s" % (cat, name)] = rec
    return cv


def get(key):
    return _INDEX.get(key)


def clear():
    del SPRITES[:]
    _INDEX.clear()


def pack_atlas(sprites, pad=1, max_w=1024):
    """Простой полочный упаковщик -> (Image, {key: {x,y,w,h}})."""
    items = sorted(sprites, key=lambda s: (-s["img"].size[1], -s["img"].size[0]))
    x = y = row_h = 0
    frames, placed = {}, []
    for s in items:
        w, h = s["img"].size
        if x + w > max_w:
            x = 0
            y += row_h + pad
            row_h = 0
        placed.append((s, x, y))
        frames["%s/%s" % (s["cat"], s["name"])] = {"x": x, "y": y, "w": w, "h": h}
        x += w + pad
        row_h = max(row_h, h)
    atlas = Image.new("RGBA", (max_w, max(1, y + row_h)), (0, 0, 0, 0))
    for s, px, py in placed:
        atlas.paste(s["img"], (px, py))
    return atlas, frames


def contact_sheet(sprites, scale=4, cols=10, label=True, bg=(28, 26, 38, 255)):
    if not sprites:
        return Image.new("RGBA", (1, 1))
    cw = max(s["img"].size[0] for s in sprites) * scale + 8
    ch = max(s["img"].size[1] for s in sprites) * scale + (18 if label else 8)
    rows = int(math.ceil(len(sprites) / float(cols)))
    sheet = Image.new("RGBA", (cw * cols, ch * rows), bg)
    d = ImageDraw.Draw(sheet)
    for i, s in enumerate(sprites):
        r, c = divmod(i, cols)
        big = s["img"].resize((s["img"].size[0] * scale, s["img"].size[1] * scale), Image.NEAREST)
        sheet.alpha_composite(big, (c * cw + (cw - big.size[0]) // 2, r * ch + 4))
        if label:
            d.text((c * cw + 3, r * ch + ch - 13), s["name"][:24], fill=(210, 210, 225, 255))
    return sheet
