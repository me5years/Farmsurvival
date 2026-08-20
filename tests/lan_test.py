#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверка кооператива по LAN без окна: хост + два клиента в одном процессе.

    python tests/lan_test.py
"""
import math
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

FAILS = []
DT = 1 / 60.0


def check(name, cond, extra=""):
    print("  %-54s %s %s" % (name, "OK" if cond else "FAIL", extra))
    if not cond:
        FAILS.append(name)


def main():
    from game import net
    from game.netgame import HostSession, ClientSession
    from game.world import World
    from game.worldgen import TILE

    print("=" * 74)
    print("FARM SURVIVAL — тест игры по локальной сети")
    print("=" * 74)

    print("\n[поднимаем хост]")
    world = World(seed=1234, player_kind="player_hero", multiplayer=True, player_name="Хост")
    host = HostSession(world, "Тестовая LAN-игра", port=51913)
    check("сервер слушает порт", host.port >= 51913, host.port)
    check("мир хоста готов", len(world.level.statics) > 1000 and len(world.mobs) > 30,
          "%d статиков, %d мобов" % (len(world.level.statics), len(world.mobs)))

    # ---- клиенты подключаются, пока хост крутит цикл ----
    clients, results = [], {}

    def join(idx, kind, name):
        cs = ClientSession()
        ok = cs.connect("127.0.0.1", host.port, name, kind, timeout=30)
        results[idx] = (ok, cs.error)
        if ok:
            clients.append(cs)

    threads = [threading.Thread(target=join, args=(0, "player_druid", "Гость1")),
               threading.Thread(target=join, args=(1, "player_farmhand", "Гость2"))]
    for t in threads:
        t.start()
    t_end = time.time() + 60
    while any(t.is_alive() for t in threads) and time.time() < t_end:
        world.update(DT, (0, 0))
        host.pump(DT)
        time.sleep(.004)
    for t in threads:
        t.join(5)
    check("оба клиента подключились", all(results.get(i, (False,))[0] for i in (0, 1)),
          str(results))
    if len(clients) < 2:
        print("нет клиентов — дальше смысла нет")
        return 1
    c1, c2 = clients[0], clients[1]

    def spin(seconds, move1=(0, 0), move2=(0, 0), act=None, face1="side"):
        n = int(seconds / DT)
        for i in range(n):
            world.update(DT, (0, 0))
            host.pump(DT)
            for cs, mv, fc in ((c1, move1, face1), (c2, move2, "side")):
                cs.send_input(DT, mv, False, fc, mv[0] < 0)
                cs.predict(DT, mv, False)
                cs.pump(DT)
            if act:
                act(i)
            time.sleep(.001)

    print("\n[синхронизация]")
    spin(1.0)
    check("хост видит 3 игроков", len(world.players) == 3,
          [p.name for p in world.players])
    check("клиент 1 видит 3 игроков", len(c1.world.players) == 3,
          [p.name for p in c1.world.players])
    check("клиент 2 знает свой pid", c2.pid > 0, c2.pid)
    check("мир клиента совпал по сиду", c1.world.seed == world.seed and
          len(c1.world.level.statics) > 1000, len(c1.world.level.statics))
    check("время суток синхронно", abs(c1.world.time - world.time) < 1.0,
          "%.2f vs %.2f" % (c1.world.time, world.time))
    check("мобы приехали клиенту", abs(len(c1.world.mobs) - len(world.mobs)) <= 2,
          "%d vs %d" % (len(c1.world.mobs), len(world.mobs)))

    # ---- движение ----
    print("\n[движение и предсказание]")
    p1_host = world.player_by_pid(c1.pid)
    x0, y0 = p1_host.x, p1_host.y
    spin(1.5, move1=(1, 0))
    check("клиент реально двигается на хосте", abs(p1_host.x - x0) > 40,
          "сдвиг %.0f px" % (p1_host.x - x0))
    d = math.hypot(c1.player.x - p1_host.x, c1.player.y - p1_host.y)
    check("своя позиция сходится с серверной", d < 12, "расхождение %.1f px" % d)
    ghost = c2.world.player_by_pid(c1.pid)
    d2 = math.hypot(ghost.x - p1_host.x, ghost.y - p1_host.y)
    check("второй клиент видит первого там же", d2 < 25, "расхождение %.1f px" % d2)
    check("виден хост у клиентов", c1.world.player_by_pid(0) is not None)

    # ---- чат ----
    print("\n[чат и сообщения]")
    c1.chat("привет, погнали фармить")
    spin(.6)
    txt = " ".join(m[0] for m in c2.world.messages)
    check("чат клиента дошёл до другого клиента", "погнали фармить" in txt, txt[-60:])
    check("чат дошёл до хоста", any("погнали" in m[0] for m in world.messages))

    # ---- добыча ресурсов клиентом (правка мира) ----
    print("\n[правки мира]")
    lv = world.level
    target = None
    for (tx, ty), st in lv.statics.items():
        if st.kind == "tree":
            target = st
            break
    p1_host.x, p1_host.y = target.x, target.y - 24
    c1.player.x, c1.player.y = target.x, target.y - 24
    p1_host.give("axe_wood", 1)
    p1_host.sel = [i for i, s in enumerate(p1_host.slots) if s[0] == "axe_wood"][0]
    spin(.3, face1="front")
    c1.act("sel", v=p1_host.sel)
    key = (target.tx, target.ty)
    for _ in range(40):
        c1.act("attack")
        spin(.25, face1="front")
        if key not in world.level.statics:
            break
    check("клиент срубил дерево на сервере", key not in world.level.statics)
    spin(.5, face1="front")
    check("дерево исчезло и у клиента", key not in c1.world.level.statics)
    check("дерево исчезло и у второго клиента", key not in c2.world.level.statics)
    check("правка попала в журнал мира", key in world.static_log.get(world.cur, {}))
    check("клиент получил дроп в инвентарь",
          p1_host.count("log") > 0 or len(world.drops) > 0,
          "log=%d" % p1_host.count("log"))
    spin(1.0)
    check("инвентарь клиента синхронен", c1.player.count("log") == p1_host.count("log"),
          "%d vs %d" % (c1.player.count("log"), p1_host.count("log")))

    # ---- крафт по сети ----
    print("\n[крафт по сети]")
    p1_host.give("log", 10)
    spin(.3)
    recs = world.recipes_for("hand")
    idx = [i for i, r in enumerate(recs) if r[0] == "plank"]
    check("рецепт досок найден", bool(idx))
    if idx:
        c1.act("craft", st="hand", i=idx[0])
        spin(.6)
        check("крафт по сети сработал", p1_host.count("plank") > 0, p1_host.count("plank"))
        check("результат виден клиенту", c1.player.count("plank") == p1_host.count("plank"))

    # ---- смерть и возрождение ----
    print("\n[смерть и возрождение в коопе]")
    p2_host = world.player_by_pid(c2.pid)
    p2_host.invuln = 0
    p2_host.hp = 0
    p2_host.alive = False
    spin(.5)
    check("хост не выкидывает game over в коопе", not world.game_over)
    check("клиент знает, что умер", not c2.player.alive)
    spin(9.0)
    check("игрок возродился сам", p2_host.alive and p2_host.hp > 1,
          "hp=%.0f" % p2_host.hp)
    check("клиент увидел возрождение", c2.player.alive)

    # ---- пещера всей компанией ----
    print("\n[переход в пещеру всей компанией]")
    world.enter_cave(0)
    spin(1.2)
    check("хост в пещере", world.cur == "cave0", world.cur)
    check("клиент 1 в той же пещере", c1.world.cur == "cave0", c1.world.cur)
    check("клиент 2 в той же пещере", c2.world.cur == "cave0", c2.world.cur)
    check("пещера у клиента сгенерирована так же",
          len(c1.world.level.statics) == len(world.level.statics),
          "%d vs %d" % (len(c1.world.level.statics), len(world.level.statics)))
    spin(1.0)
    check("мобы пещеры доехали", len(c1.world.mobs) > 5, len(c1.world.mobs))
    world.leave_cave()
    spin(1.0)
    check("вернулись на поверхность вместе",
          world.cur == "overworld" and c1.world.cur == "overworld" and c2.world.cur == "overworld")

    # ---- отключение ----
    print("\n[отключение]")
    c2.stop()
    spin(1.0)
    check("хост убрал вышедшего игрока", len(world.players) == 2,
          [p.name for p in world.players])
    check("клиент 1 тоже перестал его видеть", len(c1.world.players) == 2,
          [p.name for p in c1.world.players])
    host.stop()
    spin(.5)
    check("клиент понял, что хост закрылся", not c1.connected or c1.bye is not None,
          str(c1.bye))
    c1.stop()

    test_ui()

    print("\n" + "=" * 74)
    if FAILS:
        print("ПРОВАЛЫ (%d): %s" % (len(FAILS), FAILS))
        return 1
    print("ВСЕ СЕТЕВЫЕ ПРОВЕРКИ ПРОЙДЕНЫ")
    return 0



def test_ui():
    """Тот же кооп, но через настоящий игровой класс: лобби, кадры, чат, таблички."""
    from tests import pygame_stub
    pg = pygame_stub.install()
    import pygame
    from game.app import Game
    from game.assets import Assets, MusicMan

    print("\n[лобби и кадры с заглушкой pygame]")
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    assets = Assets(scale=2)
    assets.load()
    host_game = Game(screen, assets, MusicMan(assets))
    host_game.nick = "Хозяин"
    host_game.seed = 777
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    host_game.handle_events()
    check("хост: пункт «создать LAN-игру» открыл выбор персонажа",
          host_game.menu == "char" and host_game.pending == "host")
    host_game.draw()
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    host_game.handle_events()
    check("хост: сервер поднят прямо из лобби",
          host_game.mode == "host" and host_game.net is not None,
          "порт %s" % (host_game.net.port if host_game.net else "-"))
    if host_game.net is None:
        return
    port = host_game.net.port

    cli_game = Game(screen, assets, MusicMan(assets))
    cli_game.nick = "Гостюшка"
    cli_game.pending = "client"
    cli_game.pending_server = ("127.0.0.1", port)
    cli_game.menu = "char"
    res = {}

    def join():
        res["ok"] = cli_game.start_selected("player_druid")

    th = threading.Thread(target=join)
    th.start()
    t_end = time.time() + 60
    while th.is_alive() and time.time() < t_end:
        host_game.update(DT)
        host_game.draw()
        time.sleep(.004)
    th.join(5)
    check("клиент подключился из лобби", res.get("ok") and cli_game.mode == "client",
          cli_game.status)
    if not res.get("ok"):
        host_game.to_lobby()
        return

    def frames(n, keys=None):
        pygame.key.state = keys or {}
        for _ in range(n):
            host_game.update(DT)
            host_game.draw()
            cli_game.update(DT)
            cli_game.draw()
            time.sleep(.001)

    frames(90, {pygame.K_d: True})
    check("оба кадра рисуются без исключений", True)
    check("хост видит гостя", len(host_game.world.players) == 2,
          [p.name for p in host_game.world.players])
    check("гость видит хозяина", len(cli_game.world.players) == 2,
          [p.name for p in cli_game.world.players])
    check("гость шёл вправо и сдвинулся у хоста",
          host_game.world.player_by_pid(cli_game.net.pid).x > 0)

    # чат прямо из игры: T, текст, Enter
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_t, unicode="t"))
    cli_game.handle_events()
    check("чат открылся по T", cli_game.chat_open)
    cli_game.draw()
    for ch in "го рубить лес":
        pg.event.post(pygame.Event(pygame.KEYDOWN, key=ord(ch[0]), unicode=ch))
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    cli_game.handle_events()
    frames(30)
    check("сообщение из чата дошло до хоста",
          any("рубить лес" in m[0] for m in host_game.world.messages),
          " | ".join(m[0] for m in host_game.world.messages[-2:]))

    # действия гостя уходят на сервер
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_TAB))
    cli_game.handle_events()
    frames(20)
    check("инвентарь гостя открывается и рисуется", cli_game.ui == "inv")
    pg.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_TAB))
    cli_game.handle_events()

    # пауза у хоста не останавливает сетевой мир
    t0 = host_game.world.time
    host_game.state = "pause"
    frames(30)
    check("на паузе сетевой мир продолжает жить", host_game.world.time > t0,
          "%.1f -> %.1f" % (t0, host_game.world.time))
    host_game.state = "play"

    cli_game.to_lobby()
    for _ in range(20):
        host_game.update(DT)
        host_game.draw()
    check("гость вышел в лобби", cli_game.state == "lobby" and cli_game.net is None)
    check("хост увидел, что гость ушёл", len(host_game.world.players) == 1,
          [p.name for p in host_game.world.players])
    host_game.to_lobby()
    check("хост закрыл сервер", host_game.net is None)


if __name__ == "__main__":
    sys.exit(main())
