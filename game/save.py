# -*- coding: utf-8 -*-
"""Сохранение и загрузка миров (слоты). Формат — JSON, читаемый и переносимый.

Сохраняем: сид и размер мира, время суток, день, изменения мира относительно
генерации (срубленные деревья, постройки, грядки, надписи на табличках),
инвентарь и характеристики игрока, состояние NPC и убитых боссов.
"""
import json
import os
import time

from game.paths import ensure_save_dir, SAVE_DIR

VERSION = 2
SLOTS = 6


def slot_path(slot):
    return os.path.join(SAVE_DIR, "world%d.json" % int(slot))


def _k2s(key):
    return "%d,%d" % key


def _s2k(s):
    tx, _, ty = s.partition(",")
    return (int(tx), int(ty))


# --------------------------------------------------------------- запись
def world_to_dict(world, nick=""):
    w = world
    p = w.player
    log = {}
    for lvname, cells in w.static_log.items():
        log[lvname] = {_k2s(k): v for k, v in cells.items()}
    return {
        "version": VERSION,
        "saved_at": time.time(),
        "nick": nick or p.name,
        "seed": w.seed,
        "size": getattr(w, "size", None),
        "difficulty": getattr(w, "difficulty", "normal"),
        "time": round(w.time, 2),
        "day": w.day,
        "level": w.cur,
        "bosses": ["|".join(str(x) for x in tag) for tag in w.spawned_bosses],
        "static_log": log,
        "player": {
            "kind": p.kind, "name": p.name, "x": p.x, "y": p.y,
            "hp": p.hp, "max_hp": p.max_hp, "mana": p.mana, "max_mana": p.max_mana,
            "hunger": p.hunger, "sanity": p.sanity, "stamina": p.stamina,
            "xp": p.xp, "level": p.level, "sel": p.sel,
            "slots": [[s[0], s[1]] for s in p.slots],
            "stats": dict(p.stats), "coins_earned": p.coins_earned, "deaths": p.deaths,
        },
        "shop_stock": {k: dict(v) for k, v in getattr(w, "shop_stock", {}).items()},
        "village_coins": getattr(w, "village_coins", 0),
        "npcs": [{"key": n.key, "x": round(n.x, 1), "y": round(n.y, 1),
                  "hp": round(n.hp, 1), "home": [n.home[0], n.home[1]]} for n in w.npcs],
    }


def save_world(world, slot, nick=""):
    ensure_save_dir()
    data = world_to_dict(world, nick)
    tmp = slot_path(slot) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, slot_path(slot))
    return slot_path(slot)


# --------------------------------------------------------------- чтение
def load_dict(slot):
    try:
        with open(slot_path(slot), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def slot_info(slot):
    """Короткая сводка для меню загрузки (или None, если слот пуст)."""
    d = load_dict(slot)
    if not d:
        return None
    pl = d.get("player", {})
    return {
        "slot": slot, "nick": d.get("nick", "?"), "day": d.get("day", 1),
        "level": pl.get("level", 1), "kind": pl.get("kind", "player_hero"),
        "seed": d.get("seed", 0), "size": d.get("size"),
        "difficulty": d.get("difficulty", "normal"),
        "when": time.strftime("%d.%m %H:%M", time.localtime(d.get("saved_at", 0))),
        "where": "пещера" if str(d.get("level", "")).startswith("cave") else "поверхность",
    }


def all_slots():
    return [slot_info(i) for i in range(1, SLOTS + 1)]


def apply_to_world(world, d):
    """Накладывает сохранение на уже созданный по тому же сиду мир."""
    w = world
    w.time = float(d.get("time", w.time))
    w.day = int(d.get("day", 1))
    for lvname, cells in (d.get("static_log") or {}).items():
        w.ensure_level(lvname)
        for skey, val in cells.items():
            tx, ty = _s2k(skey)
            w.static_log.setdefault(lvname, {})[(tx, ty)] = val
            w.apply_static(lvname, tx, ty, val)
    w.spawned_bosses = set(tuple(s.split("|")) for s in d.get("bosses", []))
    pd = d.get("player") or {}
    p = w.player
    p.name = pd.get("name", p.name)
    p.x, p.y = float(pd.get("x", p.x)), float(pd.get("y", p.y))
    p.hp, p.max_hp = float(pd.get("hp", p.hp)), float(pd.get("max_hp", p.max_hp))
    p.mana, p.max_mana = float(pd.get("mana", p.mana)), float(pd.get("max_mana", p.max_mana))
    p.hunger = float(pd.get("hunger", p.hunger))
    p.sanity = float(pd.get("sanity", p.sanity))
    p.stamina = float(pd.get("stamina", p.stamina))
    p.xp, p.level = int(pd.get("xp", 0)), int(pd.get("level", 1))
    p.sel = int(pd.get("sel", 0))
    slots = pd.get("slots")
    if slots:
        p.slots = [[it, n] for (it, n) in slots][:20]
        while len(p.slots) < 20:
            p.slots.append([None, 0])
    p.stats.update(pd.get("stats") or {})
    p.coins_earned = int(pd.get("coins_earned", 0))
    p.deaths = int(pd.get("deaths", 0))
    w.shop_stock = {k: dict(v) for k, v in (d.get("shop_stock") or {}).items()}
    w.village_coins = int(d.get("village_coins", 0))
    for npc, row in zip(w.npcs, d.get("npcs") or []):
        if npc.key == row.get("key"):
            npc.x, npc.y = float(row["x"]), float(row["y"])
            npc.hp = float(row.get("hp", npc.hp))
            npc.home = (float(row["home"][0]), float(row["home"][1]))
    lvl = d.get("level", "overworld")
    if lvl != w.cur:
        w.switch_level(lvl, keep_pos=True)
        p.x, p.y = float(pd.get("x", p.x)), float(pd.get("y", p.y))
    w.msg("Мир загружен: день %d" % w.day)
    return w
