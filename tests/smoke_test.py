#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Headless-прогон: логика мира + полный кадр отрисовки через заглушку pygame.
Проверяет, что игра запускается, лобби работает, персонаж создаётся,
крафт/сундуки/пещеры/боссы/музыка не падают.

    python tests/smoke_test.py
"""
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

FAILS = []


def check(name, cond, extra=""):
    print("  %-52s %s %s" % (name, "OK" if cond else "FAIL", extra))
    if not cond:
        FAILS.append(name)


def test_data():
    from game import data
    print("\n[данные]")
    check("данные консистентны", not data.validate(), str(data.validate())[:120])
    check("предметов >= 110", len(data.ITEMS) >= 110, len(data.ITEMS))
    check("рецептов >= 70", len(data.RECIPES) >= 70, len(data.RECIPES))
    check("посохов >= 12", len([k for k in data.ITEMS if k.startswith("staff_")]) >= 12)
    check("биомов >= 7", len(data.BIOMES) >= 7, len(data.BIOMES))
    check("боссов = 8", len(data.BOSSES) == 8, len(data.BOSSES))
    check("мобов >= 55", len(data.MOBS) >= 55, len(data.MOBS))
    for b, mobs in data.BIOME_MOBS.items():
        check("в биоме %s >= 5 мобов" % b, len(mobs) >= 5, len(mobs))


def test_logic():
    from game.world import World
    from game import data, worldgen
    from game.worldgen import TILE
    print("\n[логика мира]")
    w = World(seed=42, player_kind="player_hero")
    p = w.player
    check("мир создан", len(w.level.statics) > 1000, len(w.level.statics))
    check("NPC деревни на месте", len(w.npcs) >= 20, len(w.npcs))
    check("мобы заспавнены", len(w.mobs) > 30, len(w.mobs))
    random.seed(3)
    for i in range(60 * 60):
        w.update(1 / 60.0, (math.cos(i * .02), math.sin(i * .017)), sprint=(i % 200 < 30))
        if i % 20 == 0:
            w.player_attack()
    check("минуту симуляции прожили", True)
    check("день/ночь идёт", w.time > 60, "%.0fs фаза=%s" % (w.time, w.phase))
    check("музыка выбрана", w.music in ("lobby",) or w.music.startswith(("biome_", "boss_")), w.music)
    # крафт
    p.give("log", 40)
    p.give("stone", 40)
    p.give("ingot_iron", 20)
    p.give("ingot_gold", 10)
    p.give("gem_diamond", 4)
    rec = {r[0]: r for r in data.RECIPES}
    check("крафт досок", w.craft(rec["plank"]))
    p.give("plank", 40)
    check("крафт верстака", w.craft(rec["b_workbench"]))
    p.sel = [i for i, s in enumerate(p.slots) if s[0] == "b_workbench"][0]
    p.dirn, p.flip = "side", False
    placed = w.place_held()
    check("верстак поставлен", placed)
    if placed:
        check("верстак открывает крафт", w.interact() == ("ui", "craft:workbench"))
    check("рецептов наковальни >= 20", len(w.recipes_for("anvil")) >= 20)
    # алмазный ключ и сундук
    p.give("key_shard", 3)
    check("крафт алмазного ключа", w.craft(rec["key_diamond"]) and p.count("key_diamond") >= 1)
    tx, ty = int(p.x // TILE), int(p.y // TILE) + 1
    w.level.statics.pop((tx, ty), None)
    w.level.add(worldgen.Static("chest", "buildings/chest_diamond", tx, ty, 999, True,
                                {"loot": "diamond", "opened": False, "locked": True,
                                 "key": "key_diamond"}))
    p.dirn = "front"
    before = len(w.drops)
    w.interact()
    w.interact()
    check("алмазный сундук открылся ключом", len(w.drops) > before, "+%d предметов"
          % (len(w.drops) - before))
    # пещера + босс
    w.enter_cave(0)
    check("пещера сгенерирована", w.cur.startswith("cave") and len(w.level.statics) > 200,
          len(w.level.statics))
    check("в пещере есть босс", len(w.level.boss_spots) >= 1, w.level.boss_spots)
    bx, by = w.level.boss_spots[0][1], w.level.boss_spots[0][2]
    p.x, p.y = bx * TILE + 16, by * TILE + 16
    p.max_hp = p.hp = 99999
    boss = w.try_activate_boss()
    check("босс активирован", boss is not None and boss.is_boss,
          boss.name if boss else "нет")
    check("музыка босса", w.desired_music() == boss.key, w.desired_music())
    for i in range(60 * 12):
        w.update(1 / 60.0, (0, 0))
        if i % 10 == 0:
            w.hit_mob(boss, 40, "fire")
    check("босс убит уроном игрока", not boss.alive, "hp=%.0f" % boss.hp)
    check("после смерти босса музыка вернулась к биому", w.desired_music().startswith("biome_"),
          w.desired_music())
    w.leave_cave()
    check("вернулись на поверхность", w.cur == "overworld")
    # все направления спрайтов игрока существуют
    return w


def test_sprites():
    print("\n[спрайты]")
    from engine import core, art_chars, art_creatures, art_objects, art_build
    core.clear()
    art_chars.build()
    art_creatures.build()
    art_objects.build()
    art_build.build()
    keys = set("%s/%s" % (s["cat"], s["name"]) for s in core.SPRITES)
    check("всего спрайтов >= 2500", len(keys) >= 2500, len(keys))
    need = []
    from game import data
    for pk, spec in data.PLAYERS.items():
        for d in ("front", "side", "back"):
            for anim, n in (("idle", 2), ("walk", 4), ("attack", 2)):
                for f in range(n):
                    need.append("player/%s_%s_%s_%d" % (spec["spr"], d, anim, f))
    for m in data.MOBS:
        cat = ("enemies" if m.startswith("enemy_") else
               ("animals" if m.startswith("farm_") else "mobs"))
        for d in ("front", "side", "back"):
            need.append("%s/%s_%s_idle_0" % (cat, m, d))
            need.append("%s/%s_%s_walk_1" % (cat, m, d))
            need.append("%s/%s_%s_attack_1" % (cat, m, d))
    for b in data.BOSSES:
        for d in ("front", "side", "back"):
            need.append("bosses/%s_%s_idle_0" % (b, d))
            need.append("bosses/%s_%s_attack_1" % (b, d))
    for it in data.ITEMS.values():
        need.append(it[1])
        need.append(it[1] + "_back" if it[1].startswith(("items/", "weapons/")) else it[1])
    for bn, spec in data.BIOMES.items():
        for f in spec["floor"]:
            need.append("tiles/" + f)
        for (prop, ch) in spec["props"]:
            need.append("flora/" + prop)
    for c in data.CROPS:
        for st in range(4):
            need.append("flora/crop_%s_%d" % (c, st))
    missing = sorted(set(n for n in need if n not in keys))
    check("все спрайты, которые просит игра, существуют", not missing,
          ("нет: %s" % missing[:6]) if missing else "%d проверено" % len(set(need)))
    empty = [s for s in core.SPRITES
             if sum(1 for px in s["img"].getdata() if px[3] > 30) < 12]
    check("нет пустых спрайтов", not empty, [s["name"] for s in empty[:5]])


def test_music():
    print("\n[музыка]")
    import numpy as np
    from engine import music
    names = list(music.TRACKS.keys())
    check("треков >= 16 (лобби + 7 биомов + 8 боссов)", len(names) >= 16, len(names))
    from game import data
    for b in data.BIOMES:
        check("есть тема биома %s" % b, data.BIOMES[b]["music"] in music.TRACKS)
    for b in data.BOSSES:
        check("есть тема босса %s" % b, b in music.TRACKS)
    a = music.TRACKS["lobby"]()
    check("лобби-трек не тишина", float(np.abs(a).max()) > .3 and len(a) > 22050 * 20,
          "%.1fs peak %.2f" % (len(a) / 22050.0, float(np.abs(a).max())))
    b = music.TRACKS["boss_stone_golem"]()
    check("трек босса громче и длиннее 40с", len(b) > 22050 * 40, "%.1fs" % (len(b) / 22050.0))


def test_render(frames=240):
    print("\n[отрисовка + ввод через заглушку pygame]")
    from tests import pygame_stub
    pg = pygame_stub.install()
    from game.app import main as run_app, Game
    from game.assets import Assets, MusicMan
    import pygame  # это уже заглушка
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    a = Assets(scale=2)
    n = a.load()
    check("ассеты загружены с диска", n > 2000, n)
    check("музыкальные файлы найдены", len(a.music) >= 10, len(a.music))
    mus = MusicMan(a)
    g = Game(screen, a, mus)
    check("стартовое состояние — лобби", g.state == "lobby" and g.menu == "main")
    g.draw()
    check("главное меню рисуется", True)
    # заглядываем в раздел поиска LAN-игр и возвращаемся
    from game.app import MENU_ITEMS
    for _ in range([a for (_, a) in MENU_ITEMS].index("join")):
        pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    g.handle_events()
    check("открылся поиск игр по LAN", g.menu == "browse")
    g.draw()
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_i))
    g.handle_events()
    g.draw()
    check("работает ручной ввод IP", g.editing == "ip")
    for ch in "127.0.0.1":
        pg.event.post(pygame.Event(pygame.KEYDOWN, key=ord(ch), unicode=ch))
    g.handle_events()
    check("IP набирается", g.text_buf == "127.0.0.1", g.text_buf)
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    g.handle_events()
    check("вернулись в главное меню", g.menu == "main" and not g.editing)
    # одиночная игра: возвращаемся к первому пункту -> Enter -> выбор персонажа -> Enter
    for _ in range([a for (_, a) in MENU_ITEMS].index("join")):
        pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_UP))
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    g.handle_events()
    check("открылся выбор персонажа", g.menu == "char" and g.pending == "sp")
    g.draw()
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    g.handle_events()
    check("игра началась из лобби", g.state == "play" and g.world is not None)
    # играем N кадров с движением и действиями
    pressed = {pygame.K_d: True}
    pygame.key.state = pressed
    for i in range(frames):
        if i % 40 == 0:
            pygame.key.state = {pygame.K_d: i % 80 == 0, pygame.K_s: i % 80 != 0,
                                pygame.K_LSHIFT: i % 120 == 0}
        if i == 60:
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_TAB))
        if i == 90:
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_TAB))
        if i == 100:
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_c))
        if i == 120:
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        if i == 140:
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        if i == 150:
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_e))
        if i == 160:
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_f))
        if i == 170:
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        if i == 180:
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_h))
        if i == 200:
            pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_h))
        g.handle_events()
        g.update(1 / 60.0)
        g.draw()
    check("%d кадров игры без исключений" % frames, True,
          "биом=%s мобов=%d" % (g.world.biome, len(g.world.mobs)))
    check("музыка переключилась на трек биома/босса",
          (mus.cur or "").startswith(("biome_", "boss_")), mus.cur)
    # проверяем ночь: перематываем время
    g.world.time = 320
    for i in range(30):
        g.update(1 / 60.0)
        g.draw()
    check("ночь рисуется (тьма > 0)", g.world.darkness() > 0.2,
          "%.2f" % g.world.darkness())
    # пещера: спуск и отрисовка
    g.world.enter_cave(0)
    for i in range(60):
        g.update(1 / 60.0)
        g.draw()
    check("пещера рисуется", g.world.cur.startswith("cave"))
    # смерть и рестарт
    g.world.player.hp = 0
    g.world.player.alive = False
    g.world.update(1 / 60.0)
    g.update(1 / 60.0)
    check("экран смерти", g.state == "dead", g.state)
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_r))
    g.handle_events()
    check("рестарт из смерти", g.state == "play" and g.world.player.alive)
    for i in range(30):
        g.update(1 / 60.0)
        g.draw()
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    g.handle_events()
    check("пауза", g.state == "pause")
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_q))
    g.handle_events()
    check("выход в лобби", g.state == "lobby")


def main():
    print("=" * 74)
    print("FARM SURVIVAL — smoke test")
    print("=" * 74)
    test_data()
    test_logic()
    test_sprites()
    test_music()
    test_render(int(os.environ.get("FRAMES", 240)))
    print("\n" + "=" * 74)
    if FAILS:
        print("ПРОВАЛЫ (%d): %s" % (len(FAILS), FAILS))
        return 1
    print("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
