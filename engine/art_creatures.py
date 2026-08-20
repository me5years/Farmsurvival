# -*- coding: utf-8 -*-
"""Животные, мобы биомов, боссы. Три направления + idle/walk/attack."""
from engine.core import Cv, H, WHITE, lighten, darken, mix, reg

S = 32
BS = 64
DIRS = ("front", "side", "back")
ANIMS = {"idle": 2, "walk": 4, "attack": 2}
GROUND = 28          # общая линия земли: стопы всех животных стоят ровно на ней
# походка: (сдвиг стопы по X, подъём стопы) на 4 кадра; пары ног идут по диагонали.
# В любом кадре подняты стопы только одной пары — животное всегда стоит на земле.
_GAIT = ((1, 0), (0, 2), (-1, 0), (0, 0))


def _bob(anim, frame):
    if anim == "attack":
        return 1 if frame else -1
    return -1 if (anim == "idle" and frame % 2) else 0


def _step(anim, frame, group=0):
    """Фаза шага для диагональной пары ног (group 0/1). Не walk — стоим ровно."""
    if anim != "walk":
        return (0, 0)
    return _GAIT[(frame + 2 * group) % 4]


def _leg(c, hx, hy, fx, fy, w, col, hoof=None, hoof_h=2):
    """Нога: от бедра (hx, hy) к стопе (fx, fy), ширина w, стопа всегда на fy.

    Бедро следует за корпусом (bob), стопа стоит на земле — нога тянется, а не
    висит в воздухе и не проваливается под линию земли.
    """
    hy, fy = int(round(hy)), int(round(fy))
    if fy < hy:
        hy = fy
    n = max(1, fy - hy)
    for i in range(n + 1):
        y = hy + i
        x = hx + (fx - hx) * (i / float(n))
        c.rect(x, y, x + w - 1, y, hoof if (hoof is not None and y > fy - hoof_h) else col)


# ============================ четвероногие ============================
def quadruped(sp, dirn="side", anim="idle", frame=0):
    c = Cv(S, S)
    body, dark = sp["body"], darken(sp["body"], .22)
    belly = sp.get("belly", lighten(body, .3))
    eye = sp.get("eye", H('1e1e28'))
    hoof = sp.get("hoof", H('4a3a2f'))
    legc = sp.get("legcolor", body)
    far_leg, far_hoof = darken(legc, .28), darken(hoof, .28)
    bob = _bob(anim, frame)
    dxa, lifta = _step(anim, frame, 0)          # пара: передняя левая + задняя правая
    dxb, liftb = _step(anim, frame, 1)          # пара: передняя правая + задняя левая
    ear, tail = sp.get("ear", "point"), sp.get("tail", "thin")

    if dirn == "side":
        if tail == "bushy":
            c.ellipse(6, 15 + bob, 3.2, 4.2, body)
            c.ellipse(5, 13 + bob, 2.2, 2.4, lighten(body, .25))
        elif tail == "curl":
            c.line(8, 16 + bob, 6, 15 + bob, dark)
            c.ring(5, 13 + bob, 2.2, 2.4, dark)
        else:
            c.line(8, 16 + bob, 5, 12 + bob, dark)
            c.ellipse(5, 11 + bob, 1.6, 1.8, dark)
        hip = 20 + bob
        # дальняя пара — за корпусом, темнее и без выноса вперёд (не сливается с ближней)
        _leg(c, 9, hip, 9, GROUND - lifta, 2, far_leg, far_hoof)
        _leg(c, 18, hip, 18, GROUND - liftb, 2, far_leg, far_hoof)
        c.ellipse(15, 18 + bob, 8.5, 5.4, body)
        c.ellipse(15, 20 + bob, 7.0, 3.0, belly)
        c.rect(7, 13 + bob, 23, 14 + bob, lighten(body, .12))
        hx, hy = 23, 12 + bob
    elif dirn == "front":
        hip = 21 + bob
        # задняя пара — узкие тёмные ноги за корпусом
        _leg(c, 13, hip, 13, GROUND - liftb, 2, far_leg, far_hoof)
        _leg(c, 17, hip, 17, GROUND - lifta, 2, far_leg, far_hoof)
        c.ellipse(15.5, 19 + bob, 8.0, 6.0, body)
        c.ellipse(15.5, 21 + bob, 5.5, 3.4, belly)
        hx, hy = 15.5, 11 + bob
    else:  # back
        hip = 21 + bob
        _leg(c, 13, hip, 13, GROUND - lifta, 2, far_leg, far_hoof)
        _leg(c, 17, hip, 17, GROUND - liftb, 2, far_leg, far_hoof)
        c.ellipse(15.5, 19 + bob, 8.0, 6.0, darken(body, .06))
        if tail == "bushy":
            c.ellipse(15.5, 12 + bob, 3.0, 4.4, body)
        elif tail == "curl":
            c.ring(15.5, 12 + bob, 2.4, 2.6, dark)
        else:
            c.line(15, 14 + bob, 15, 8 + bob, dark)
            c.ellipse(15, 7 + bob, 1.6, 1.8, dark)
        hx, hy = 15.5, 13 + bob

    # текстуры
    if sp.get("wool"):
        for (wx, wy) in ((9, 15), (12, 13), (16, 13), (20, 14), (11, 17), (15, 16), (19, 17), (22, 16)):
            if dirn != "side" and not (8 <= wx <= 23):
                continue
            c.ellipse(wx, wy + bob + (1 if dirn != "side" else 0), 2.4, 2.2, lighten(body, .18))
    if sp.get("spots"):
        for i in range(5):
            c.ellipse(9 + i * 3.2, 16 + bob + (i % 2) * 3, 1.9, 1.6, sp["spots"])
    if sp.get("stripes"):
        for x in range(9, 23, 3):
            c.line(x, 14 + bob, x - 1, 21 + bob, sp["stripes"])
    if sp.get("saddle") and dirn == "side":
        c.rect(12, 12 + bob, 18, 15 + bob, sp["saddle"])
        c.rect(12, 12 + bob, 18, 12 + bob, lighten(sp["saddle"], .25))
    if sp.get("plates"):
        for x in range(9, 23, 4):
            c.tri((x, 12 + bob), (x + 3, 12 + bob), (x + 1, 8 + bob), sp["plates"])

    # ближняя пара ног — поверх корпуса, чтобы шаг было видно
    if dirn == "side":
        _leg(c, 13, 21 + bob, 13 + dxb, GROUND - liftb, 2, legc, hoof)
        _leg(c, 22, 21 + bob, 22 + dxa, GROUND - lifta, 2, legc, hoof)
    else:
        _leg(c, 9, 21 + bob, 9, GROUND - lifta, 3, legc, hoof)
        _leg(c, 20, 21 + bob, 20, GROUND - liftb, 3, legc, hoof)

    # голова
    if dirn == "back":
        c.ellipse(hx, hy, 4.0, 3.2, darken(body, .1))
        if ear == "long":
            c.ellipse(hx - 2.5, hy - 6, 1.5, 4.5, body)
            c.ellipse(hx + 2.5, hy - 6, 1.5, 4.5, body)
        return c
    hr = 4.6 if dirn == "side" else 5.4
    c.ellipse(hx, hy, hr, 4.2 if dirn == "side" else 4.6, body)
    if ear == "point":
        c.tri((hx - 3, hy - 8), (hx - 4, hy - 2), (hx, hy - 3), body)
        c.tri((hx + 3, hy - 8), (hx + 1, hy - 3), (hx + 5, hy - 2), body)
    elif ear == "round":
        c.ellipse(hx - 3, hy - 4, 2.2, 2.2, body)
        c.ellipse(hx + 3, hy - 4, 2.2, 2.2, body)
    elif ear == "flop":
        c.ellipse(hx - 4, hy - 1, 1.8, 3.2, dark)
        c.ellipse(hx + 4, hy - 1, 1.8, 3.2, dark)
    elif ear == "long":
        for s_ in (-1, 1):
            c.ellipse(hx + s_ * 2.5, hy - 6, 1.5, 4.5, body)
            c.ellipse(hx + s_ * 2.5, hy - 6, .8, 3.2, mix(body, H('ff9aa8'), .5))
    if sp.get("horn"):
        c.line(hx - 2.5, hy - 4, hx - 4.5, hy - 7, sp["horn"])
        c.line(hx + 2.5, hy - 4, hx + 4.5, hy - 7, sp["horn"])
    if sp.get("mane") and dirn == "side":
        c.rect(19, hy - 5, 20, hy + 4, sp["mane"])
        c.rect(18, 10 + bob, 19, 14 + bob, sp["mane"])
    muz = sp.get("muzzle", lighten(body, .35))
    if dirn == "side":
        c.ellipse(hx + 2.5, hy + 2, 2.6, 2.0, muz)
        c.set(hx + 4, hy + 2, darken(muz, .35))
        c.set(hx + 1, hy - 1, WHITE)
        c.set(hx + 1, hy - 1, eye)
        if sp.get("tusk"):
            c.line(hx + 2, hy + 4, hx + 1, hy + 6, sp["tusk"])
            c.line(hx + 4, hy + 3, hx + 5, hy + 5, sp["tusk"])
        if sp.get("angry"):
            c.set(hx + 1, hy - 3, darken(body, .5))
    else:
        c.ellipse(hx, hy + 2.4, 2.8, 2.0, muz)
        c.set(hx - 1, hy + 2, darken(muz, .35))
        c.set(hx + 1, hy + 2, darken(muz, .35))
        for s_ in (-1, 1):
            c.rect(hx + s_ * 2.5 - .5, hy - 1, hx + s_ * 2.5 + .5, hy - 1, WHITE)
            c.set(hx + s_ * 2.5, hy - 1, eye)
        if sp.get("angry"):
            c.set(hx - 3, hy - 3, darken(body, .5))
            c.set(hx + 3, hy - 3, darken(body, .5))
        if sp.get("tusk"):
            c.line(hx - 2, hy + 4, hx - 3, hy + 6, sp["tusk"])
            c.line(hx + 2, hy + 4, hx + 3, hy + 6, sp["tusk"])
        if anim == "attack" and frame:
            c.rect(hx - 2, hy + 3, hx + 2, hy + 4, H('2b1d14'))
            for dx in (-2, 0, 2):
                c.set(hx + dx, hy + 4, WHITE)
    return c


# ============================ птицы ============================
def bird(sp, dirn="side", anim="idle", frame=0):
    c = Cv(S, S)
    body = sp["body"]
    wing = sp.get("wing", darken(body, .18))
    leg = sp.get("leg", H('e0a03a'))
    dleg = darken(leg, .3)
    bob = _bob(anim, frame)
    flap = sp.get("flap") and frame % 2
    dxa, lifta = _step(anim, frame, 0)
    dxb, liftb = _step(anim, frame, 1)

    def foot(fx, fy, col):
        """Лапа: три пальца ровно на линии земли (лапы не сливаются в один блин)."""
        c.rect(fx - 1, fy, fx + 1, fy, col)

    lx, rx = 13, 19
    # левая нога дальняя (темнее), правая ближняя — обе стоят на GROUND
    for (x0, dx, lift, col) in ((lx, dxa, lifta, dleg), (rx, dxb, liftb, leg)):
        fy = GROUND - lift
        _leg(c, x0, 22 + bob, x0 + dx, fy, 1, col)
        foot(x0 + dx, fy, col)
    if dirn == "side":
        for i in range(3):
            c.line(8, 17 + bob + i, 3, 14 + bob + i * 2, wing)
        c.ellipse(15, 18 + bob, 7, 5.6, body)
        c.ellipse(15, 20 + bob, 5.2, 3.0, lighten(body, .22))
        if flap:
            c.ellipse(14, 14 + bob, 5.0, 2.6, wing)
        else:
            c.ellipse(14, 18 + bob, 4.4, 3.2, wing)
            c.line(10, 19 + bob, 18, 19 + bob, darken(wing, .25))
        hx, hy = 21, 11 + bob
        c.ellipse(hx, hy, 3.8, 3.6, body)
        c.tri((24, hy), (30, hy + 1), (24, hy + 3), sp.get("beak", H('e8b13a')))
        c.set(hx + 1, hy - 1, sp.get("eye", H('1e1e28')))
    else:
        c.ellipse(15.5, 19 + bob, 6.4, 6.0, body if dirn == "front" else darken(body, .08))
        for s_ in (-1, 1):
            c.ellipse(15.5 + s_ * 6, 19 + bob - (2 if flap else 0), 2.6, 4.0, wing)
        hx, hy = 15.5, 11 + bob
        c.ellipse(hx, hy, 4.0, 3.6, body)
        if dirn == "front":
            c.ellipse(15.5, 21 + bob, 4.0, 3.0, lighten(body, .2))
            c.tri((14, hy + 2), (17, hy + 2), (15.5, hy + 5), sp.get("beak", H('e8b13a')))
            c.set(hx - 2, hy - 1, sp.get("eye", H('1e1e28')))
            c.set(hx + 2, hy - 1, sp.get("eye", H('1e1e28')))
        else:
            for i in range(3):
                c.line(15.5 - 2 + i * 2, 23 + bob, 15.5 - 4 + i * 4, 26, wing)
    if sp.get("comb") and dirn != "back":
        c.ellipse(hx - 1, hy - 4, 1.6, 1.6, sp["comb"])
        c.ellipse(hx + 1, hy - 5, 1.4, 1.4, sp["comb"])
    if sp.get("crest"):
        c.line(hx - 2, hy - 4, hx - 5, hy - 7, sp["crest"])
        c.line(hx, hy - 4, hx - 2, hy - 8, sp["crest"])
    return c


# ============================ слаймы / желе ============================
def slime(sp, dirn="front", anim="idle", frame=0):
    c = Cv(S, S)
    body = sp["body"]
    sq = (0, 1, 0, -1)[frame % 4] if anim == "walk" else (0, 1)[frame % 2]
    if anim == "attack":
        sq = -2 if frame == 0 else 2
    # низ купола всегда на GROUND: сплющивание меняет верх, а не «уровень пола»
    c.ellipse(15.5, GROUND - (7.5 - sq), 9.5 + sq * .5, 7.5 - sq, body)
    c.rect(6, GROUND - 3, 25, GROUND, body)
    c.ellipse(15.5, GROUND - 3, 8.5, 3.0, lighten(body, .18))
    c.ellipse(11, 18 + sq, 2.6, 2.0, lighten(body, .45))
    if sp.get("core"):
        c.ellipse(15.5, 25, 2.2, 2.0, sp["core"])
    if dirn != "back":
        ey = min(21 + sq, GROUND - 7)          # рот не проваливается под линию земли
        eyec = sp.get("eye", H('1e1e28'))
        for ex in (12, 19) if dirn == "front" else (17, 20):
            c.ellipse(ex, ey, 2.2, 2.4, WHITE)
            c.set(ex, ey, eyec)
            c.set(ex + 1, ey, eyec)
        c.rect(14, ey + 4, 17, ey + 4, darken(body, .45))
        if anim == "attack" and frame:
            c.ellipse(15.5, ey + 5, 3.0, 2.2, darken(body, .5))
    if sp.get("crown"):
        c.rect(12, 12 + sq, 19, 13 + sq, H('e8b13a'))
        for x in (12, 15, 19):
            c.line(x, 10 + sq, x, 12 + sq, H('e8b13a'))
    return c


# ============================ пауки / жуки ============================
def spider(sp, dirn="side", anim="idle", frame=0):
    c = Cv(S, S)
    body = sp["body"]
    joint = darken(body, .3)
    st = _step(anim, frame, 0)[1] if anim != "attack" else (0, 2)[frame % 2]
    st2 = _step(anim, frame, 1)[1]
    eyec = sp.get("eye", H('ff3b3b'))
    if dirn == "side":
        for i, (sx, sy) in enumerate(((5, 14), (4, 18), (5, 22), (7, 25))):
            lift = st if i % 2 else st2
            c.line(12, 19, sx, sy, joint)
            c.line(sx, sy, sx - 1, GROUND - lift, joint)          # лапа упирается в землю
        for i, (sx, sy) in enumerate(((26, 14), (27, 18), (26, 22), (24, 25))):
            lift = st2 if i % 2 else st
            c.line(19, 19, sx, sy, joint)
            c.line(sx, sy, sx + 1, GROUND - lift, joint)
        c.ellipse(13, 19, 6.4, 5.4, body)
        c.ellipse(12, 17, 3.0, 2.2, lighten(body, .22))
        if sp.get("mark"):
            c.ellipse(13, 19, 2.0, 3.0, sp["mark"])
        c.ellipse(20, 19, 4.2, 3.8, darken(body, .1))
        for (ex, ey) in ((21, 17), (23, 18), (21, 20), (23, 21)):
            c.set(ex, ey, eyec)
        c.line(23, 22, 25, 24, H('e0d6bc'))
    else:
        for s_ in (-1, 1):
            for i, (lx, ly) in enumerate(((7, 14), (9, 18), (8, 23), (6, 26))):
                lift = st if (i % 2) == (s_ > 0) else st2
                ly = min(ly, GROUND - 2)
                c.line(15.5 + s_ * 4, 20, 15.5 + s_ * lx, ly, joint)
                c.line(15.5 + s_ * lx, ly, 15.5 + s_ * (lx + 3), GROUND - lift, joint)
        c.ellipse(15.5, 21, 7.0, 6.0, body)
        if sp.get("mark"):
            c.ellipse(15.5, 22, 2.4, 3.4, sp["mark"])
        c.ellipse(15.5, 13, 5.0, 4.0, darken(body, .1) if dirn == "front" else body)
        if dirn == "front":
            for (ex, ey) in ((13, 12), (18, 12), (14, 15), (17, 15), (11, 14), (20, 14)):
                c.set(ex, ey, eyec)
            if anim == "attack" and frame:
                c.line(13, 17, 11, 20, H('e0d6bc'))
                c.line(18, 17, 20, 20, H('e0d6bc'))
    return c


def beetle(sp, dirn="side", anim="idle", frame=0):
    c = Cv(S, S)
    body = sp["body"]
    la, lb = _step(anim, frame, 0)[1], _step(anim, frame, 1)[1]
    for i, sx in enumerate((9, 14, 19)):
        lift_l = la if i % 2 else lb
        lift_r = lb if i % 2 else la
        c.line(sx, 20, sx - 3, GROUND - lift_l, darken(body, .4))
        c.line(sx + 2, 20, sx + 5, GROUND - lift_r, darken(body, .4))
    c.ellipse(15.5, 19, 8.0, 6.0, body)
    c.line(15, 13, 15, 25, darken(body, .35))
    c.ellipse(12, 16, 2.6, 2.0, lighten(body, .4))
    if dirn != "back":
        c.ellipse(15.5, 11, 4.0, 3.2, darken(body, .18))
        c.line(14, 8, 12, 4, darken(body, .3))
        c.line(17, 8, 19, 4, darken(body, .3))
        c.set(13, 11, sp.get("eye", H('ffd23c')))
        c.set(18, 11, sp.get("eye", H('ffd23c')))
        if sp.get("horn"):
            c.line(15.5, 9, 15.5, 3, lighten(body, .2))
            c.line(15.5, 3, 14, 1, lighten(body, .2))
    return c


def bee(sp, dirn="front", anim="idle", frame=0):
    c = Cv(S, S)
    body, stripe = sp["body"], sp.get("stripe", H('2b2b33'))
    fl = frame % 2
    c.ellipse(11, 12 - fl, 5.0, 3.0, (215, 235, 255, 170))
    c.ellipse(21, 12 - fl, 5.0, 3.0, (215, 235, 255, 170))
    c.ellipse(15.5, 18, 6.5, 5.5, body)
    for x in (12, 15, 18):
        c.rect(x, 13, x + 1, 23, stripe)
    c.ellipse(15.5, 15, 3.0, 1.6, lighten(body, .3))
    if dirn != "back":
        c.set(13, 17, WHITE)
        c.set(18, 17, WHITE)
        c.set(13, 17, H('1e1e28'))
        c.set(18, 17, H('1e1e28'))
    c.line(15, 24, 15, 27, stripe)
    return c


def snail(sp, dirn="side", anim="idle", frame=0):
    c = Cv(S, S)
    b, sh = sp["body"], sp.get("shell", H('b8783c'))
    st = (0, 1)[frame % 2]
    c.ellipse(19 + st, GROUND - 3, 8.0, 3.4, b)
    c.ellipse(24 + st, GROUND - 6, 3.0, 3.0, b)
    c.line(25 + st, GROUND - 9, 26 + st, GROUND - 13, b)
    c.line(23 + st, GROUND - 9, 22 + st, GROUND - 13, b)
    if dirn != "back":
        c.set(26 + st, 12, H('1e1e28'))
        c.set(22 + st, 12, H('1e1e28'))
    c.ellipse(13, 20, 7.0, 6.6, sh)
    c.ring(13, 20, 5.0, 4.6, darken(sh, .28))
    c.ring(13, 20, 2.6, 2.4, darken(sh, .28))
    c.ellipse(11, 17, 2.0, 1.6, lighten(sh, .35))
    return c


def ghost(sp, dirn="front", anim="idle", frame=0):
    c = Cv(S, S)
    b = sp.get("body", (214, 226, 255, 235))
    bob = (0, -1, -2, -1)[frame % 4]
    c.ellipse(15.5, 15 + bob, 8.0, 8.5, b)
    c.rect(8, 15 + bob, 23, 24 + bob, b)
    for i, x in enumerate(range(8, 24, 3)):
        c.ellipse(x + 1, 24 + bob + (i % 2), 2.0, 2.4, b)
    c.ellipse(7, 17 + bob, 2.2, 3.0, b)
    c.ellipse(24, 17 + bob, 2.2, 3.0, b)
    if dirn != "back":
        eyec = sp.get("eye", H('2f2648'))
        pos = ((12, 13), (18, 13)) if dirn == "front" else ((17, 13), (21, 13))
        for (ex, ey) in pos:
            c.ellipse(ex, ey + bob, 1.8, 2.2, eyec)
        c.ellipse(15.5, 18 + bob, 2.0, 1.6 if anim != "attack" else 2.6, eyec)
    return c


def mushroom_mob(sp, dirn="front", anim="idle", frame=0):
    c = Cv(S, S)
    cap, stem = sp["cap"], sp.get("stem", H('efe6d0'))
    bob = _bob(anim, frame)
    c.rect(12, 18 + bob, 19, GROUND - 2, stem)
    c.rect(12, GROUND - 2, 14, GROUND, darken(stem, .3))
    c.rect(17, GROUND - 2, 19, GROUND, darken(stem, .3))
    c.ellipse(15.5, 14 + bob, 10.0, 6.5, cap)
    c.rect(6, 14 + bob, 25, 15 + bob, cap)
    for (dx, dy, r) in ((10, 10, 2.0), (16, 9, 2.4), (21, 12, 1.8), (13, 13, 1.5)):
        c.ellipse(dx, dy + bob, r, r * .8, sp.get("dots", H('efe6d0')))
    if dirn != "back":
        ex = (13, 18) if dirn == "front" else (17, 19)
        c.set(ex[0], 21 + bob, H('1e1e28'))
        c.set(ex[1], 21 + bob, H('1e1e28'))
        c.rect(15, 23 + bob, 16, 23 + bob, darken(stem, .45))
    c.line(11, 20 + bob, 8, 22 + bob + (2 if anim == "attack" and frame else 0), stem)
    c.line(20, 20 + bob, 23, 22 + bob + (2 if anim == "attack" and frame else 0), stem)
    return c


def treeling(sp, dirn="front", anim="idle", frame=0):
    c = Cv(S, S)
    bark, leaf = sp.get("bark", H('6b4a2f')), sp.get("leaf", H('4f8c4a'))
    bob = _bob(anim, frame)
    c.rect(12, 16 + bob, 19, GROUND - 2, bark)
    c.rect(12, 16 + bob, 13, GROUND - 2, lighten(bark, .18))
    c.rect(11, GROUND - 2, 14, GROUND, darken(bark, .2))
    c.rect(17, GROUND - 2, 20, GROUND, darken(bark, .2))
    up = -3 if (anim == "attack" and frame) else 0
    c.line(11, 19 + bob, 7, 16 + bob + up, bark)
    c.line(20, 19 + bob, 24, 16 + bob + up, bark)
    c.ellipse(15.5, 10 + bob, 9.0, 6.0, leaf)
    c.ellipse(10, 9 + bob, 4.0, 3.4, lighten(leaf, .16))
    c.ellipse(21, 11 + bob, 4.0, 3.2, darken(leaf, .12))
    if dirn != "back":
        ex = (13, 18) if dirn == "front" else (17, 19)
        for x in ex:
            c.ellipse(x, 19 + bob, 1.4, 1.8, H('ffd23c'))
            c.set(x, 19 + bob, H('1e1e28'))
        c.rect(15, 22 + bob, 16, 22 + bob, darken(bark, .5))
    return c


def bat(sp, dirn="front", anim="idle", frame=0):
    c = Cv(S, S)
    b, wing = sp.get("body", H('4a3550')), sp.get("wing", H('6b4f7a'))
    up = (0, -3, 0, 3)[frame % 4]
    for s_ in (-1, 1):
        c.tri((15 + s_ * 3, 16), (15 + s_ * 13, 12 + up), (15 + s_ * 12, 20 + up // 2), wing)
        c.line(15 + s_ * 3, 16, 15 + s_ * 13, 12 + up, darken(wing, .3))
    c.ellipse(15.5, 17, 4.0, 5.0, b)
    c.ellipse(15.5, 12, 3.4, 3.0, b)
    c.tri((13, 10), (12, 5), (15, 9), b)
    c.tri((18, 10), (19, 5), (16, 9), b)
    if dirn != "back":
        c.set(14, 12, sp.get("eye", H('ff3b3b')))
        c.set(17, 12, sp.get("eye", H('ff3b3b')))
        c.set(15, 14, WHITE)
        c.set(16, 14, WHITE)
    return c


def worm(sp, dirn="side", anim="idle", frame=0):
    """Червь/змея — пустыня, пещеры."""
    c = Cv(S, S)
    b = sp["body"]
    ph = (0, 1, 2, 1)[frame % 4]
    for i in range(7):
        x = 4 + i * 4
        # средний сегмент всегда лежит на земле — остальные волной приподнимаются
        y = GROUND - 2 - abs(3 - i) - (0 if i == 3 else (1 if (i + ph) % 2 else 0))
        c.ellipse(x, y, 3.2 - i * .15, 3.0 - i * .15, b if i % 2 else lighten(b, .12))
    hx, hy = 26, GROUND - 6
    c.ellipse(hx, hy, 4.2, 3.6, b)
    if dirn != "back":
        c.set(hx + 1, hy - 1, sp.get("eye", H('ffd23c')))
        c.set(hx + 2, hy - 1, sp.get("eye", H('ffd23c')))
        if anim == "attack" and frame:
            c.ellipse(hx + 3, hy + 1, 2.2, 2.4, H('7a1f24'))
            c.set(hx + 4, hy, WHITE)
            c.set(hx + 4, hy + 2, WHITE)
    if sp.get("fins"):
        c.tri((14, 18), (10, 12), (18, 16), sp["fins"])
    return c


def crab(sp, dirn="front", anim="idle", frame=0):
    c = Cv(S, S)
    b = sp["body"]
    st = (0, 1)[frame % 2]
    la, lb = _step(anim, frame, 0)[1], _step(anim, frame, 1)[1]
    for s_ in (-1, 1):
        for i in range(3):
            lift = (la if i % 2 else lb) if s_ > 0 else (lb if i % 2 else la)
            c.line(15.5 + s_ * 6, 21 + i * 2, 15.5 + s_ * (10 + i), GROUND - lift, darken(b, .28))
    c.ellipse(15.5, 19, 8.5, 5.5, b)
    c.ellipse(15.5, 17, 5.5, 2.6, lighten(b, .22))
    claw = -2 if (anim == "attack" and frame) else 0
    for s_ in (-1, 1):
        cxx = 15.5 + s_ * 10
        c.line(15.5 + s_ * 6, 17, cxx, 15 + claw, darken(b, .18), 2)
        c.ellipse(cxx, 14 + claw, 3.2, 2.6, b)                       # основание клешни
        c.tri((cxx, 13 + claw), (cxx + s_ * 5, 9 + claw), (cxx + s_ * 2, 14 + claw),
              lighten(b, .16))                                        # верхний зуб
        c.tri((cxx, 15 + claw), (cxx + s_ * 5, 18 + claw), (cxx + s_ * 2, 15 + claw),
              darken(b, .14))                                         # нижний зуб
        c.set(cxx + s_ * 1, 14 + claw, darken(b, .4))
    if dirn != "back":
        for ex in (13, 18):
            c.line(ex, 13, ex, 11, darken(b, .3))
            c.set(ex, 10, H('1e1e28'))
    return c


BUILDERS = {"quad": quadruped, "bird": bird, "slime": slime, "spider": spider, "beetle": beetle,
            "bee": bee, "snail": snail, "ghost": ghost, "mushroom": mushroom_mob,
            "treeling": treeling, "bat": bat, "worm": worm, "crab": crab}

# ============================ каталог существ ============================
# biome: farm / forest / winter / jungle / desert / swamp / cave / any
CREATURES = {
    # --------- фермерские животные (пассивные, дают ресурсы) ---------
    "farm_cow": ("quad", "farm", dict(body=H('efe6d0'), spots=H('3a3340'), ear="flop", tail="thin",
                                      muzzle=H('f0a8a8'), hoof=H('3a3340'), belly=H('fff8ea'))),
    "farm_pig": ("quad", "farm", dict(body=H('f0a0a8'), ear="point", tail="curl", muzzle=H('ffc0c8'),
                                      hoof=H('7a4f52'))),
    "farm_sheep": ("quad", "farm", dict(body=H('efe6d0'), wool=True, ear="flop", tail="thin",
                                        muzzle=H('3a3340'), hoof=H('3a3340'), legcolor=H('4a4457'))),
    "farm_goat": ("quad", "farm", dict(body=H('d9cfbc'), ear="point", horn=H('c9b48c'), tail="thin",
                                       muzzle=H('bfae94'), hoof=H('4a3a2f'))),
    "farm_horse": ("quad", "farm", dict(body=H('8c5a35'), mane=H('3a2a20'), ear="point", tail="bushy",
                                        saddle=H('7a3f2f'), hoof=H('35302a'))),
    "farm_cat": ("quad", "farm", dict(body=H('e0a04f'), stripes=H('b8783c'), ear="point", tail="thin",
                                      eye=H('4f9e4a'), hoof=H('efe6d0'))),
    "farm_dog": ("quad", "farm", dict(body=H('b8863c'), ear="flop", tail="bushy", muzzle=H('efe6d0'),
                                      hoof=H('efe6d0'))),
    "farm_bunny": ("quad", "farm", dict(body=H('efe6d0'), ear="long", tail="bushy", muzzle=H('ffc0c8'),
                                        hoof=H('e0d6bc'), eye=H('c9302f'))),
    "farm_chicken": ("bird", "farm", dict(body=H('efe6d0'), wing=H('e0d6bc'), comb=H('c9302f'))),
    "farm_duck": ("bird", "farm", dict(body=H('f2f0e6'), wing=H('d9d3c0'), beak=H('e8b13a'))),
    # --------- лес ---------
    "forest_slime": ("slime", "forest", dict(body=H('6bc94a'))),
    "forest_spider": ("spider", "forest", dict(body=H('3a3550'), mark=H('c93a3a'))),
    "forest_wolf": ("quad", "forest", dict(body=H('7a7f8c'), ear="point", tail="bushy",
                                           muzzle=H('4a4f5b'), angry=True, hoof=H('35383f'),
                                           eye=H('ffd23c'))),
    "forest_boar": ("quad", "forest", dict(body=H('5b4a3c'), ear="point", tail="thin",
                                           tusk=H('efe6d0'), mane=H('3a2f26'), angry=True,
                                           hoof=H('2f2620'), eye=H('c9302f'))),
    "forest_treeling": ("treeling", "forest", dict()),
    "forest_mushroom": ("mushroom", "forest", dict(cap=H('c93a3a'))),
    "forest_crow": ("bird", "forest", dict(body=H('35303f'), wing=H('26222f'), beak=H('b8863c'),
                                           eye=H('ffd23c'), crest=H('26222f'), flap=True)),
    "forest_owl": ("bird", "forest", dict(body=H('8c6b4f'), wing=H('6b4f3c'), beak=H('e8b13a'),
                                          eye=H('ffd23c'), crest=H('6b4f3c'))),
    # --------- зима ---------
    "winter_slime": ("slime", "winter", dict(body=H('7fc4e8'), core=H('e8fbff'), eye=H('1f3550'))),
    "winter_wolf": ("quad", "winter", dict(body=H('cfe0f0'), ear="point", tail="bushy",
                                           muzzle=H('9fb8cf'), angry=True, hoof=H('7f93a8'),
                                           eye=H('7fe3ff'))),
    "winter_bear": ("quad", "winter", dict(body=H('e8f0f7'), ear="round", tail="thin",
                                           muzzle=H('c9d8e6'), angry=True, hoof=H('8f9eb0'),
                                           eye=H('3b4f6b'))),
    "winter_bat": ("bat", "winter", dict(body=H('3f5b7a'), wing=H('5f8cb0'), eye=H('9fe8ff'))),
    "winter_wisp": ("ghost", "winter", dict(body=(200, 236, 255, 225), eye=H('2f4a6b'))),
    "winter_penguin": ("bird", "winter", dict(body=H('2f3540'), wing=H('20252e'), beak=H('e8b13a'),
                                              eye=H('ffd23c'))),
    # --------- джунгли ---------
    "jungle_slime": ("slime", "jungle", dict(body=H('b0e04a'), core=H('ffe07a'))),
    "jungle_spider": ("spider", "jungle", dict(body=H('4a6b2f'), mark=H('ffd23c'), eye=H('a8f06b'))),
    "jungle_snake": ("worm", "jungle", dict(body=H('4f9e4a'), eye=H('ffd23c'))),
    "jungle_beetle": ("beetle", "jungle", dict(body=H('4a7f5b'), horn=True, eye=H('ffd23c'))),
    "jungle_monkey": ("quad", "jungle", dict(body=H('8c5a3c'), ear="round", tail="thin",
                                             muzzle=H('e0b48c'), hoof=H('6b4226'))),
    "jungle_parrot": ("bird", "jungle", dict(body=H('c93a3a'), wing=H('3a8cc9'), beak=H('e8b13a'),
                                             crest=H('e8c04f'), flap=True)),
    "jungle_mushroom": ("mushroom", "jungle", dict(cap=H('7a4fa8'), dots=H('a8f06b'), stem=H('d9d3c0'))),
    # --------- пустыня ---------
    "desert_scorpion": ("crab", "desert", dict(body=H('c9a24f'), eye=H('c9302f'))),
    "desert_snake": ("worm", "desert", dict(body=H('d9b45c'), eye=H('c9302f'))),
    "desert_beetle": ("beetle", "desert", dict(body=H('a8763c'), eye=H('fff2a8'))),
    "desert_mummy": ("ghost", "desert", dict(body=(226, 214, 180, 240), eye=H('7a2f2f'))),
    "desert_vulture": ("bird", "desert", dict(body=H('6b5b4f'), wing=H('4a3f35'), beak=H('e8b13a'),
                                              eye=H('c9302f'), flap=True)),
    # --------- болото ---------
    "swamp_slime": ("slime", "swamp", dict(body=H('6b7f3a'), core=H('9aff6b'), eye=H('2f3a1f'))),
    "swamp_frog": ("quad", "swamp", dict(body=H('5f9e4a'), ear="round", tail="thin",
                                         muzzle=H('a8cf7a'), hoof=H('3f6b34'), eye=H('ffd23c'))),
    "swamp_leech": ("worm", "swamp", dict(body=H('7a3a4f'), eye=H('ff3b3b'), fins=H('a84f6b'))),
    "swamp_ghost": ("ghost", "swamp", dict(body=(170, 220, 180, 215), eye=H('1f4a3a'))),
    "swamp_snail": ("snail", "swamp", dict(body=H('9ec97a'), shell=H('7a5b3c'))),
    "swamp_mosquito": ("bee", "swamp", dict(body=H('5b4a3a'), stripe=H('2b2b33'))),
    # --------- пещеры ---------
    "cave_bat": ("bat", "cave", dict()),
    "cave_spider": ("spider", "cave", dict(body=H('4a4f6b'), mark=H('7fe3ff'), eye=H('9fe8ff'))),
    "cave_slime": ("slime", "cave", dict(body=H('8c6bff'), core=H('ffe9a8'))),
    "cave_worm": ("worm", "cave", dict(body=H('a86b7a'), eye=H('ff9a3c'))),
    "cave_beetle": ("beetle", "cave", dict(body=H('c9a02f'), eye=H('fff2a8'))),
    "cave_rat": ("quad", "cave", dict(body=H('6b6355'), ear="round", tail="thin", muzzle=H('c9a8a0'),
                                      hoof=H('c9a8a0'), eye=H('c9302f'))),
    "cave_crystal_slime": ("slime", "cave", dict(body=H('7fe3ff'), core=H('ffffff'), crown=True)),
    # --------- вездесущие ---------
    "beach_crab": ("crab", "beach", dict(body=H('e0563c'), eye=H('20202e'), claw=H('ff7a5b'))),
    "beach_gull": ("bird", "beach", dict(body=H('efe6d0'), wing=H('cfd6e4'), beak=H('e8b13a'),
                                        eye=H('20202e'))),
    "any_bee": ("bee", "any", dict(body=H('e8b13a'))),
    "any_snail": ("snail", "any", dict(body=H('9ec97a'), shell=H('b8783c'))),
    "any_ghost": ("ghost", "any", dict()),
}


# ============================ БОССЫ (64x64) ============================
def _boss_face(c, dirn):
    return dirn != "back"


def boss_treant(dirn="front", anim="idle", frame=0):
    c = Cv(BS, BS)
    bark, leaf = H('6b4a2f'), H('3f7a3c')
    bob = _bob(anim, frame)
    up = -4 if (anim == "attack" and frame) else 0
    c.trapezoid(20 + bob, 56, 18, 30, 32, bark)
    for x in (23, 34, 42):
        c.line(x, 26 + bob, x - 2, 54, darken(bark, .10))
    c.rect(14, 56, 24, 60, darken(bark, .28))
    c.rect(39, 56, 49, 60, darken(bark, .28))
    c.line(20, 28 + bob, 6, 20 + bob + up, bark, 3)
    c.line(6, 20 + bob + up, 3, 30 + bob + up, bark, 2)
    c.line(43, 28 + bob, 57, 20 + bob + up, bark, 3)
    c.line(57, 20 + bob + up, 60, 30 + bob + up, bark, 2)
    c.ellipse(32, 12 + bob, 24, 11, leaf)
    c.ellipse(16, 10 + bob, 9, 6, lighten(leaf, .18))
    c.ellipse(46, 13 + bob, 10, 6, darken(leaf, .14))
    c.ellipse(32, 6 + bob, 12, 5, lighten(leaf, .1))
    c.dither_shade((0, 0, 63, 26), .10, 4, False, "green")
    c.dither_shade((0, 0, 63, 26), .08, 5, True, "green")
    for (ax, ay) in ((20, 8), (40, 6), (28, 16), (50, 10)):
        c.ellipse(ax, ay + bob, 1.6, 1.6, H('c93a3a'))
    if _boss_face(c, dirn):
        ex = (25, 39) if dirn == "front" else (35, 45)
        for x in ex:
            c.ellipse(x, 30 + bob, 4.0, 4.4, H('ffd23c'))
            c.ellipse(x, 31 + bob, 1.8, 2.0, H('1e1e28'))
        c.ellipse(32, 40 + bob, 6.5, 4.0 if anim != "attack" else 5.5, H('2b1d14'))
        for x in range(27, 38, 3):
            c.line(x, 37 + bob, x, 43 + bob, H('efe6d0'))
    return c


def boss_spider_queen(dirn="front", anim="idle", frame=0):
    c = Cv(BS, BS)
    body, mark = H('3a2f4a'), H('c93a3a')
    st = (0, 1, 2, 1)[frame % 4] if anim != "attack" else (0, 3)[frame % 2]
    for s_ in (-1, 1):
        for (lx, ly) in ((22, 24), (26, 32), (24, 42), (18, 50)):
            c.line(32 + s_ * 6, 34, 32 + s_ * lx, ly - st, darken(body, .25), 3)
            c.line(32 + s_ * lx, ly - st, 32 + s_ * (lx + 6), ly + 8, darken(body, .3), 2)
    c.ellipse(32, 38, 18, 15, body)
    c.ellipse(32, 34, 10, 7, lighten(body, .16))
    c.ellipse(32, 40, 6, 9, mark)
    c.ellipse(32, 48, 3, 4, mark)
    c.ellipse(32, 20, 12, 10, darken(body, .1))
    c.ellipse(32, 16, 7, 4, lighten(body, .18))
    if _boss_face(c, dirn):
        for (ex, ey) in ((26, 18), (38, 18), (29, 22), (35, 22), (23, 22), (41, 22)):
            c.ellipse(ex, ey, 1.8, 1.8, H('ff3b3b'))
            c.set(ex, ey - 1, H('ffd6d6'))
        fang = 4 if (anim == "attack" and frame) else 0
        c.line(28, 27, 26, 32 + fang, H('e0d6bc'), 2)
        c.line(36, 27, 38, 32 + fang, H('e0d6bc'), 2)
    c.rect(26, 8, 38, 10, H('e8b13a'))
    for x in (26, 32, 38):
        c.line(x, 4, x, 8, H('e8b13a'))
    c.set(32, 4, H('ff5f8a'))
    return c


def boss_stone_golem(dirn="front", anim="idle", frame=0):
    c = Cv(BS, BS)
    rock, moss, core = H('7a7f8c'), H('5f8c4a'), H('ffb13a')
    bob = _bob(anim, frame)
    swing = -6 if (anim == "attack" and frame) else 0
    c.rect(18, 46, 28, 60, darken(rock, .12))
    c.rect(36, 46, 46, 60, darken(rock, .12))
    c.rect(14, 58, 30, 61, darken(rock, .3))
    c.rect(34, 58, 50, 61, darken(rock, .3))
    c.ellipse(32, 32 + bob, 18, 15, rock)
    c.rect(14, 22 + bob, 50, 44 + bob, rock)
    c.ellipse(10, 28 + bob, 7, 7, rock)
    c.ellipse(54, 28 + bob, 7, 7, rock)
    c.rect(4, 30 + bob + swing, 12, 50 + bob + swing, rock)
    c.rect(52, 30 + bob + swing, 60, 50 + bob + swing, rock)
    c.ellipse(8, 52 + bob + swing, 8, 7, rock)
    c.ellipse(56, 52 + bob + swing, 8, 7, rock)
    c.ellipse(32, 34 + bob, 6, 6, core)
    c.ring(32, 34 + bob, 8, 8, darken(rock, .35))
    c.ellipse(32, 34 + bob, 3, 3, lighten(core, .5))
    c.ellipse(32, 14 + bob, 12, 9, rock)
    c.rect(20, 14 + bob, 44, 20 + bob, rock)
    if _boss_face(c, dirn):
        ex = (26, 38) if dirn == "front" else (34, 44)
        for x in ex:
            c.ellipse(x, 14 + bob, 3.0, 2.2, core)
        c.rect(24, 20 + bob, 40, 21 + bob, darken(rock, .4))
    for (mx, my, mr) in ((18, 8, 6), (44, 9, 5), (12, 24, 4), (50, 40, 4), (30, 6, 5)):
        c.ellipse(mx, my + bob, mr, mr * .6, moss)
    c.speckle((4, 4, 60, 60), darken(rock, .18), .10, 3)
    c.speckle((4, 4, 60, 60), lighten(rock, .16), .07, 9)
    return c


def boss_harvest_king(dirn="front", anim="idle", frame=0):
    c = Cv(BS, BS)
    pk, vine, steel = H('e07f2f'), H('4f8c4a'), H('b9c4d4')
    bob = _bob(anim, frame)
    sw = 6 if (anim == "attack" and frame) else 0
    c.rect(20, 44, 28, 58, H('3a2f26'))
    c.rect(36, 44, 44, 58, H('3a2f26'))
    c.rect(18, 56, 30, 60, H('241d18'))
    c.rect(34, 56, 46, 60, H('241d18'))
    c.trapezoid(26 + bob, 46, 26, 34, 32, H('5b3f28'))
    c.rect(8, 28 + bob, 16, 48 + bob, H('5b3f28'))
    c.rect(48, 28 + bob, 56, 48 + bob, H('5b3f28'))
    c.ellipse(12, 50 + bob, 5, 5, H('e2a778'))
    c.ellipse(52, 50 + bob, 5, 5, H('e2a778'))
    c.rect(10, 26 + bob, 18, 32 + bob, steel)
    c.rect(46, 26 + bob, 54, 32 + bob, steel)
    c.ellipse(32, 30 + bob, 15, 8, steel)
    c.rect(28, 30 + bob, 36, 44 + bob, darken(steel, .2))
    c.ellipse(32, 15 + bob, 17, 13, pk)
    for dx in (-11, -5.5, 0, 5.5, 11):
        c.line(32 + dx, 4 + bob, 32 + dx, 27 + bob, darken(pk, .18))
    c.ellipse(24, 10 + bob, 6, 4, lighten(pk, .22))
    c.line(32, 2 + bob, 32, 6 + bob, vine, 3)
    c.line(33, 1 + bob, 38, 3 + bob, vine)
    if _boss_face(c, dirn):
        c.tri((22, 12 + bob), (28, 12 + bob), (25, 18 + bob), H('ffe07a'))
        c.tri((36, 12 + bob), (42, 12 + bob), (39, 18 + bob), H('ffe07a'))
        c.rect(24, 21 + bob, 40, 24 + bob, H('2b1d14'))
        for x in range(25, 40, 4):
            c.tri((x, 21 + bob), (x + 2, 21 + bob), (x + 1, 24 + bob), H('ffe07a'))
    # коса
    c.line(56 - sw, 6, 52 - sw, 54, H('5b3f28'), 2)
    c.crescent(50 - sw, 10, 14, 12, 3, steel, quad=(-1, -1))
    return c


def boss_frost_archmage(dirn="front", anim="idle", frame=0):
    c = Cv(BS, BS)
    robe, ice, skin = H('3f6b9e'), H('9fe8ff'), H('cfe0f0')
    bob = (0, -1, -2, -1)[frame % 4] if anim != "attack" else (-2, 1)[frame % 2]
    c.trapezoid(24 + bob, 58, 22, 40, 32, robe)
    c.rect(10, 58, 54, 60, darken(robe, .3))
    arm = -6 if (anim == "attack" and frame) else 0
    c.rect(8, 26 + bob + arm, 18, 46 + bob, robe)
    c.rect(46, 26 + bob + arm, 56, 46 + bob, robe)
    c.ellipse(13, 48 + bob, 5, 5, skin)
    c.ellipse(51, 48 + bob, 5, 5, skin)
    c.ellipse(32, 26 + bob, 14, 9, lighten(robe, .15))
    for x in range(14, 52, 6):
        c.line(x, 34 + bob, x - 2, 57, darken(robe, .12))
    c.ellipse(32, 16 + bob, 8, 8, skin)
    if _boss_face(c, dirn):
        c.ellipse(32, 24 + bob, 7, 10, H('eaf6ff'))
        c.tri((26, 30 + bob), (38, 30 + bob), (32, 44 + bob), H('eaf6ff'))
        ex = ((27, 30), (34, 37)) if dirn == "front" else ((34, 37), (40, 43))
        for (a0, a1) in ex:
            c.rect(a0, 15 + bob, a1, 16 + bob, H('7fe3ff'))
            c.set(a0 + 1, 15 + bob, WHITE)
    else:
        c.ellipse(32, 18 + bob, 8, 7, H('eaf6ff'))
    c.ellipse(32, 8 + bob, 11, 6, H('35608c'))
    c.rect(21, 8 + bob, 43, 11 + bob, H('35608c'))
    for x in (22, 27, 32, 37, 42):
        c.line(x, 1 + bob, x, 7 + bob, ice)
    c.line(52, 10, 50, 56, H('5b4a6b'), 2)
    c.ellipse(52, 6, 6, 6, ice)
    c.ellipse(50, 4, 2.4, 2.0, WHITE)
    c.ring(52, 6, 8, 8, mix(ice, WHITE, .3))
    for (sx, sy) in ((6, 12), (58, 20), (12, 40), (44, 8)):
        c.set(sx, sy, WHITE)
        c.set(sx + 1, sy + 1, ice)
    return c


def boss_sand_wyrm(dirn="front", anim="idle", frame=0):
    c = Cv(BS, BS)
    body, plate, maw = H('d9b45c'), H('a8875b'), H('7a2f2f')
    ph = (0, 2, 4, 2)[frame % 4]
    open_ = anim == "attack" and frame
    # кольца тела, выходящие из песка (сегменты с зазорами)
    c.ellipse(32, 60, 22, 5, H('c9a86b'))          # песчаная воронка
    c.ring(32, 60, 22, 5, H('a8875b'))
    seg = ((22, 54, 11), (40, 47, 10), (22, 40, 9), (40, 33, 8))
    for i, (x, y, r) in enumerate(seg):
        x += ph // 2 * (1 if i % 2 else -1)
        c.ellipse(x, y, r, r * .82, body if i % 2 else lighten(body, .08))
        c.ring(x, y, r, r * .82, darken(body, .32))
        c.ellipse(x - r * .4, y - r * .35, r * .35, r * .25, lighten(body, .28))
    hx, hy = 32 + ph, 16
    c.ellipse(hx, hy, 13, 11, body)
    c.ring(hx, hy, 13, 11, darken(body, .3))
    c.ellipse(hx, hy - 4, 8, 4, lighten(body, .22))
    for s_ in (-1, 1):
        c.tri((hx + s_ * 8, hy - 8), (hx + s_ * 16, hy - 16), (hx + s_ * 14, hy - 2), plate)
    if _boss_face(c, dirn):
        ex = ((hx - 6, hy - 2), (hx + 6, hy - 2)) if dirn == "front" else ((hx + 3, hy - 2), (hx + 9, hy - 2))
        for (a, b) in ex:
            c.ellipse(a, b, 2.6, 2.2, H('ffd23c'))
            c.set(a, b, H('1e1e28'))
        c.ellipse(hx, hy + 7, 8, 5 if not open_ else 8, maw)
        for i in range(-6, 7, 3):
            c.line(hx + i, hy + 3, hx + i, hy + (6 if not open_ else 9), H('efe6d0'))
    c.speckle((0, 0, 63, 63), darken(body, .16), .07, 12)
    return c


def boss_bog_horror(dirn="front", anim="idle", frame=0):
    c = Cv(BS, BS)
    flesh, slime_c, eyeg = H('4a5b3a'), H('7f9e4a'), H('9aff6b')
    bob = _bob(anim, frame)
    reach = -8 if (anim == "attack" and frame) else 0
    # щупальца
    for s_ in (-1, 1):
        for i, (lx, ly) in enumerate(((18, 44), (24, 50), (14, 54))):
            c.line(32 + s_ * 8, 40 + bob, 32 + s_ * lx, ly, darken(flesh, .2), 3)
            c.line(32 + s_ * lx, ly, 32 + s_ * (lx + 5), ly + 6, darken(flesh, .3), 2)
    c.ellipse(32, 38 + bob, 20, 18, flesh)
    c.ellipse(32, 32 + bob, 13, 9, slime_c)
    c.dither_shade((12, 20, 52, 56), .12, 3, False, "green")
    # руки-коряги
    c.line(14, 30 + bob, 4, 20 + bob + reach, H('3a2f26'), 3)
    c.line(50, 30 + bob, 60, 20 + bob + reach, H('3a2f26'), 3)
    c.line(4, 20 + bob + reach, 2, 12 + bob + reach, H('3a2f26'), 2)
    c.line(60, 20 + bob + reach, 62, 12 + bob + reach, H('3a2f26'), 2)
    # рога/камыш
    for (rx, ry) in ((20, 14), (26, 10), (38, 10), (44, 14)):
        c.line(rx, 24 + bob, rx - 2, ry + bob, H('6b5b2f'))
        c.ellipse(rx - 2, ry + bob, 1.6, 2.6, H('8c7a3c'))
    if _boss_face(c, dirn):
        ex = ((24, 34), (40, 34)) if dirn == "front" else ((38, 34), (48, 34))
        for (a, b) in ex:
            c.ellipse(a, b + bob, 4.4, 4.0, eyeg)
            c.ellipse(a, b + bob, 1.8, 2.6, H('1e2a18'))
        mouth_h = 4 if not (anim == "attack" and frame) else 9
        c.ellipse(32, 46 + bob, 9, mouth_h, H('1f2a16'))
        for i in range(-6, 7, 3):
            c.line(32 + i, 43 + bob, 32 + i, 46 + bob + mouth_h - 2, H('cfe0b0'))
    for (bx, by) in ((16, 46), (48, 42), (30, 54), (20, 24), (46, 26)):
        c.ellipse(bx, by + bob, 2.2, 2.0, lighten(slime_c, .3))
    return c


def boss_cave_serpent(dirn="front", anim="idle", frame=0):
    """Кристаллический змей пещер — хранитель алмазного сундука."""
    c = Cv(BS, BS)
    body, cry = H('4a4f7a'), H('7fe3ff')
    ph = (0, 2, 4, 2)[frame % 4]
    for i in range(7):
        x = 10 + i * 7
        y = 46 + (6 if (i + ph // 2) % 2 else -6) - i
        r = 8 - i * .4
        c.ellipse(x, y, r, r, body)
        c.tri((x - 2, y - r), (x + 2, y - r), (x, y - r - 5), cry)
    hx, hy = 46 + ph // 2, 18
    c.ellipse(hx, hy, 12, 10, body)
    c.tri((hx - 8, hy - 6), (hx - 2, hy - 6), (hx - 6, hy - 18), cry)
    c.tri((hx + 2, hy - 6), (hx + 8, hy - 6), (hx + 5, hy - 16), cry)
    if _boss_face(c, dirn):
        for (a, b) in (((hx - 5, hy - 1), (hx + 5, hy - 1)) if dirn == "front"
                       else ((hx + 2, hy - 1), (hx + 8, hy - 1))):
            c.ellipse(a, b, 2.4, 2.0, H('ff9a3c'))
            c.set(a, b, H('1e1e28'))
        openm = anim == "attack" and frame
        c.ellipse(hx, hy + 6, 7, 4 if not openm else 8, H('2b1d24'))
        for i in range(-4, 5, 3):
            c.line(hx + i, hy + 3, hx + i, hy + (6 if not openm else 10), cry)
    c.speckle((0, 0, 63, 63), lighten(body, .2), .05, 4)
    return c


BOSSES = {
    "boss_treant": ("forest", boss_treant),
    "boss_frost_archmage": ("winter", boss_frost_archmage),
    "boss_spider_queen": ("jungle", boss_spider_queen),
    "boss_sand_wyrm": ("desert", boss_sand_wyrm),
    "boss_bog_horror": ("swamp", boss_bog_horror),
    "boss_stone_golem": ("cave", boss_stone_golem),
    "boss_cave_serpent": ("cave", boss_cave_serpent),
    "boss_harvest_king": ("farm", boss_harvest_king),
}


def build():
    for name, (kind, biome, sp) in CREATURES.items():
        fn = BUILDERS[kind]
        cat = "animals" if name.startswith("farm") else "mobs"
        for dirn in DIRS:
            for anim, nf in ANIMS.items():
                for f in range(nf):
                    cv = fn(sp, dirn, anim, f)
                    # тень рисуем сами и всегда на линии земли — иначе она прыгает
                    # по кадрам (drop_shadow по умолчанию цепляется за нижний пиксель)
                    cv.drop_shadow(cy=GROUND, ry=2, alpha=90)
                    reg(cat, "%s_%s_%s_%d" % (name, dirn, anim, f), cv,
                        shadow=False, tags=[cat, biome, dirn, anim])
    for name, (biome, fn) in BOSSES.items():
        for dirn in DIRS:
            for anim, nf in ANIMS.items():
                for f in range(nf):
                    reg("bosses", "%s_%s_%s_%d" % (name, dirn, anim, f), fn(dirn, anim, f),
                        shadow=True, tags=["boss", biome, dirn, anim])
