# -*- coding: utf-8 -*-
"""Гуманоиды: игрок, жители, колдуны, гуманоидные враги.
Три направления (front = вниз/на камеру, back = вверх/спиной, side = вбок вправо),
анимации idle / walk / attack. Влево — отражение side по X (делает движок игры)."""
from engine.core import Cv, H, WHITE, lighten, darken, mix, reg

CW = CH = 32
GROUND = 28          # общая линия земли — та же, что у животных
FEET = GROUND        # низ обуви (оставлено для совместимости)

DIRS = ("front", "side", "back")
ANIMS = {"idle": 2, "walk": 4, "attack": 2}

# (сдвиг передней ноги, укорочение, сдвиг задней ноги, укорочение, подпрыг корпуса)
WALK = ((0, 0, 0, 0, 0), (-1, 1, 2, 0, -1), (0, 0, 0, 0, 0), (2, 0, -1, 1, -1))
WALK_SIDE = ((0, 0, 0, 0, 0), (-2, 1, 3, 0, -1), (0, 0, 0, 0, 0), (3, 0, -2, 1, -1))
IDLE = ((0, 0, 0, 0, 0), (0, 0, 0, 0, -1))


def _pose(dirn, anim, frame):
    if anim == "walk":
        tbl = WALK_SIDE if dirn == "side" else WALK
    elif anim == "attack":
        return (1, 0, -1, 0, -1) if frame else (0, 0, 0, 0, 0)
    else:
        tbl = IDLE
    return tbl[frame % len(tbl)]


# ============================ предмет в руке ============================
STEEL, WOOD, GOLD = H('c9d4e4'), H('7a5230'), H('e8b13a')


def draw_hand_item(c, kind, x, y, spec, angle="fwd"):
    """angle: 'fwd' обычный хват, 'up' занос, 'strike' удар вперёд."""
    if not kind:
        return
    gem = spec.get("gem", H('7fe3ff'))
    tilt = {"fwd": 0, "up": -3, "strike": 3}[angle]
    if kind == "staff":
        top = y - 15 + tilt
        c.line(x - (1 if angle == "strike" else 0), y + 6, x, top + 2, WOOD)
        c.line(x - 1, y + 5, x - 1, top + 3, darken(WOOD, .25))
        c.ellipse(x, top, 2.4, 2.4, gem)
        c.set(x - 1, top - 1, lighten(gem, .5))
        c.ring(x, top, 3.4, 3.4, mix(gem, WHITE, .2))
    elif kind == "sword":
        blade = spec.get("blade", STEEL)
        if angle == "strike":
            xe = min(x + 7, c.w - 3)
            c.rect(x - 1, y - 1, xe, y, blade)
            c.rect(x - 1, y - 1, xe, y - 1, lighten(blade, .3))
            c.rect(x - 2, y - 3, x - 1, y + 2, GOLD)
        else:
            c.rect(x - 1, y - 12 + tilt, x, y + 1, blade)
            c.rect(x - 1, y - 12 + tilt, x - 1, y + 1, lighten(blade, .35))
            c.rect(x - 3, y + 2, x + 2, y + 2, GOLD)
            c.rect(x - 1, y + 3, x, y + 6, WOOD)
    elif kind == "axe":
        c.line(x, y - 10 + tilt, x, y + 6, WOOD)
        c.tri((x + 1, y - 12 + tilt), (x + 1, y - 4 + tilt), (x + 7, y - 8 + tilt), STEEL)
    elif kind == "pitchfork":
        c.line(x, y - 12, x, y + 6, WOOD)
        c.rect(x - 3, y - 14, x + 3, y - 13, STEEL)
        for dx in (-3, 0, 3):
            c.line(x + dx, y - 18, x + dx, y - 14, STEEL)
    elif kind == "hoe":
        c.line(x, y - 11, x, y + 6, WOOD)
        c.rect(x, y - 13, x + 4, y - 12, STEEL)
    elif kind == "hammer":
        c.line(x, y - 9 + tilt, x, y + 6, WOOD)
        c.rect(x - 3, y - 14 + tilt, x + 3, y - 10 + tilt, H('8f98a8'))
        c.rect(x - 3, y - 14 + tilt, x + 3, y - 13 + tilt, lighten(H('8f98a8'), .3))
    elif kind == "basket":
        c.ellipse(x + 1, y + 3, 4, 3, H('b07c3c'))
        c.rect(x - 3, y, x + 5, y + 1, darken(H('b07c3c'), .2))
        c.set(x, y - 1, H('e04b4b'))
        c.set(x + 2, y - 1, H('e0a23a'))
    elif kind == "lantern":
        c.line(x, y - 6, x, y - 4, H('5b5b66'))
        c.rect(x - 2, y - 4, x + 2, y + 1, H('ffd873'))
        c.ring(x, y - 1.5, 3, 3.2, H('5b5b66'))
    elif kind == "bow":
        c.line(x + 1, y - 10, x + 3, y - 4, WOOD)
        c.line(x + 3, y - 4, x + 1, y + 3, WOOD)
        c.line(x, y - 11, x, y + 4, H('e8e0cf'))
    elif kind == "book":
        c.rect(x - 3, y - 3, x + 2, y + 2, spec.get("shirt", H('4a5bbf')))
        c.rect(x - 3, y - 3, x - 2, y + 2, H('efe6d0'))
        c.set(x, y - 1, GOLD)


# ============================ головные убори ============================
def _headwear(c, spec, hy, dirn, skin, eye):
    hat = spec.get("hat")
    hatc = spec.get("hatc", H('9c3b3b'))
    cx = 15.5 if dirn != "side" else 16
    if hat == "straw":
        c.ellipse(cx, hy - 4, 8.5, 1.8, hatc)
        c.ellipse(cx, hy - 6, 4.2, 2.6, lighten(hatc, .1))
        c.rect(cx - 5, hy - 5, cx + 4, hy - 5, darken(hatc, .2))
    elif hat == "wizard":
        c.tri((cx + .5, hy - 16), (cx - 6.5, hy - 4), (cx + 7.5, hy - 4), hatc)
        c.ellipse(cx, hy - 4, 8.8, 1.9, hatc)
        c.rect(cx - 5, hy - 6, cx + 4, hy - 5, darken(hatc, .25))
        c.set(cx - .5, hy - 6, GOLD)
        c.set(cx - 1.5, hy - 11, lighten(hatc, .35))
    elif hat == "hood":
        c.ellipse(cx, hy - 1, 6.6, 6.4, hatc)
        c.ellipse(cx, hy + 1, 4.3, 4.4, skin if dirn != "back" else hatc)
        if dirn == "front":
            c.rect(cx - 3.5, hy, cx - 2.5, hy, WHITE)
            c.rect(cx + 1.5, hy, cx + 2.5, hy, WHITE)
            c.set(cx - 2.5, hy, eye)
            c.set(cx + 1.5, hy, eye)
            c.rect(cx - .5, hy + 3, cx + .5, hy + 3, darken(skin, .38))
            if spec.get("shadow_face"):
                c.ellipse(cx, hy + 1, 4.3, 4.4, darken(hatc, .55))
                c.set(cx - 2.5, hy, spec.get("glow", H('ff4d4d')))
                c.set(cx + 1.5, hy, spec.get("glow", H('ff4d4d')))
        elif dirn == "side":
            c.ellipse(cx + 2, hy + 1, 2.6, 3.0, darken(hatc, .5) if spec.get("shadow_face") else skin)
            if spec.get("shadow_face"):
                c.set(cx + 2, hy, spec.get("glow", H('ff4d4d')))
            else:
                c.set(cx + 2, hy, eye)
    elif hat == "helm":
        c.ellipse(cx, hy - 2, 5.6, 4.4, hatc)
        c.rect(cx - 5.5, hy - 2, cx + 5.5, hy - 1, hatc)
        if dirn == "front":
            c.rect(cx - .5, hy - 1, cx + .5, hy + 3, darken(hatc, .1))
        c.rect(cx - 5.5, hy - 3, cx + 5.5, hy - 3, lighten(hatc, .3))
        c.rect(cx - 1.5, hy - 8, cx + 1.5, hy - 4, H('c33d3d'))
    elif hat == "crown":
        c.rect(cx - 4.5, hy - 5, cx + 4.5, hy - 4, GOLD)
        for dx in (-4.5, 0, 4.5):
            c.line(cx + dx, hy - 8, cx + dx, hy - 5, GOLD)
        c.set(cx - .5, hy - 8, H('ff5f8a'))
    elif hat == "cap":
        c.ellipse(cx, hy - 3, 5.4, 3.2, hatc)
        c.rect(cx + .5, hy - 3, cx + 6.5, hy - 3, darken(hatc, .2))
    elif hat == "bandana":
        c.rect(cx - 4.5, hy - 4, cx + 4.5, hy - 2, hatc)
        c.rect(cx + 4.5, hy - 3, cx + 7.5, hy - 2, darken(hatc, .15))


def _hair(c, spec, hy, dirn, skin, skin_d):
    hair = spec.get("hair")
    if not hair:
        return
    style = spec.get("hair_style", "short")
    cx = 15.5 if dirn != "side" else 16
    if style == "bald":
        return
    for (x, y) in list(c.p.keys()):
        if y <= hy - 2 and c.p[(x, y)] in (skin, skin_d):
            c.p[(x, y)] = hair
    c.ellipse(cx, hy - 3, 5.1, 3.2, hair)
    if dirn == "back":
        c.ellipse(cx, hy, 5.0, 5.0, hair)  # затылок целиком в волосах
    if style in ("long", "ponytail"):
        c.rect(cx - 5.5, hy - 2, cx - 4.5, hy + 5, hair)
        c.rect(cx + 4.5, hy - 2, cx + 5.5, hy + 5, hair)
        if dirn == "back":
            c.rect(cx - 4, hy - 2, cx + 4, hy + 6, hair)
    if style == "ponytail":
        c.rect(cx + 5.5, hy - 1, cx + 7.5, hy + 2, hair)
    if style == "mohawk":
        c.rect(cx - .5, hy - 8, cx + .5, hy - 4, hair)
    c.rect(cx - 3.5, hy - 4, cx + 3.5, hy - 4, lighten(hair, .18))


# ============================ основной билдер ============================
def humanoid(spec, dirn="front", anim="idle", frame=0):
    c = Cv(CW, CH)
    lx, lsh, rx, rsh, bob = _pose(dirn, anim, frame)
    skin = spec["skin"]
    skin_d = darken(skin, .22)
    shirt = spec.get("shirt", H('4a5bbf'))
    pants = spec.get("pants", H('3b3a50'))
    boots = spec.get("boots", H('45301f'))
    eye = spec.get("eye", H('20202e'))
    robe = spec.get("robe")
    cape = spec.get("cape")
    beard = spec.get("beard")
    item = spec.get("item")
    top = robe if robe else shirt
    narrow = (dirn == "side")
    cx = 16 if narrow else 15.5
    x0, x1 = (12, 19) if narrow else (11, 20)

    # ---- плащ (за корпусом) ----
    if cape:
        w0, w1 = (10, 15) if narrow else (12, 17)
        c.trapezoid(14 + bob, GROUND - 2, w0, w1, cx,
                    cape if dirn != "back" else lighten(cape, .08))
        c.rect(cx - w1 / 2, GROUND - 2, cx + w1 / 2, GROUND - 2, darken(cape, .18))

    # ---- ноги ----
    if robe:
        c.trapezoid(15 + bob, GROUND - 3, x1 - x0, (14 if narrow else 18), cx, robe)
        c.rect(cx - 9, GROUND - 2, cx + 9, GROUND - 2, darken(robe, .3))
        for i in range(4):
            c.line(x0 + i * 2.4, 22 + bob, x0 + i * 2.4 - 1, GROUND - 3, darken(robe, .12))
        c.rect(cx - 3.5, GROUND - 1, cx - 1.5, GROUND, boots)
        c.rect(cx + 1.5, GROUND - 1, cx + 3.5, GROUND, boots)
    elif narrow:
        # задняя нога темнее
        c.rect(12 + rx, 22 + bob, 15 + rx, GROUND - 2 - rsh, darken(pants, .25))
        c.rect(12 + rx, GROUND - 1 - rsh, 16 + rx, GROUND - rsh, darken(boots, .25))
        c.rect(15 + lx, 22 + bob, 18 + lx, GROUND - 2 - lsh, pants)
        c.rect(15 + lx, GROUND - 1 - lsh, 20 + lx, GROUND - lsh, boots)
        c.rect(x0, 20 + bob, x1, 21 + bob, spec.get("belt", darken(pants, .35)))
    else:
        c.rect(12 + lx, 22 + bob, 15 + lx, GROUND - 2 - lsh, pants)
        c.rect(17 + rx, 22 + bob, 20 + rx, GROUND - 2 - rsh, pants)
        c.rect(12 + lx, GROUND - 1 - lsh, 15 + lx, GROUND - lsh, boots)
        c.rect(17 + rx, GROUND - 1 - rsh, 20 + rx, GROUND - rsh, boots)
        c.rect(11, 20 + bob, 20, 21 + bob, spec.get("belt", darken(pants, .35)))
        if dirn == "front":
            c.set(15, 21 + bob, GOLD)
            c.set(16, 21 + bob, GOLD)

    # ---- корпус ----
    c.rect(x0, 14 + bob, x1, 19 + bob, top)
    c.rect(x0 + 1, 20 + bob, x1 - 1, 21 + bob, top)
    c.rect(x0, 14 + bob, x0 + 1, 19 + bob, lighten(top, .12))
    c.rect(x1 - 1, 14 + bob, x1, 19 + bob, darken(top, .14))
    c.rect(x0, 14 + bob, x1, 14 + bob, lighten(top, .2))
    if dirn == "back":
        c.rect(x0 + 2, 15 + bob, x1 - 2, 21 + bob, darken(top, .10))
        # рюкзак
        c.rect(cx - 3.5, 15 + bob, cx + 3.5, 20 + bob, spec.get("pack", H('6b4a2f')))
        c.rect(cx - 3.5, 15 + bob, cx + 3.5, 15 + bob, lighten(spec.get("pack", H('6b4a2f')), .25))
        c.rect(cx - 3.5, 18 + bob, cx + 3.5, 18 + bob, darken(spec.get("pack", H('6b4a2f')), .3))
    if spec.get("apron") and dirn != "back":
        ap = spec["apron"]
        c.rect(cx - 2.5, 16 + bob, cx + 2.5, 24 + bob, ap)
        c.rect(cx - 2.5, 16 + bob, cx + 2.5, 16 + bob, darken(ap, .15))
    if spec.get("armor"):
        ar = spec["armor"]
        c.rect(x0, 14 + bob, x1, 19 + bob, ar)
        c.rect(x0, 15 + bob, x1, 15 + bob, lighten(ar, .3))
        if dirn == "front":
            c.rect(15, 14 + bob, 16, 19 + bob, darken(ar, .18))
        c.rect(x0 - 2, 14 + bob, x0, 17 + bob, ar)
        c.rect(x1, 14 + bob, x1 + 2, 17 + bob, ar)
    if spec.get("sash") and dirn == "front":
        c.line(11, 15 + bob, 20, 20 + bob, spec["sash"])

    # ---- руки ----
    sleeve = top
    swing = -lx
    if narrow:
        # дальняя рука
        c.rect(11, 15 + bob - swing, 13, 21 + bob - swing, darken(sleeve, .3))
        c.rect(11, 22 + bob - swing, 13, 23 + bob - swing, skin_d)
        # ближняя рука
        ax = 18 if anim != "attack" else 19
        c.rect(ax, 15 + bob + swing, ax + 2, 21 + bob + swing, sleeve)
        c.rect(ax, 15 + bob + swing, ax, 21 + bob + swing, darken(sleeve, .42))
        c.rect(ax, 22 + bob + swing, ax + 2, 23 + bob + swing, skin)
        hand = (ax + 3, 22 + bob + swing)
    else:
        c.rect(8, 15 + bob + swing, 10, 21 + bob + swing, sleeve)
        c.rect(21, 15 + bob - swing, 23, 21 + bob - swing, darken(sleeve, .08))
        c.rect(10, 15 + bob + swing, 10, 21 + bob + swing, darken(sleeve, .42))
        c.rect(21, 15 + bob - swing, 21, 21 + bob - swing, darken(sleeve, .42))
        c.rect(8, 22 + bob + swing, 10, 23 + bob + swing, skin)
        c.rect(21, 22 + bob - swing, 23, 23 + bob - swing, skin)
        hand = (23, 21 + bob - swing) if dirn == "front" else (9, 21 + bob + swing)

    # ---- голова ----
    hy = 9 + bob
    c.rect(cx - 1.5, 13 + bob, cx + 1.5, 13 + bob, darken(top, .3))
    c.ellipse(cx, hy, 4.8 if narrow else 5.0, 5.2, skin)
    if narrow:
        c.set(cx + 4, hy + 1, skin)          # нос
        c.set(cx + 5, hy + 1, skin_d)
        c.set(cx - 5, hy, skin_d)            # затылок
        c.rect(cx + 1, hy, cx + 2, hy, WHITE)
        c.set(cx + 2, hy, eye)
        c.set(cx + 1, hy - 1, darken(skin, .3))
        c.rect(cx + 2, hy + 3, cx + 3, hy + 3, darken(skin, .38))
        c.set(cx - 4, hy + 2, mix(skin, H('e0736f'), .3))
    elif dirn == "front":
        c.set(10, hy, skin)
        c.set(21, hy, skin)
        c.set(10, hy + 1, skin_d)
        c.set(21, hy + 1, skin_d)
        c.rect(12, hy, 13, hy, WHITE)
        c.rect(17, hy, 18, hy, WHITE)
        c.set(13, hy, eye)
        c.set(17, hy, eye)
        c.set(12, hy - 1, darken(skin, .3))
        c.set(18, hy - 1, darken(skin, .3))
        c.rect(15, hy + 3, 16, hy + 3, darken(skin, .38))
        c.set(11, hy + 2, mix(skin, H('e0736f'), .35))
        c.set(20, hy + 2, mix(skin, H('e0736f'), .35))
    else:  # back
        c.set(10, hy + 1, skin_d)
        c.set(21, hy + 1, skin_d)

    _hair(c, spec, hy, dirn, skin, skin_d)

    if beard and dirn != "back":
        bx = cx + (1 if narrow else 0)
        for x in range(int(bx - 3), int(bx + 4)):
            for y in range(hy + 2, hy + 7):
                if ((x - bx) ** 2) / 14.0 + ((y - hy - 2) ** 2) / 26.0 <= 1.0:
                    c.set(x, y, beard)
        if not narrow:
            c.rect(15, hy + 3, 16, hy + 3, darken(skin, .38))
            c.rect(13, hy + 1, 14, hy + 1, beard)
            c.rect(17, hy + 1, 18, hy + 1, beard)

    _headwear(c, spec, hy, dirn, skin, eye)

    # ---- предмет ----
    if item:
        angle = "fwd"
        if anim == "attack":
            angle = "up" if frame == 0 else "strike"
        if dirn == "back":
            draw_hand_item(c, item, hand[0], hand[1], spec, angle)
        else:
            draw_hand_item(c, item, hand[0], hand[1], spec, angle)
    return c


SKIN = (H('f0c39b'), H('e2a778'), H('c98a5b'), H('9c6b43'), H('6f4a2f'), H('cfe0d0'))

CHARACTERS = {
    # ------- игрок (выбор в лобби) -------
    "player_hero": dict(skin=SKIN[0], hair=H('6b4226'), shirt=H('3f7fbf'), pants=H('4a4457'),
                        boots=H('5a3a22'), cape=H('2f5f9e'), item="sword"),
    "player_heroine": dict(skin=SKIN[1], hair=H('b8552f'), hair_style="ponytail", shirt=H('c04f7a'),
                           pants=H('43405c'), boots=H('5a3a22'), item="bow"),
    "player_farmhand": dict(skin=SKIN[2], hair=H('2b2b33'), shirt=H('cfd6b8'), pants=H('5b6b8c'),
                            boots=H('4a3320'), hat="straw", hatc=H('d9b45c'), apron=H('9a6b3d'),
                            item="hoe"),
    "player_druid": dict(skin=SKIN[5], hair=H('4f7f4a'), hair_style="long", robe=H('4f8c5b'),
                         boots=H('3f3020'), hat="hood", hatc=H('3f7a4a'), item="staff",
                         gem=H('a8f06b')),
    # ------- жители -------
    "villager_farmer": dict(skin=SKIN[1], hair=H('4a3a26'), shirt=H('7ea86a'), pants=H('6b5a3c'),
                            boots=H('45301f'), hat="straw", hatc=H('d9b45c'), item="pitchfork"),
    "villager_farmwife": dict(skin=SKIN[0], hair=H('c9913f'), hair_style="long", shirt=H('cf7fa8'),
                              pants=H('7a4f6b'), boots=H('4a3320'), apron=H('efe6d0'), item="basket"),
    "villager_blacksmith": dict(skin=SKIN[3], hair=H('2b2b33'), shirt=H('8c3f2f'), pants=H('3f3a45'),
                                boots=H('2f2620'), apron=H('5b4630'), beard=H('2b2b33'), item="hammer"),
    "villager_merchant": dict(skin=SKIN[1], hair=H('3a2f26'), shirt=H('6b4fa8'), pants=H('3b3550'),
                              boots=H('4a3320'), hat="cap", hatc=H('4a3a7a'), sash=GOLD, item="book"),
    "villager_herbalist": dict(skin=SKIN[0], hair=H('4f7f4a'), hair_style="long", robe=H('5f9e6b'),
                               boots=H('3f3020'), item="basket"),
    "villager_carpenter": dict(skin=SKIN[2], hair=H('6b4226'), shirt=H('b8783c'), pants=H('5b4a33'),
                               boots=H('3f2f1f'), hat="bandana", hatc=H('c04f4f'), item="axe"),
    "villager_fisher": dict(skin=SKIN[4], hair=H('20202a'), shirt=H('4f8fa8'), pants=H('3a4f6b'),
                            boots=H('2f3a45'), hat="cap", hatc=H('d9d3c0'), item="basket"),
    "villager_miner": dict(skin=SKIN[2], hair=H('3a3026'), shirt=H('7a6b4f'), pants=H('4a4030'),
                           boots=H('2f2620'), hat="helm", hatc=H('9aa3b0'), item="lantern"),
    "villager_elder": dict(skin=SKIN[0], hair=H('d8d8e0'), hair_style="long", robe=H('8c8fa8'),
                           boots=H('3f3020'), beard=H('e6e6ee'), item="staff", gem=H('ffe9a8')),
    "villager_child": dict(skin=SKIN[1], hair=H('b8863c'), shirt=H('e0c04f'), pants=H('4f6b8c'),
                           boots=H('4a3320')),
    "villager_guard": dict(skin=SKIN[3], hair=H('2b2b33'), shirt=H('4a5bbf'), pants=H('3b3a50'),
                           boots=H('2f2620'), armor=H('b9c4d4'), hat="helm", hatc=H('b9c4d4'),
                           item="sword"),
    "villager_mayor": dict(skin=SKIN[0], hair=H('cfcfd8'), shirt=H('5b3a6b'), pants=H('3a2f45'),
                           boots=H('2f2620'), cape=H('7a3f8c'), hat="crown", beard=H('e0e0ea'),
                           item="book"),
    "villager_baker": dict(skin=SKIN[1], hair=H('8c6b3c'), shirt=H('efe6d0'), pants=H('a89878'),
                           boots=H('5a3a22'), apron=H('e0d6bc'), hat="cap", hatc=H('efe6d0'),
                           item="basket"),
    # ------- колдуны -------
    "wizard_fire": dict(skin=SKIN[1], hair=H('c04a2f'), robe=H('b8402f'), boots=H('5a2a1a'),
                        hat="wizard", hatc=H('8c2f24'), beard=H('e0956b'), item="staff", gem=H('ff9a3c')),
    "wizard_frost": dict(skin=SKIN[5], hair=H('bfe6ff'), robe=H('4f8fd4'), boots=H('2f4a6b'),
                         hat="wizard", hatc=H('35608c'), beard=H('dff2ff'), item="staff", gem=H('9fe8ff')),
    "wizard_nature": dict(skin=SKIN[2], hair=H('4f7f3c'), robe=H('4f8c4a'), boots=H('3f3020'),
                          hat="wizard", hatc=H('35662f'), beard=H('9ecf7a'), item="staff", gem=H('a8f06b')),
    "wizard_void": dict(skin=SKIN[5], hair=H('6b4fa8'), robe=H('3a2f5b'), boots=H('241d38'),
                        hat="hood", hatc=H('2f2648'), shadow_face=True, glow=H('c46bff'),
                        item="staff", gem=H('b06bff')),
    "wizard_blood": dict(skin=SKIN[0], hair=H('7a1f1f'), robe=H('6b1f24'), boots=H('2f1216'),
                         hat="hood", hatc=H('4a1418'), shadow_face=True, glow=H('ff3b3b'),
                         item="staff", gem=H('ff2f4f')),
    "wizard_storm": dict(skin=SKIN[3], hair=H('e0e6ff'), robe=H('4a4f8c'), boots=H('2f3350'),
                         hat="wizard", hatc=H('353a6b'), item="staff", gem=H('fff06b')),
    "wizard_sun": dict(skin=SKIN[1], hair=H('e8c04f'), robe=H('e0b04a'), boots=H('7a5a24'),
                       hat="wizard", hatc=H('c99a2f'), beard=H('f2e0a8'), item="staff", gem=H('fff2a8')),
    "wizard_sand": dict(skin=SKIN[3], hair=H('c9b48c'), robe=H('c9a86b'), boots=H('7a6b4f'),
                        hat="hood", hatc=H('a8926b'), beard=H('e0d6bc'), item="staff", gem=H('ffd23c')),
    "wizard_bog": dict(skin=H('a8bf8c'), hair=H('3f5b2f'), robe=H('4a5b3a'), boots=H('2f3a24'),
                       hat="hood", hatc=H('3a4a2f'), shadow_face=True, glow=H('9aff6b'),
                       item="staff", gem=H('9aff6b')),
    # ------- гуманоидные враги -------
    "enemy_goblin": dict(skin=H('7fa84f'), hair=H('2f3a1f'), hair_style="mohawk", shirt=H('7a5a3c'),
                         pants=H('4a3a26'), boots=H('2f2418'), eye=H('c9302f'), item="sword",
                         blade=H('9aa3b0')),
    "enemy_bandit": dict(skin=SKIN[2], hair=H('2b2b33'), shirt=H('4a4457'), pants=H('35303f'),
                         boots=H('241f18'), hat="bandana", hatc=H('7a2f2f'), item="sword"),
    "enemy_skeleton": dict(skin=H('e6e2d0'), shirt=H('bfb9a4'), pants=H('a8a290'), boots=H('7a7466'),
                           eye=H('3b1f5b'), item="sword", blade=H('b9c4d4')),
    "enemy_cultist": dict(skin=SKIN[4], hair=H('20202a'), robe=H('4a2f5b'), boots=H('241d38'),
                          hat="hood", hatc=H('3a2448'), shadow_face=True, glow=H('9aff6b'), item="book"),
    "enemy_scarecrow_lord": dict(skin=H('d9b45c'), hair=H('c9a24f'), hair_style="mohawk",
                                 shirt=H('7a5a3c'), pants=H('6b4f2f'), boots=H('4a3a26'), hat="straw",
                                 hatc=H('b8923c'), eye=H('ff6b2f'), item="pitchfork"),
    "enemy_frost_knight": dict(skin=H('cfe0f0'), shirt=H('4f6b8c'), pants=H('35455b'), boots=H('20303f'),
                               armor=H('9fd0f0'), hat="helm", hatc=H('9fd0f0'), eye=H('7fe3ff'),
                               item="sword", blade=H('cfeeff')),
    "enemy_jungle_hunter": dict(skin=H('8c6b4f'), hair=H('20202a'), hair_style="long", shirt=H('4f8c3a'),
                                pants=H('6b5b2f'), boots=H('3a2f1f'), eye=H('ffd23c'), item="bow"),
    "enemy_sand_raider": dict(skin=SKIN[3], hair=H('2b2b33'), shirt=H('c9a86b'), pants=H('8c7a4f'),
                              boots=H('5b4a2f'), hat="bandana", hatc=H('c9762f'), item="sword"),
    "enemy_bog_witch": dict(skin=H('9ebf8c'), hair=H('2f3a2f'), hair_style="long", robe=H('4a5b3a'),
                            boots=H('2f3a24'), hat="wizard", hatc=H('3a4a2f'), eye=H('9aff6b'),
                            item="staff", gem=H('9aff6b')),
    "enemy_cave_dweller": dict(skin=H('8c8f9e'), hair=H('35303f'), hair_style="mohawk", shirt=H('4a4457'),
                               pants=H('35303f'), boots=H('241f18'), eye=H('ffd23c'), item="hammer"),
}


def cat_of(name):
    if name.startswith("player"):
        return "player"
    if name.startswith("wizard"):
        return "wizards"
    if name.startswith("enemy"):
        return "enemies"
    return "villagers"


def build():
    for name, spec in CHARACTERS.items():
        cat = cat_of(name)
        for dirn in DIRS:
            for anim, nf in ANIMS.items():
                for f in range(nf):
                    cv = humanoid(spec, dirn, anim, f)
                    # тень всегда по линии земли: иначе она цепляется за кончик
                    # оружия и прыгает от кадра к кадру
                    cv.drop_shadow(cy=GROUND, ry=2, alpha=90)
                    reg(cat, "%s_%s_%s_%d" % (name, dirn, anim, f), cv, shadow=False,
                        tags=[cat, dirn, anim])
        if not name.startswith("player"):
            continue
        # вариант «пустые руки»: сверху игра дорисует тот предмет, который выбран
        bare = dict(spec)
        bare.pop("item", None)
        for dirn in DIRS:
            for anim, nf in ANIMS.items():
                for f in range(nf):
                    cvb = humanoid(bare, dirn, anim, f)
                    cvb.drop_shadow(cy=GROUND, ry=2, alpha=90)
                    reg(cat, "%s_bare_%s_%s_%d" % (name, dirn, anim, f), cvb,
                        shadow=False, tags=[cat, "bare", dirn])
