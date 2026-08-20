#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Оффлайн-рендер сцены игры в PNG через Pillow (без pygame и без окна).
Удобно, чтобы посмотреть, как выглядит мир, или сделать скриншоты для README.

    python tools/render_preview.py --out preview.png --biome forest --night
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import data                      # noqa: E402
from game.world import World               # noqa: E402
from game.worldgen import TILE             # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
SCALE = 2
TS = TILE * SCALE
_cache = {}


def spr(key):
    if key not in _cache:
        p = os.path.join(SPR, key + ".png")
        try:
            img = Image.open(p).convert("RGBA")
        except Exception:
            img = None
        if img is not None and SCALE != 1:
            img = img.resize((img.size[0] * SCALE, img.size[1] * SCALE), Image.NEAREST)
        _cache[key] = img
    return _cache[key]


def render(world, w=960, h=540, night=False, hud=True):
    p = world.player
    lv = world.level
    camx, camy = p.x * SCALE - w / 2, p.y * SCALE - h / 2
    out = Image.new("RGBA", (w, h), (18, 16, 26, 255))
    tx0, ty0 = max(0, int(camx // TS)), max(0, int(camy // TS))
    for ty in range(ty0, min(lv.h, ty0 + h // TS + 2)):
        for tx in range(tx0, min(lv.w, tx0 + w // TS + 2)):
            img = spr(lv.tilenames[lv.floor[ty][tx]])
            if img:
                out.alpha_composite(img, (int(tx * TS - camx), int(ty * TS - camy)))
    items = []
    for ty in range(ty0 - 2, min(lv.h, ty0 + h // TS + 3)):
        for tx in range(tx0 - 2, min(lv.w, tx0 + w // TS + 3)):
            st = lv.statics.get((tx, ty))
            if st:
                items.append((st.y, "static", st))
    for m in world.mobs:
        items.append((m.y, "mob", m))
    for n in (world.npcs if world.cur == "overworld" else []):
        items.append((n.y, "npc", n))
    for d in world.drops:
        items.append((d.y, "drop", d))
    items.append((p.y, "player", p))
    items.sort(key=lambda i: i[0])
    for (_, kind, o) in items:
        if kind == "static":
            img = spr(o.sprite)
            if img:
                out.alpha_composite(img, (int(o.tx * TS - camx + (TS - img.size[0]) // 2),
                                          int(o.ty * TS - camy + TS - img.size[1])))
                if o.kind == "plot" and o.data.get("crop"):
                    c = spr("flora/crop_%s_%d" % (o.data["crop"], o.data.get("stage", 0)))
                    if c:
                        out.alpha_composite(c, (int(o.tx * TS - camx + (TS - c.size[0]) // 2),
                                                int(o.ty * TS - camy + TS - c.size[1])))
        elif kind == "player":
            img = spr("player/%s_%s_%s_%d" % (p.sprite_base, p.dirn, p.anim, p.frame))
            if img:
                if p.flip:
                    img = img.transpose(Image.FLIP_LEFT_RIGHT)
                out.alpha_composite(img, (int(p.x * SCALE - camx - img.size[0] // 2),
                                          int(p.y * SCALE - camy - img.size[1] + 10)))
        elif kind in ("mob", "npc"):
            img = spr(o.sprite_key())
            if img:
                if o.flip:
                    img = img.transpose(Image.FLIP_LEFT_RIGHT)
                out.alpha_composite(img, (int(o.x * SCALE - camx - img.size[0] // 2),
                                          int(o.y * SCALE - camy - img.size[1] + 10)))
        elif kind == "drop":
            img = spr(data.item_sprite(o.item))
            if img:
                out.alpha_composite(img, (int(o.x * SCALE - camx - img.size[0] // 2),
                                          int(o.y * SCALE - camy - img.size[1] // 2)))
    if night:
        dark = Image.new("RGBA", (w, h), (6, 8, 22, 205))
        dd = ImageDraw.Draw(dark)
        for (lx, ly, r) in world.light_sources():
            rr = int(r * SCALE * .8)
            cx, cy = int(lx * SCALE - camx), int(ly * SCALE - camy)
            for i in range(18, 0, -1):
                rad = int(rr * i / 18.0)
                a = int(205 * (i / 18.0) ** 1.4)
                dd.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(6, 8, 22, 205 - a))
        out.alpha_composite(dark)
    if hud:
        d = ImageDraw.Draw(out)
        d.rectangle([0, 0, w, 54], fill=(24, 22, 34, 235))
        def bar(x, y, ww, hh, frac, col, label):
            d.rectangle([x, y, x + ww, y + hh], fill=(52, 48, 66, 255))
            d.rectangle([x, y, x + int(ww * max(0, min(1, frac))), y + hh], fill=col)
            d.text((x + 4, y + 1), label, fill=(245, 245, 250))
        bar(10, 8, 170, 14, p.hp / p.max_hp, (212, 59, 79), "HP %d/%d" % (p.hp, p.max_hp))
        bar(10, 28, 170, 10, p.hunger / 100.0, (201, 118, 47), "Голод")
        bar(192, 8, 150, 10, p.sanity / 100.0, (168, 107, 255), "Рассудок")
        bar(192, 24, 150, 10, p.mana / max(1, p.max_mana), (60, 107, 224), "Мана")
        bar(192, 38, 150, 8, p.stamina / 100.0, (224, 192, 79), "Бодрость")
        d.text((356, 8), "День %d · %s · %s" % (world.day, world.phase,
                                                data.BIOMES[world.biome]["name"]),
               fill=(235, 233, 243))
        d.text((356, 28), "Ур.%d · %s" % (p.level, data.item_name(p.held) if p.held else "—"),
               fill=(170, 168, 185))
        # хотбар
        x0 = w // 2 - 5 * 44
        for i in range(10):
            x = x0 + i * 44
            y = h - 52
            d.rectangle([x, y, x + 40, y + 40], fill=(40, 37, 52, 240),
                        outline=(232, 177, 58) if i == p.sel else (26, 24, 34))
            it = p.slots[i]
            if it[0]:
                ic = spr(data.item_sprite(it[0]))
                if ic:
                    ic = ic.resize((28, 28), Image.NEAREST)
                    out.alpha_composite(ic, (x + 6, y + 6))
                if it[1] > 1:
                    d.text((x + 26, y + 26), str(it[1]), fill=(240, 240, 250))
        if world.active_boss and world.active_boss.alive:
            b = world.active_boss
            bw = 520
            bx = w // 2 - bw // 2
            d.rectangle([bx, 62, bx + bw, 82], fill=(90, 30, 40, 240))
            d.rectangle([bx, 62, bx + int(bw * b.hp / b.max_hp), 82], fill=(226, 64, 78, 255))
            d.text((bx + 8, 66), "%s  %d/%d" % (b.name, int(b.hp), b.max_hp), fill=(255, 255, 255))
    return out.convert("RGB")


def scene(biome="forest", seed=11, night=False, boss=False, walk=180):
    """Ставит игрока в нужный биом (или к боссу) и рендерит кадр."""
    w = World(seed, "player_hero")
    p = w.player
    if biome == "cave":
        w.enter_cave(0)
    elif biome != "farm":
        lv = w.level
        best = None
        for _ in range(20000):
            tx, ty = random.randrange(lv.w), random.randrange(lv.h)
            if lv.biome[ty][tx] == biome and lv.free(tx, ty):
                best = (tx, ty)
                break
        if best:
            p.x, p.y = best[0] * TILE + 16, best[1] * TILE + 16
            w.mobs = []
            w.spawn_wave(initial=True)
    if boss:
        spots = [s for s in w.level.boss_spots]
        if spots:
            key, tx, ty = spots[0]
            p.x, p.y = tx * TILE + 16, (ty + 3) * TILE
            w.try_activate_boss()
    if night:
        w.time = 400
    p.dirn, p.anim, p.frame = "side", "walk", 1
    for i in range(walk):
        w.update(1 / 60.0, (0, 0))
    p.dirn, p.anim, p.frame = "side", "walk", 1
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="preview.png")
    ap.add_argument("--biome", default="forest")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--boss", action="store_true")
    a = ap.parse_args()
    w = scene(a.biome, a.seed, a.night, a.boss)
    render(w, night=a.night or w.cur != "overworld").save(a.out)
    print("сохранено:", a.out)


if __name__ == "__main__":
    main()
