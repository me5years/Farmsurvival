#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генерация всех ассетов: спрайты (PNG + атлас) и музыка (OGG/WAV).

    python tools/build_assets.py            # всё
    python tools/build_assets.py --no-music # только спрайты
    python tools/build_assets.py --sheets   # + контактные листы для просмотра
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import core, art_chars, art_creatures, art_objects, art_build, art_ui  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")


def build_sprites(sheets=False, atlas=True):
    core.clear()
    art_chars.build()
    art_creatures.build()
    art_objects.build()
    art_build.build()
    art_ui.build()
    out = os.path.join(ASSETS, "sprites")
    for s in core.SPRITES:
        d = os.path.join(out, s["cat"])
        os.makedirs(d, exist_ok=True)
        s["img"].save(os.path.join(d, s["name"] + ".png"))
    print("  спрайтов: %d" % len(core.SPRITES))
    from collections import Counter
    for cat, n in sorted(Counter(s["cat"] for s in core.SPRITES).items()):
        print("    %-12s %4d" % (cat, n))
    if atlas:
        ad = os.path.join(ASSETS, "atlas")
        os.makedirs(ad, exist_ok=True)
        img, frames = core.pack_atlas(core.SPRITES, pad=1, max_w=1024)
        img.save(os.path.join(ad, "atlas.png"))
        anims = {}
        for k in frames:
            cat, nm = k.split("/", 1)
            head, _, tail = nm.rpartition("_")
            if tail.isdigit():
                anims.setdefault("%s/%s" % (cat, head), []).append(k)
        for v in anims.values():
            v.sort()
        with open(os.path.join(ad, "atlas.json"), "w") as f:
            json.dump({"image": "atlas.png", "size": {"w": img.size[0], "h": img.size[1]},
                       "count": len(core.SPRITES), "frames": frames, "animations": anims},
                      f, indent=1)
        print("  атлас: %dx%d" % img.size)
    if sheets:
        sd = os.path.join(ASSETS, "sheets")
        os.makedirs(sd, exist_ok=True)
        cats = sorted(set(s["cat"] for s in core.SPRITES))
        for i, cat in enumerate(cats):
            grp = [s for s in core.SPRITES if s["cat"] == cat]
            core.contact_sheet(grp, scale=3, cols=12).save(
                os.path.join(sd, "%02d_%s.png" % (i + 1, cat)))
        print("  контактные листы: %d" % len(cats))
    return len(core.SPRITES)


def build_music():
    from engine import music
    out = os.path.join(ASSETS, "music")
    print("  синтез музыки (это ~1-2 минуты)...")
    music.build_all(out, ogg=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--no-sprites", action="store_true")
    ap.add_argument("--sheets", action="store_true")
    a = ap.parse_args()
    os.makedirs(ASSETS, exist_ok=True)
    if not a.no_sprites:
        print("Генерирую спрайты...")
        build_sprites(sheets=a.sheets)
    if not a.no_music:
        print("Генерирую саундтрек...")
        build_music()
    print("Готово: %s" % ASSETS)


if __name__ == "__main__":
    main()
