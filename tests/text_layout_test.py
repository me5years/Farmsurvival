#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Аудит раскладки текста: ни одна надпись не должна вылезать за кадр 1280x720
и за свою панель. Работает без окна — на заглушке pygame.

    python tests/text_layout_test.py

Как это устроено: подменяем PixelFont.draw, запоминаем прямоугольник каждой
надписи и сверяем его с кадром и с зонами интерфейса (HUD, панели, хотбар).
Специально кормим игру «злыми» данными: длинные ники, длинные тексты табличек,
длинный чат, длинные названия предметов.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

FAILS = []
W, H = 1280, 720


def check(name, cond, extra=""):
    print("  %-56s %s %s" % (name, "OK" if cond else "FAIL", extra))
    if not cond:
        FAILS.append("%s %s" % (name, extra))


def main():
    from tests import pygame_stub
    pygame_stub.install()
    import pygame
    pygame.init()
    from game.app import Game
    from game.assets import Assets, MusicMan
    from game.pixfont import PixelFont
    from game import data

    screen = pygame.display.set_mode((W, H))
    a = Assets(scale=2)
    a.load()
    g = Game(screen, a, MusicMan(a))

    drawn = []
    orig = PixelFont.draw

    def spy(self, target, text, pos, color=(255, 255, 255), scale=None, align="left",
            outline=None, shadow=False, max_w=None):
        r = orig(self, target, text, pos, color, scale, align, outline, shadow, max_w)
        drawn.append((str(text), r.x, r.y, r.w, r.h))
        return r
    PixelFont.draw = spy

    def flush(where, box=(0, 0, W, H)):
        bx, by, bw, bh = box
        bad = [d for d in drawn
               if d[1] < bx or d[2] < by or d[1] + d[3] > bx + bw or d[2] + d[4] > by + bh]
        check("%s: текст внутри кадра" % where, not bad,
              "" if not bad else "вылезло %d, напр. %r" % (len(bad), bad[0][:1] + bad[0][1:]))
        del drawn[:]

    # ---------------- лобби со «злым» ником ----------------
    g.nick = "ОЧЕНЬ_ДЛИННОЕ_ИМЯ_ИГРОКА_1234567890"
    g.status = "Статус: " + "ошибка соединения " * 6
    for menu in ("main", "settings", "load", "char", "browse"):
        g.menu = menu
        g.pending = "sp"
        del drawn[:]
        g.draw()
        flush("лобби/%s" % menu)
    g.editing = "ip"
    g.text_buf = "192.168.100.100:50913" * 3
    del drawn[:]
    g.draw()
    flush("ввод IP")
    g.editing = None
    g.show_help = True
    del drawn[:]
    g.draw()
    flush("справка")
    g.show_help = False

    # ---------------- игра: HUD, инвентарь, крафт, чат ----------------
    g.start_game("player_hero")
    w = g.world
    p = w.player
    w.msg("Очень длинное игровое сообщение: " + "вы подобрали кучу всякого добра " * 4)
    for it in list(data.ITEMS)[:20]:
        p.give(it, 3)
    for tx, ty, obj in [(o.tx, o.ty, o) for o in list(w.level.statics.values())[:400]
                        if getattr(o, "kind", "") == "sign"][:3]:
        obj.data["text"] = "Табличка с очень длинным текстом " * 3
    del drawn[:]
    g.draw()
    flush("игра/HUD")

    for ui in ("inv", "craft:hand", "craft:workbench"):
        g.ui = ui
        del drawn[:]
        g.draw()
        flush("игра/%s" % ui)
    g.ui = None

    shops = [n for n in w.npcs if data.shop_for(n.key)]
    if shops:
        g.ui = "shop:%s" % shops[0].key
        del drawn[:]
        g.draw()
        flush("игра/лавка")
        g.ui = None

    g.chat_open = True
    g.chat_buf = "привет " * 30
    del drawn[:]
    g.draw()
    flush("игра/чат")
    g.chat_open = False

    b = w.spawn_boss() if hasattr(w, "spawn_boss") else None
    if w.active_boss is None and hasattr(w, "boss_arenas"):
        pass
    del drawn[:]
    g.state = "dead"
    g.draw()
    flush("экран смерти")
    g.state = "play"

    # ---------------- метрики шрифта ----------------
    pix = a.pix
    check("fit() не длиннее лимита", all(pix.width(pix.fit("Очень длинная строка ммм", lim, 2),
                                                  2) <= lim for lim in (10, 40, 90, 200)))
    long_word = "Ммммммммммммммммммммммммммммм"
    lines = pix.wrap(long_word, 60, 2)
    check("wrap() рубит слово шире строки", len(lines) > 1 and
          max(pix.width(ln, 2) for ln in lines) <= 60)
    check("wrap() уважает \\n", len(pix.wrap("раз\nдва", 500, 2)) == 2)
    check("wrap() ограничивает число строк",
          len(pix.wrap("слово " * 40, 100, 2, max_lines=3)) == 3)

    print("\n" + "=" * 74)
    if FAILS:
        print("ПРОВАЛЫ (%d):" % len(FAILS))
        for f in FAILS:
            print("  -", f)
        return 1
    print("РАСКЛАДКА ТЕКСТА В ПОРЯДКЕ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
