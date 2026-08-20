# -*- coding: utf-8 -*-
"""UI-каркас: nine-patch панели и кнопки со спрайтами, чекбоксы, слайдеры,
и настройки игры (полный экран, громкость, сложность, размер мира)."""
import json

import pygame

from game.paths import ROOT, SAVE_DIR, SETTINGS_PATH, ensure_save_dir  # noqa: F401

GOLD = (232, 177, 58)
TEXT = (236, 234, 244)
DIM = (156, 152, 174)
EDGE = (18, 17, 28)


# ============================================================ nine-patch
def nine(surf, assets, key, rect, corner=6):
    """Растягивает спрайт как nine-patch: углы 1:1, края тянутся."""
    src = assets.get(key)
    if src is None:
        pygame.draw.rect(surf, (48, 44, 62), rect)
        return
    sw, sh = src.get_size()
    c = min(corner * assets.scale, sw // 2, sh // 2)
    x, y, w, h = rect
    w, h = max(c * 2 + 1, int(w)), max(c * 2 + 1, int(h))
    x, y = int(x), int(y)
    mid_w, mid_h = w - c * 2, h - c * 2
    src_mid_w, src_mid_h = sw - c * 2, sh - c * 2

    def part(sx, sy, sw_, sh_, dx, dy, dw, dh):
        if sw_ <= 0 or sh_ <= 0 or dw <= 0 or dh <= 0:
            return
        piece = src.subsurface(pygame.Rect(sx, sy, sw_, sh_))
        if (dw, dh) != (sw_, sh_):
            piece = pygame.transform.scale(piece, (dw, dh))
        surf.blit(piece, (dx, dy))

    part(0, 0, c, c, x, y, c, c)
    part(sw - c, 0, c, c, x + w - c, y, c, c)
    part(0, sh - c, c, c, x, y + h - c, c, c)
    part(sw - c, sh - c, c, c, x + w - c, y + h - c, c, c)
    part(c, 0, src_mid_w, c, x + c, y, mid_w, c)
    part(c, sh - c, src_mid_w, c, x + c, y + h - c, mid_w, c)
    part(0, c, c, src_mid_h, x, y + c, c, mid_h)
    part(sw - c, c, c, src_mid_h, x + w - c, y + c, c, mid_h)
    part(c, c, src_mid_w, src_mid_h, x + c, y + c, mid_w, mid_h)


def panel(surf, assets, rect, kind="normal"):
    nine(surf, assets, {"normal": "ui/panel_frame", "dark": "ui/panel_dark",
                        "gold": "ui/panel_gold"}.get(kind, "ui/panel_frame"), rect, corner=4)


class Button(object):
    """Кнопка со спрайтом, пиксельной обводкой и подписью спрайтовым шрифтом."""

    def __init__(self, rect, label, action=None, icon=None, enabled=True, scale=2):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.icon = icon
        self.enabled = enabled
        self.scale = scale
        self.hover = False
        self.pressed = 0.0

    def draw(self, surf, assets, selected=False):
        state = "dis" if not self.enabled else (
            "press" if self.pressed > 0 else ("hover" if (self.hover or selected) else "norm"))
        nine(surf, assets, "ui/btn_%s" % state, self.rect, corner=5)
        col = DIM if not self.enabled else (GOLD if (selected or self.hover) else TEXT)
        tx = self.rect.x + 14
        if self.icon:
            ic = assets.get(self.icon)
            if ic:
                surf.blit(ic, (tx, self.rect.centery - ic.get_height() // 2))
                tx += ic.get_width() + 8
        pix = assets.pix
        room = max(8, self.rect.right - tx - 10)          # подпись не вылезает из кнопки
        img = pix.render(pix.fit(self.label, room, self.scale), col, self.scale, shadow=True)
        surf.blit(img, (tx, self.rect.centery - img.get_height() // 2))

    def hit(self, pos):
        return self.enabled and self.rect.collidepoint(pos)


def checkbox(surf, assets, pos, on, label=None, scale=2):
    img = assets.get("ui/check_on" if on else "ui/check_off")
    r = pygame.Rect(pos[0], pos[1], img.get_width() if img else 20,
                    img.get_height() if img else 20)
    if img:
        surf.blit(img, pos)
    if label:
        assets.pix.draw(surf, label, (r.right + 10, r.centery - assets.pix.height(scale) // 2),
                        TEXT, scale, max_w=max(20, surf.get_width() - r.right - 20))
    return r


def slider(surf, assets, rect, frac, label=None, scale=2):
    rect = pygame.Rect(rect)
    nine(surf, assets, "ui/slider_track", rect, corner=3)
    knob = assets.get("ui/slider_knob")
    kx = rect.x + int((rect.w - (knob.get_width() if knob else 8)) * max(0.0, min(1.0, frac)))
    if knob:
        surf.blit(knob, (kx, rect.centery - knob.get_height() // 2))
    if label:
        assets.pix.draw(surf, label, (rect.right + 12, rect.centery - assets.pix.height(scale) // 2),
                        TEXT, scale, max_w=max(20, surf.get_width() - rect.right - 24))
    return rect


# ============================================================ настройки
DEFAULTS = {
    "fullscreen": False,
    "music": .55,
    "difficulty": "normal",       # easy | normal | hard
    "world_size": "big",          # normal | big | huge
    "show_fps": False,
    "nick": "",
    "vsync": True,
}

DIFFICULTY = {
    "easy":   {"name": "Спокойная", "mob_hp": .8, "mob_dmg": .7, "budget": .8, "loot": 1.2},
    "normal": {"name": "Обычная", "mob_hp": 1.0, "mob_dmg": 1.0, "budget": 1.0, "loot": 1.0},
    "hard":   {"name": "Суровая", "mob_hp": 1.35, "mob_dmg": 1.4, "budget": 1.35, "loot": .9},
}

WORLD_SIZE = {"normal": 176, "big": 260, "huge": 340}


class Settings(dict):
    def __init__(self):
        dict.__init__(self, DEFAULTS)
        self.load()

    def load(self):
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            for k, v in data.items():
                if k in DEFAULTS:
                    self[k] = v
        except Exception:
            pass
        return self

    def save(self):
        ensure_save_dir()
        try:
            with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
                json.dump(dict(self), f, ensure_ascii=False, indent=1)
            return True
        except Exception:
            return False

    # ---- удобные свойства ----
    @property
    def diff(self):
        return DIFFICULTY.get(self["difficulty"], DIFFICULTY["normal"])

    @property
    def world_tiles(self):
        return WORLD_SIZE.get(self["world_size"], WORLD_SIZE["big"])

    def cycle(self, key):
        if key == "difficulty":
            order = ["easy", "normal", "hard"]
        elif key == "world_size":
            order = ["normal", "big", "huge"]
        else:
            return self[key]
        i = (order.index(self[key]) + 1) % len(order) if self[key] in order else 0
        self[key] = order[i]
        return self[key]
