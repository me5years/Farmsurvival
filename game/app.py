# -*- coding: utf-8 -*-
"""Слой pygame: лобби со спящими слизнями, настройки, игровой цикл, отрисовка,
HUD на сердцах, инвентарь, крафт, магазины, таблички, превью установки, музыка.

Вся картинка рисуется в виртуальный кадр 1280x720 и растягивается на окно —
поэтому есть полноэкранный режим, и текст больше не уезжает за край экрана.
"""
import math
import os
import random
import sys
import time

import pygame

from game import data, net, save as savemod, ui as uikit
from game.assets import Assets, MusicMan
from game.netgame import ClientSession, HostSession
from game.world import World, CYCLE, DAY_LEN, DUSK_LEN
from game.worldgen import TILE

SCALE = 2                      # 1 пиксель арта = 2 пикселя экрана
TS = TILE * SCALE              # размер тайла на экране
W, H = 1280, 720               # виртуальный кадр (растягивается на окно/фуллскрин)
FPS = 60
CHUNK = 8                      # тайлов в кэш-чанке пола

C_BG = (18, 16, 26)
C_PANEL = (32, 29, 44)
C_PANEL2 = (44, 40, 60)
C_TEXT = (232, 230, 240)
C_DIM = (150, 148, 165)
C_GOLD = (232, 177, 58)
C_HP = (212, 59, 79)
C_HUNGER = (201, 118, 47)
C_SANITY = (168, 107, 255)
C_MANA = (60, 107, 224)
C_STAM = (224, 192, 79)
C_NET = (108, 201, 224)
C_OUT = (14, 13, 22)

K_BACKSPACE = getattr(pygame, "K_BACKSPACE", 8)

MENU_ITEMS = [("Одиночная игра", "sp"),
              ("Загрузить мир", "load"),
              ("Игра по сети (LAN) — создать", "host"),
              ("Подключиться к игре по LAN", "join"),
              ("Настройки", "settings"),
              ("Сменить имя", "nick"),
              ("Помощь", "help"),
              ("Выход", "quit")]

SETTINGS_ROWS = ["fullscreen", "music", "difficulty", "world_size", "show_fps", "back"]

# позы рук — совпадают с генератором спрайтов (engine/art_ui.hand_anchor)
_WALK = ((0, 0, 0, 0, 0), (-1, 1, 2, 0, -1), (0, 0, 0, 0, 0), (2, 0, -1, 1, -1))
_WALK_SIDE = ((0, 0, 0, 0, 0), (-2, 1, 3, 0, -1), (0, 0, 0, 0, 0), (3, 0, -2, 1, -1))
_IDLE = ((0, 0, 0, 0, 0), (0, 0, 0, 0, -1))


def hand_anchor(dirn, anim, frame):
    """Точка кисти внутри спрайта 32x32 — чтобы предмет лежал в руке, а не в воздухе."""
    if anim == "walk":
        tbl = _WALK_SIDE if dirn == "side" else _WALK
        lx, _lsh, _rx, _rsh, bob = tbl[frame % len(tbl)]
    elif anim == "attack":
        lx, _lsh, _rx, _rsh, bob = (1, 0, -1, 0, -1) if frame else (0, 0, 0, 0, 0)
    else:
        lx, _lsh, _rx, _rsh, bob = _IDLE[frame % len(_IDLE)]
    swing = -lx
    if dirn == "side":
        return ((18 if anim != "attack" else 19) + 3, 22 + bob + swing)
    if dirn == "front":
        return (23, 21 + bob - swing)
    return (9, 21 + bob + swing)


def default_nick():
    for key in ("USER", "USERNAME", "LOGNAME"):
        v = os.environ.get(key)
        if v:
            return v[:16]
    return "Фермер"


class Game(object):
    def __init__(self, screen, assets, music, settings=None):
        self.screen = screen
        self.canvas = pygame.Surface((W, H))
        self.a = assets
        self.pix = assets.pix
        self.mus = music
        self.cfg = settings or uikit.Settings()
        self.clock = pygame.time.Clock()
        self.state = "lobby"          # lobby | play | pause | dead
        self.ui = None                # None | inv | craft:<st> | shop:<npc>
        self.world = None
        self.sel_char = 0
        self.sel_recipe = 0
        self.sel_shop = 0
        self.shop_side = 0            # 0 — покупка, 1 — продажа
        self.sel_slot_save = 1
        self.recipe_scroll = 0
        self.seed = random.randrange(1, 99999)
        self.light_cache = {}
        self.chunks = {}
        self.dark = pygame.Surface((W, H), pygame.SRCALPHA)
        self.running = True
        self.show_help = False
        self.frames = 0
        self.fps = 0.0
        self.autosave_t = 0.0
        self.save_slot = 1
        # ---- сеть ----
        self.mode = "sp"              # sp | host | client
        self.net = None
        self.menu = "main"            # main | char | browse | settings | load
        self.menu_sel = 0
        self.srv_sel = 0
        self.set_sel = 0
        self.pending = "sp"
        self.pending_server = None
        self.pending_load = None
        self.nick = self.cfg.get("nick") or default_nick()
        self.editing = None           # None | nick | ip | sign
        self.sign_target = None
        self.text_buf = ""
        self.status = ""
        self.disc = net.Discovery()
        self.chat_open = False
        self.chat_buf = ""
        self.mus.set_volume(self.cfg["music"])
        self.mus.play("lobby")
        self.apply_video()

    # ============================================================ экран
    def apply_video(self):
        flags = pygame.FULLSCREEN if self.cfg["fullscreen"] else 0
        try:
            if self.cfg["fullscreen"]:
                info = pygame.display.Info()
                self.screen = pygame.display.set_mode((info.current_w, info.current_h), flags)
            else:
                self.screen = pygame.display.set_mode((W, H))
        except Exception:
            self.screen = pygame.display.set_mode((W, H))
        self.dest = self.fit_rect()

    def fit_rect(self):
        sw, sh = self.screen.get_size()
        k = min(sw / float(W), sh / float(H))
        w, h = int(W * k), int(H * k)
        return pygame.Rect((sw - w) // 2, (sh - h) // 2, w, h)

    def to_canvas(self, pos):
        d = self.dest
        if d.w <= 0 or d.h <= 0:
            return pos
        x = (pos[0] - d.x) * W / float(d.w)
        y = (pos[1] - d.y) * H / float(d.h)
        return (int(x), int(y))

    def present(self):
        if self.screen.get_size() == (W, H):
            self.screen.blit(self.canvas, (0, 0))
        else:
            self.screen.fill((0, 0, 0))
            self.screen.blit(pygame.transform.scale(self.canvas, (self.dest.w, self.dest.h)),
                             self.dest.topleft)
        pygame.display.flip()

    def toggle_fullscreen(self):
        self.cfg["fullscreen"] = not self.cfg["fullscreen"]
        self.cfg.save()
        self.apply_video()

    # ============================================================ текст
    def text(self, s, pos, col=C_TEXT, scale=2, align="left", outline=None, shadow=True,
             max_w=None):
        """Рисует строку. max_w — жёсткий предел по ширине: лишнее обрезается
        с многоточием, так что текст не вылезает из панели."""
        return self.pix.draw(self.canvas, s, pos, col, scale, align, outline, shadow, max_w)

    def text_block(self, s, rect, col=C_TEXT, scale=2, align="left", outline=None,
                   shadow=True, line_h=None):
        """Текст с переносом внутри прямоугольника: и по ширине, и по высоте."""
        rect = pygame.Rect(rect)
        lh = line_h or (self.pix.height(scale) + 6)
        room = max(1, rect.h // lh)
        lines = self.pix.wrap(s, rect.w, scale, max_lines=room)
        x = rect.x if align == "left" else (rect.centerx if align == "center" else rect.right)
        for i, ln in enumerate(lines):
            self.text(ln, (x, rect.y + i * lh), col, scale, align, outline, shadow, rect.w)
        return len(lines) * lh

    # ============================================================ вход
    def run(self, max_frames=None):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            dt = min(dt, .05)
            self.fps = self.fps * .9 + (1.0 / max(1e-3, dt)) * .1
            self.handle_events()
            if self.state == "play" or (self.mode != "sp" and self.state == "pause"):
                self.update(dt)
            self.draw()
            self.present()
            self.frames += 1
            if max_frames and self.frames >= max_frames:
                break

    def handle_events(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.quit_game()
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_F11 or (e.key == pygame.K_RETURN and
                                             (getattr(e, "mod", 0) & pygame.KMOD_ALT)):
                    self.toggle_fullscreen()
                    continue
                self.on_key(e)
            elif e.type == pygame.MOUSEBUTTONDOWN:
                self.on_click(e)

    def quit_game(self):
        if self.world is not None and self.mode in ("sp", "host"):
            try:
                savemod.save_world(self.world, self.save_slot, self.nick)
            except Exception:
                pass
        self.cfg["nick"] = self.nick
        self.cfg.save()
        self.running = False

    # ------------------------------------------------------------ клавиши
    def on_key(self, e):
        k = e.key
        if self.show_help:
            if k in (pygame.K_ESCAPE, pygame.K_h):
                self.show_help = False
            return
        if self.state == "lobby":
            self.on_key_lobby(e)
            return
        if self.editing:
            self.on_key_text(e)
            return
        if self.chat_open:
            self.on_key_chat(e)
            return
        if k == pygame.K_ESCAPE:
            if self.ui:
                self.ui = None
            elif self.state == "play":
                self.state = "pause"
            elif self.state == "pause":
                self.state = "play"
            return
        if self.state == "pause":
            if k == pygame.K_q:
                self.to_lobby()
            elif k == pygame.K_F5 and self.mode in ("sp", "host"):
                self.do_save()
            elif k in (pygame.K_RETURN, pygame.K_SPACE):
                self.state = "play"
            return
        if self.state == "dead":
            if k == pygame.K_r and self.mode == "sp":
                self.start_game(self.world.player.kind)
            elif k == pygame.K_q:
                self.to_lobby()
            return
        w = self.world
        p = w.player
        if self.ui and self.ui.startswith("shop"):
            self.on_key_shop(k)
            return
        if k in (pygame.K_TAB, pygame.K_i):
            self.ui = None if self.ui == "inv" else "inv"
        elif k == pygame.K_c:
            self.ui = None if (self.ui or "").startswith("craft") else "craft:hand"
            self.sel_recipe = 0
        elif k == pygame.K_t and self.mode != "sp":
            self.chat_open = True
            self.chat_buf = ""
        elif k == pygame.K_e and not self.ui:
            self.act_interact()
        elif k == pygame.K_f and not self.ui:
            self.act_use()
        elif k == pygame.K_r and not self.ui:
            p.orient = (getattr(p, "orient", 0) + 1) % 2
            if self.mode == "client":
                self.net.set_orient(p.orient)
        elif k == pygame.K_F5 and self.mode in ("sp", "host"):
            self.do_save()
        elif k == pygame.K_q and not self.ui:
            self.act_drop(stack=bool(getattr(e, "mod", 0) & pygame.KMOD_SHIFT))
        elif k in (pygame.K_SPACE,) and not self.ui:
            self.act_attack()
        elif pygame.K_1 <= k <= pygame.K_9 and not self.ui:
            self.act_sel(k - pygame.K_1)
        elif k == pygame.K_0 and not self.ui:
            self.act_sel(9)
        elif k == pygame.K_m:
            self.mus.toggle()
            self.cfg["music"] = self.mus.volume
        elif k == pygame.K_h:
            self.show_help = not self.show_help
        elif self.ui and self.ui.startswith("craft"):
            recs = self.cur_recipes()
            if k == pygame.K_DOWN:
                self.sel_recipe = min(len(recs) - 1, self.sel_recipe + 1)
            elif k == pygame.K_UP:
                self.sel_recipe = max(0, self.sel_recipe - 1)
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER) and recs:
                self.act_craft(self.sel_recipe)

    def on_key_shop(self, k):
        npc_key = self.ui.split(":", 1)[1]
        buy, sell = self.world.shop_lines(npc_key)
        rows = buy if self.shop_side == 0 else sell
        if k == pygame.K_ESCAPE:
            self.ui = None
        elif k in (pygame.K_TAB, pygame.K_LEFT, pygame.K_RIGHT):
            self.shop_side = 1 - self.shop_side
            self.sel_shop = 0
        elif k == pygame.K_DOWN:
            self.sel_shop = min(max(0, len(rows) - 1), self.sel_shop + 1)
        elif k == pygame.K_UP:
            self.sel_shop = max(0, self.sel_shop - 1)
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) and rows:
            item = rows[min(self.sel_shop, len(rows) - 1)][0]
            self.act_trade(npc_key, item, self.shop_side == 0)

    def on_click(self, e):
        if self.show_help or self.chat_open or self.editing:
            return
        pos = self.to_canvas(e.pos)
        if self.state == "lobby":
            self.on_click_lobby(pos, e)
            return
        if self.state != "play":
            return
        w = self.world
        if self.ui and e.button != 1:
            return
        if e.button == 1:
            if self.ui and self.ui.startswith("shop"):
                npc_key = self.ui.split(":", 1)[1]
                buy, sell = self.world.shop_lines(npc_key)
                for side, rows, x0 in ((0, buy, W // 2 - 300), (1, sell, W // 2 + 20)):
                    for i in range(len(rows)):
                        r = pygame.Rect(x0, 200 + i * 30, 280, 26)
                        if r.collidepoint(pos):
                            self.shop_side, self.sel_shop = side, i
                            self.act_trade(npc_key, rows[i][0], side == 0)
                            return
                return
            if self.ui and self.ui.startswith("craft"):
                recs = self.cur_recipes()
                idx = (pos[1] - 150) // 26 + self.recipe_scroll
                if 0 <= idx < len(recs) and pos[0] > W - 460:
                    self.sel_recipe = idx
                    self.act_craft(idx)
                return
            if self.ui == "inv":
                idx = self.slot_at(pos)
                if idx is not None:
                    self.act_sel(idx)
                return
            self.act_attack()
        elif e.button == 3:
            self.act_use()
        elif e.button == 4:
            self.act_sel((w.player.sel - 1) % 10)
        elif e.button == 5:
            self.act_sel((w.player.sel + 1) % 10)

    def on_click_lobby(self, pos, e):
        if self.editing:
            return
        if self.menu == "main":
            for i, btn in enumerate(self.menu_buttons()):
                if btn.hit(pos):
                    self.menu_sel = i
                    self.menu_action(MENU_ITEMS[i][1])
                    return
        elif self.menu == "char":
            names = list(data.PLAYERS.keys())
            for i in range(len(names)):
                if pygame.Rect(W // 2 - 316, 165 + i * 92, 632, 84).collidepoint(pos):
                    self.sel_char = i
                    self.start_selected(names[i])
                    return
        elif self.menu == "load":
            for i in range(1, savemod.SLOTS + 1):
                if pygame.Rect(W // 2 - 300, 150 + (i - 1) * 62, 600, 56).collidepoint(pos):
                    self.sel_slot_save = i
                    self.load_slot(i)
                    return

    # ============================================================ лобби
    def on_key_lobby(self, e):
        k = e.key
        if self.editing:
            self.on_key_text(e)
            return
        if self.menu == "main":
            self.on_key_menu_main(k)
        elif self.menu == "browse":
            self.on_key_menu_browse(k)
        elif self.menu == "settings":
            self.on_key_settings(k)
        elif self.menu == "load":
            self.on_key_load(k)
        else:
            self.on_key_menu_char(k)

    def menu_action(self, action):
        self.status = ""
        if action in ("sp", "host"):
            self.pending = action
            self.pending_load = None
            self.menu = "char"
        elif action == "load":
            self.menu = "load"
        elif action == "join":
            self.pending = "client"
            self.menu = "browse"
            self.disc.refresh()
        elif action == "settings":
            self.menu = "settings"
            self.set_sel = 0
        elif action == "nick":
            self.editing = "nick"
            self.text_buf = self.nick
        elif action == "help":
            self.show_help = not self.show_help
        elif action == "quit":
            self.quit_game()

    def on_key_menu_main(self, k):
        if k in (pygame.K_DOWN, pygame.K_s):
            self.menu_sel = (self.menu_sel + 1) % len(MENU_ITEMS)
        elif k in (pygame.K_UP, pygame.K_w):
            self.menu_sel = (self.menu_sel - 1) % len(MENU_ITEMS)
        elif k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.menu_action(MENU_ITEMS[self.menu_sel][1])
        elif k == pygame.K_h:
            self.show_help = not self.show_help
        elif k == pygame.K_m:
            self.mus.toggle()
        elif k == pygame.K_ESCAPE:
            if self.show_help:
                self.show_help = False
            else:
                self.quit_game()

    def on_key_settings(self, k):
        row = SETTINGS_ROWS[self.set_sel]
        if k in (pygame.K_DOWN, pygame.K_s):
            self.set_sel = (self.set_sel + 1) % len(SETTINGS_ROWS)
        elif k in (pygame.K_UP, pygame.K_w):
            self.set_sel = (self.set_sel - 1) % len(SETTINGS_ROWS)
        elif k == pygame.K_ESCAPE or (row == "back" and k in (pygame.K_RETURN, pygame.K_KP_ENTER)):
            self.cfg.save()
            self.menu = "main"
        elif k in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d,
                   pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            plus = k not in (pygame.K_LEFT, pygame.K_a)
            if row == "fullscreen":
                self.toggle_fullscreen()
            elif row == "music":
                v = self.cfg["music"] + (.1 if plus else -.1)
                self.cfg["music"] = max(0.0, min(1.0, round(v, 2)))
                self.mus.set_volume(self.cfg["music"])
            elif row in ("difficulty", "world_size"):
                self.cfg.cycle(row)
            elif row == "show_fps":
                self.cfg["show_fps"] = not self.cfg["show_fps"]
            self.cfg.save()

    def on_key_load(self, k):
        if k in (pygame.K_DOWN, pygame.K_s):
            self.sel_slot_save = min(savemod.SLOTS, self.sel_slot_save + 1)
        elif k in (pygame.K_UP, pygame.K_w):
            self.sel_slot_save = max(1, self.sel_slot_save - 1)
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.load_slot(self.sel_slot_save)
        elif k == pygame.K_ESCAPE:
            self.menu = "main"

    def on_key_menu_browse(self, k):
        found = self.disc.results
        if k in (pygame.K_DOWN, pygame.K_s) and found:
            self.srv_sel = (self.srv_sel + 1) % len(found)
        elif k in (pygame.K_UP, pygame.K_w) and found:
            self.srv_sel = (self.srv_sel - 1) % len(found)
        elif k == pygame.K_r:
            self.disc.refresh()
        elif k == pygame.K_i:
            self.editing = "ip"
            self.text_buf = ""
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER) and found:
            srv = found[min(self.srv_sel, len(found) - 1)]
            self.pending_server = (srv["host"], srv["port"])
            self.pending = "client"
            self.menu = "char"
        elif k == pygame.K_ESCAPE:
            self.menu = "main"

    def on_key_menu_char(self, k):
        names = list(data.PLAYERS.keys())
        if k in (pygame.K_DOWN, pygame.K_s):
            self.sel_char = (self.sel_char + 1) % len(names)
        elif k in (pygame.K_UP, pygame.K_w):
            self.sel_char = (self.sel_char - 1) % len(names)
        elif k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.start_selected(names[self.sel_char])
        elif k == pygame.K_r and self.pending != "client":
            self.seed = random.randrange(1, 99999)
        elif k == pygame.K_h:
            self.show_help = not self.show_help
        elif k == pygame.K_ESCAPE:
            self.menu = "browse" if self.pending == "client" else "main"

    def on_key_text(self, e):
        k = e.key
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            val = self.text_buf.strip()
            if self.editing == "nick":
                self.nick = (val or default_nick())[:16]
                self.cfg["nick"] = self.nick
                self.cfg.save()
            elif self.editing == "ip" and val:
                host, _, port = val.partition(":")
                try:
                    port = int(port) if port else net.DEFAULT_PORT
                except ValueError:
                    port = net.DEFAULT_PORT
                self.pending_server = (host.strip(), port)
                self.pending = "client"
                self.menu = "char"
            elif self.editing == "sign" and self.sign_target:
                tx, ty = self.sign_target
                if self.mode == "client":
                    self.net.set_sign(tx, ty, val)
                else:
                    self.world.set_sign_text(tx, ty, val, self.world.player)
            self.editing = None
            self.text_buf = ""
            self.ui = None
        elif k == pygame.K_ESCAPE:
            self.editing = None
            self.text_buf = ""
            self.ui = None
        elif k == K_BACKSPACE:
            self.text_buf = self.text_buf[:-1]
        else:
            ch = getattr(e, "unicode", "")
            if ch and ch.isprintable() and len(self.text_buf) < 40:
                self.text_buf += ch

    def on_key_chat(self, e):
        k = e.key
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            text = self.chat_buf.strip()
            if text:
                if self.mode == "client":
                    self.net.chat(text)
                else:
                    self.world.msg("%s: %s" % (self.nick, text))
            self.chat_open = False
            self.chat_buf = ""
        elif k == pygame.K_ESCAPE:
            self.chat_open = False
            self.chat_buf = ""
        elif k == K_BACKSPACE:
            self.chat_buf = self.chat_buf[:-1]
        else:
            ch = getattr(e, "unicode", "")
            if ch and ch.isprintable() and len(self.chat_buf) < 100:
                self.chat_buf += ch

    # ============================================================ действия
    def act_attack(self):
        if self.mode == "client":
            self.net.act("attack")
        else:
            self.world.player_attack()

    def act_use(self):
        if self.mode == "client":
            self.net.act("use")
        else:
            self.world.use_held()

    def act_interact(self):
        if self.mode == "client":
            self.net.act("interact")
            return
        res = self.world.interact()
        if res and res[0] == "ui":
            self.open_ui(res[1])

    def open_ui(self, what):
        if what.startswith("sign:"):
            tx, ty = what.split(":", 1)[1].split(",")
            self.sign_target = (int(tx), int(ty))
            st = self.world.level.statics.get(self.sign_target)
            self.editing = "sign"
            self.text_buf = (st.data.get("text", "") if st else "")
            self.ui = "sign"
            return
        self.ui = what
        self.sel_recipe = 0
        self.sel_shop = 0
        self.shop_side = 0

    def act_trade(self, npc_key, item, buying):
        if self.mode == "client":
            (self.net.buy if buying else self.net.sell)(npc_key, item)
        else:
            (self.world.buy if buying else self.world.sell)(npc_key, item)

    def act_drop(self, stack=False):
        n = 99 if stack else 1
        if self.mode == "client":
            self.net.act("drop", n=n)
            return
        p = self.world.player
        self.world.drop_item(p, p.held, n if not stack else p.count(p.held or ""))

    def act_sel(self, idx):
        idx = max(0, min(19, int(idx)))
        self.world.player.sel = idx
        if self.mode == "client":
            self.net.act("sel", v=idx)

    def act_craft(self, idx):
        recs = self.cur_recipes()
        if not (0 <= idx < len(recs)):
            return
        if self.mode == "client":
            station = (self.ui or "craft:hand").split(":", 1)[1]
            self.net.act("craft", st=station, i=idx)
        else:
            self.world.craft(recs[idx])

    def slot_at(self, pos):
        x0, y0 = W // 2 - 5 * 46, H // 2 - 60
        for i in range(20):
            r, c = divmod(i, 10)
            if pygame.Rect(x0 + c * 46, y0 + r * 46, 42, 42).collidepoint(pos):
                return i
        return None

    # ============================================================ запуск/выход
    def do_save(self):
        try:
            savemod.save_world(self.world, self.save_slot, self.nick)
            self.world.msg("Мир сохранён в слот %d (F5)" % self.save_slot)
        except Exception as ex:
            self.world.msg("Не удалось сохранить: %s" % ex)

    def load_slot(self, slot):
        info = savemod.slot_info(slot)
        if not info:
            self.status = "Слот %d пуст" % slot
            return False
        d = savemod.load_dict(slot)
        self.loading("Загружаю мир из слота %d..." % slot)
        self.stop_net()
        self.mode = "sp"
        self.save_slot = slot
        self.world = World(d.get("seed", 1), (d.get("player") or {}).get("kind", "player_hero"),
                           player_name=d.get("nick", self.nick), size=d.get("size"),
                           difficulty=d.get("difficulty", self.cfg["difficulty"]))
        savemod.apply_to_world(self.world, d)
        self.chunks.clear()
        self.state = "play"
        self.ui = None
        self.mus.play(self.world.desired_music())
        return True

    def start_game(self, kind):
        self.stop_net()
        self.mode = "sp"
        self.world = World(self.seed, kind, player_name=self.nick,
                           size=self.cfg.world_tiles, difficulty=self.cfg["difficulty"])
        self.chunks.clear()
        self.state = "play"
        self.ui = None
        self.mus.play(self.world.desired_music())

    def start_host(self, kind):
        self.stop_net()
        self.loading("Создаю мир и поднимаю сервер...")
        world = World(self.seed, kind, multiplayer=True, player_name=self.nick,
                      size=self.cfg.world_tiles, difficulty=self.cfg["difficulty"])
        try:
            self.net = HostSession(world, "%s — FARM SURVIVAL" % self.nick)
        except Exception as e:
            self.status = "Не удалось открыть порт: %s" % e
            self.menu = "main"
            return False
        self.mode = "host"
        self.world = world
        self.chunks.clear()
        self.state = "play"
        self.ui = None
        self.mus.play(world.desired_music())
        world.msg("LAN-сервер запущен: %s:%d — зовите друзей!"
                  % (net.local_ip(), self.net.port))
        return True

    def start_client(self, kind):
        if not self.pending_server:
            self.status = "Не выбран сервер"
            return False
        host, port = self.pending_server
        self.stop_net()
        self.loading("Подключаюсь к %s:%s..." % (host, port))
        cs = ClientSession()
        ok = cs.connect(host, port, self.nick, kind, progress=self.loading)
        if not ok:
            self.status = cs.error or "Не удалось подключиться"
            self.menu = "browse"
            return False
        self.net = cs
        self.mode = "client"
        self.world = cs.world
        self.chunks.clear()
        self.state = "play"
        self.ui = None
        self.mus.play(self.world.desired_music())
        self.world.msg("Ты в игре у %s. T — чат." % host)
        return True

    def start_selected(self, kind):
        if self.pending == "host":
            return self.start_host(kind)
        if self.pending == "client":
            return self.start_client(kind)
        self.start_game(kind)
        return True

    def stop_net(self):
        if self.net is not None:
            try:
                self.net.stop()
            except Exception:
                pass
        self.net = None

    def loading(self, text):
        c = self.canvas
        c.fill((14, 13, 22))
        logo = self.a.get("ui/logo_farm")
        if logo:
            c.blit(logo, (W // 2 - logo.get_width() // 2, H // 2 - 120))
        self.text(text, (W // 2, H // 2), C_TEXT, 2, "center")
        self.present()
        pygame.event.pump()

    def to_lobby(self):
        if self.world is not None and self.mode in ("sp", "host"):
            try:
                savemod.save_world(self.world, self.save_slot, self.nick)
            except Exception:
                pass
        self.stop_net()
        self.mode = "sp"
        self.state = "lobby"
        self.world = None
        self.chat_open = False
        self.menu = "main"
        self.chunks.clear()
        self.seed = random.randrange(1, 99999)
        self.mus.play("lobby")

    # ============================================================ апдейт
    def update(self, dt):
        w = self.world
        keys = pygame.key.get_pressed()
        active = (self.state == "play" and not self.ui and not self.chat_open
                  and not self.editing and not self.show_help)
        mx = (1 if keys[pygame.K_d] or keys[pygame.K_RIGHT] else 0) - \
             (1 if keys[pygame.K_a] or keys[pygame.K_LEFT] else 0)
        my = (1 if keys[pygame.K_s] or keys[pygame.K_DOWN] else 0) - \
             (1 if keys[pygame.K_w] or keys[pygame.K_UP] else 0)
        if not active:
            mx = my = 0
        sprint = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
        if self.mode == "client":
            cs = self.net
            cs.predict(dt, (mx, my), sprint)
            cs.send_input(dt, (mx, my), sprint, w.player.dirn, w.player.flip)
            cs.pump(dt)
            if cs.ui_request:
                self.open_ui(cs.ui_request)
                cs.ui_request = None
            if pygame.mouse.get_pressed()[0] and active:
                self.act_attack()
            if not cs.connected:
                self.status = cs.bye or "Связь с хостом потеряна"
                self.to_lobby()
                return
        else:
            w.update(dt, (mx, my), sprint)
            if pygame.mouse.get_pressed()[0] and active:
                w.player_attack()
            if self.mode == "host":
                self.net.pump(dt)
            self.autosave_t += dt
            if self.autosave_t > 120.0:
                self.autosave_t = 0.0
                try:
                    savemod.save_world(w, self.save_slot, self.nick)
                    w.msg("Автосохранение (слот %d)" % self.save_slot)
                except Exception:
                    pass
        self.mus.play(w.music)
        if w.game_over and self.mode == "sp":
            self.state = "dead"

    # ============================================================ отрисовка
    def cam(self):
        w = self.world
        p = w.player
        sx = sy = 0
        if w.screen_shake > 0:
            sx = random.uniform(-1, 1) * 6 * w.screen_shake
            sy = random.uniform(-1, 1) * 6 * w.screen_shake
        return (p.x * SCALE - W / 2 + sx, p.y * SCALE - H / 2 + sy)

    def draw(self):
        if self.state == "lobby":
            self.draw_lobby()
        else:
            self.draw_world()
            self.draw_hud()
            if self.ui == "inv":
                self.draw_inventory()
            elif self.ui and self.ui.startswith("craft"):
                self.draw_craft()
            elif self.ui and self.ui.startswith("shop"):
                self.draw_shop()
            if self.editing == "sign":
                self.draw_text_prompt("Что напишем на табличке?")
            if self.chat_open:
                self.draw_chat_input()
            if self.state == "pause":
                self.overlay_text("ПАУЗА", ("Мир по сети живёт дальше!   " if self.mode != "sp"
                                            else "") +
                                  "ENTER — продолжить   F5 — сохранить   Q — в лобби")
            elif self.mode != "sp" and not self.world.player.alive:
                self.overlay_text("ТЫ ПОГИБ",
                                  "Возрождение в деревне через %.0f с"
                                  % max(0.0, self.world.player.dead_t))
            elif self.state == "dead":
                p = self.world.player
                self.overlay_text("ТЫ ПОГИБ",
                                  "ДЕНЬ %d · УРОВЕНЬ %d · МОБОВ %d · БОССОВ %d   R — ЗАНОВО   "
                                  "Q — В ЛОББИ" % (self.world.day, p.level, p.stats["mobs"],
                                                   p.stats["bosses"]))
            if self.show_help:
                self.draw_help()
        if self.cfg["show_fps"]:
            self.text("FPS %d" % int(self.fps), (W - 12, 6), C_NET, 2, "right")

    # ------------------------------------------------------------ лобби
    def menu_buttons(self):
        out = []
        for i, (label, _a) in enumerate(MENU_ITEMS):
            out.append(uikit.Button((W // 2 - 230, 168 + i * 46, 460, 38), label))
        return out

    def draw_lobby(self):
        self.draw_lobby_bg()
        if self.menu == "main":
            self.draw_menu_main()
        elif self.menu == "browse":
            self.draw_menu_browse()
        elif self.menu == "settings":
            self.draw_settings()
        elif self.menu == "load":
            self.draw_load()
        else:
            self.draw_menu_char()
        if self.editing in ("nick", "ip"):
            self.draw_text_prompt("Твоё имя в игре" if self.editing == "nick"
                                  else "IP хоста (например 192.168.1.42)")
        if self.status:
            self.text(self.status, (W // 2, H - 34), (255, 150, 150), 2, "center",
                      max_w=W - 60)
        if self.show_help:
            self.draw_help()

    def draw_lobby_bg(self):
        c = self.canvas
        a = self.a
        t = pygame.time.get_ticks() / 1000.0
        # ---- ночное небо с градиентом и звёздами ----
        for y in range(0, H, 4):
            k = y / float(H)
            col = (int(14 + 26 * k), int(13 + 22 * k), int(38 + 26 * k))
            pygame.draw.rect(c, col, (0, y, W, 4))
        rnd = random.Random(4242)
        for _ in range(90):
            sx, sy = rnd.randrange(W), rnd.randrange(H // 2)
            b = 140 + int(90 * math.sin(t * 1.6 + sx))
            pygame.draw.rect(c, (b, b, min(255, b + 30)), (sx, sy, 2, 2))
        mo = a.get("ui/menu_moon")
        if mo:
            c.blit(mo, (W - 150, 60))
        for i, key in enumerate(("ui/menu_cloud_0", "ui/menu_cloud_1", "ui/menu_cloud_2")):
            img = a.get(key)
            if img:
                x = int((t * (8 + i * 5) + i * 420) % (W + 200)) - 100
                c.blit(img, (x, 70 + i * 46))
        far = a.get("ui/menu_hill_far")
        near = a.get("ui/menu_hill_near")
        if far:
            for x in range(0, W + far.get_width(), far.get_width()):
                c.blit(far, (x, H - 250))
        if near:
            for x in range(0, W + near.get_width(), near.get_width()):
                c.blit(near, (x, H - 190))
        # ---- земля ----
        gt = a.get("tiles/tile_grass")
        if gt:
            for y in range(H - 130, H, TS):
                for x in range(0, W, TS):
                    c.blit(gt, (x, y))
        # ---- деревья, забор, фонарь ----
        for i, key in enumerate(("flora/tree_oak", "flora/tree_pine", "flora/tree_jungle",
                                 "flora/tree_pine_snow", "flora/tree_cactus", "flora/tree_swamp")):
            img = a.get(key)
            if img:
                c.blit(img, (30 + i * 215, H - 130 - img.get_height() +
                             int(math.sin(t + i) * 3)))
        fence = a.get("buildings/fence_h")
        if fence:
            for x in range(0, W, fence.get_width()):
                c.blit(fence, (x, H - 96))
        lamp = a.get("ui/menu_lantern")
        if lamp:
            c.blit(lamp, (W - 210, H - 190))
        # ---- спящие слизни ----
        for i, (key, x, y) in enumerate((("green", 250, H - 70), ("blue", 470, H - 58),
                                         ("pink", 900, H - 66), ("green", 1090, H - 54))):
            fr = int(t * 1.3 + i) % 2
            img = a.get("ui/slime_sleep_%s_%d" % (key, fr))
            if img:
                c.blit(img, (x, y - img.get_height()))
                z = a.get("ui/zzz_%d" % (int(t * 2 + i) % 3))
                if z:
                    c.blit(z, (x + img.get_width() - 6,
                               y - img.get_height() - 12 - int((t * 12 + i * 7) % 14)))
        # ---- логотип ----
        lf, ls = a.get("ui/logo_farm"), a.get("ui/logo_survival")
        if lf:
            c.blit(lf, (W // 2 - lf.get_width() // 2, 26 + int(math.sin(t) * 2)))
        if ls:
            c.blit(ls, (W // 2 - ls.get_width() // 2, 26 + (lf.get_height() if lf else 40) + 6))
        self.text("ВЫЖИВАНИЕ И ФЕРМА · 8 БИОМОВ · ПЕЩЕРЫ · 8 БОССОВ · КООП ПО СЕТИ",
                  (W // 2, 132), C_DIM, 2, "center", max_w=W - 40)
        self.text("ИГРОК: %s   ·   IP: %s" % (self.nick.upper(), net.local_ip()),
                  (W // 2, H - 22), C_NET, 2, "center", max_w=W - 40)

    def draw_menu_main(self):
        c = self.canvas
        uikit.panel(c, self.a, (W // 2 - 260, 150, 520, len(MENU_ITEMS) * 46 + 34), "gold")
        for i, btn in enumerate(self.menu_buttons()):
            btn.draw(c, self.a, selected=(i == self.menu_sel))
        self.text("↑↓ ВЫБОР · ENTER — ОК · F11 — ПОЛНЫЙ ЭКРАН · M — МУЗЫКА",
                  (W // 2, 152 + len(MENU_ITEMS) * 46 + 26), C_DIM, 2, "center", max_w=520)

    def draw_settings(self):
        c = self.canvas
        uikit.panel(c, self.a, (W // 2 - 300, 150, 600, 340), "gold")
        self.text("НАСТРОЙКИ", (W // 2, 164), C_GOLD, 3, "center")
        rows = [
            ("Полный экран", "ВКЛ" if self.cfg["fullscreen"] else "ВЫКЛ"),
            ("Громкость музыки", "%d%%" % int(self.cfg["music"] * 100)),
            ("Сложность", uikit.DIFFICULTY[self.cfg["difficulty"]]["name"]),
            ("Размер мира", "%s (%d тайлов)" % (self.cfg["world_size"], self.cfg.world_tiles)),
            ("Показывать FPS", "ВКЛ" if self.cfg["show_fps"] else "ВЫКЛ"),
            ("Назад", ""),
        ]
        for i, (label, val) in enumerate(rows):
            y = 214 + i * 42
            sel = (i == self.set_sel)
            uikit.nine(c, self.a, "ui/btn_%s" % ("hover" if sel else "norm"),
                       (W // 2 - 270, y, 540, 34), corner=5)
            self.text(label, (W // 2 - 254, y + 9), C_GOLD if sel else C_TEXT, 2, max_w=300)
            if val:
                self.text(val, (W // 2 + 254, y + 9), C_TEXT if sel else C_DIM, 2, "right",
                          max_w=190)
        self.text("←→ МЕНЯТЬ · ENTER — ПЕРЕКЛЮЧИТЬ · ESC — НАЗАД", (W // 2, 470), C_DIM, 2,
                  "center", max_w=560)

    def draw_load(self):
        c = self.canvas
        uikit.panel(c, self.a, (W // 2 - 320, 130, 640, 460), "gold")
        self.text("ЗАГРУЗИТЬ МИР", (W // 2, 144), C_GOLD, 3, "center")
        for i in range(1, savemod.SLOTS + 1):
            info = savemod.slot_info(i)
            y = 190 + (i - 1) * 62
            sel = (i == self.sel_slot_save)
            uikit.nine(c, self.a, "ui/btn_%s" % ("hover" if sel else ("norm" if info else "dis")),
                       (W // 2 - 300, y, 600, 54), corner=5)
            ic = self.a.get("ui/icon_save")
            if ic:
                c.blit(ic, (W // 2 - 288, y + 14))
            if info:
                self.text("СЛОТ %d · %s" % (i, info["nick"].upper()),
                          (W // 2 - 254, y + 8), C_GOLD if sel else C_TEXT, 2, max_w=540)
                self.text("ДЕНЬ %d · УРОВЕНЬ %d · %s · %s" % (info["day"], info["level"],
                                                              info["where"].upper(), info["when"]),
                          (W // 2 - 254, y + 30), C_DIM, 2, max_w=540)
            else:
                self.text("СЛОТ %d — ПУСТО" % i, (W // 2 - 254, y + 18), C_DIM, 2, max_w=540)
        self.text("ENTER — ЗАГРУЗИТЬ · ESC — НАЗАД · В ИГРЕ F5 — СОХРАНИТЬ",
                  (W // 2, 566), C_DIM, 2, "center", max_w=620)

    def draw_menu_char(self):
        c = self.canvas
        t = pygame.time.get_ticks() / 1000.0
        names = list(data.PLAYERS.keys())
        uikit.panel(c, self.a, (W // 2 - 330, 150, 660, 400), "gold")
        for i, key in enumerate(names):
            spec = data.PLAYERS[key]
            y = 165 + i * 92
            sel = (i == self.sel_char)
            uikit.nine(c, self.a, "ui/btn_%s" % ("hover" if sel else "norm"),
                       (W // 2 - 316, y, 632, 84), corner=5)
            frame = int(t * 6) % 4
            spr = self.a.get("player/%s_side_walk_%d" % (spec["spr"], frame))
            if spr:
                c.blit(pygame.transform.scale(spr, (spr.get_width() * 2, spr.get_height() * 2)),
                       (W // 2 - 300, y - 20))
            self.text(spec["name"], (W // 2 - 160, y + 12), C_TEXT if sel else C_DIM, 3,
                      max_w=460)
            self.text("HP %d · МАНА %d · %s" % (spec["hp"], spec["mana"], spec["perk"]),
                      (W // 2 - 160, y + 42), C_DIM, 2, max_w=460)
            items = ", ".join(data.item_name(it) for (it, n) in spec["start"][:4])
            self.text("СТАРТ: " + items, (W // 2 - 160, y + 62), (170, 190, 170), 2, max_w=460)
        if self.pending == "client":
            srv = self.pending_server or ("?", 0)
            top = "ПОДКЛЮЧЕНИЕ К %s:%s — ВЫБЕРИ ПЕРСОНАЖА" % (srv[0], srv[1])
        elif self.pending == "host":
            top = "LAN-ИГРА (СИД %d) · МИР %d ТАЙЛОВ" % (self.seed, self.cfg.world_tiles)
        else:
            top = "ОДИНОЧНАЯ ИГРА (СИД %d) · МИР %d ТАЙЛОВ · %s" % (
                self.seed, self.cfg.world_tiles, uikit.DIFFICULTY[self.cfg["difficulty"]]["name"])
        self.text(top, (W // 2, 128), C_NET, 2, "center", max_w=W - 40)
        self.text("↑↓ ВЫБОР · ENTER — НАЧАТЬ%s · ESC — НАЗАД"
                  % ("" if self.pending == "client" else " · R — НОВЫЙ МИР"),
                  (W // 2, 566), C_TEXT, 2, "center", max_w=640)

    def draw_menu_browse(self):
        c = self.canvas
        if not self.disc.busy and time.time() - self.disc.last > 3.0:
            self.disc.refresh()
        uikit.panel(c, self.a, (W // 2 - 330, 150, 660, 400), "gold")
        self.text("ИГРЫ В ЛОКАЛЬНОЙ СЕТИ%s" % (" — ИЩУ..." if self.disc.busy else ""),
                  (W // 2, 164), C_GOLD, 3, "center")
        found = self.disc.results
        if not found:
            self.text_block("НИЧЕГО НЕ НАШЛОСЬ. ПУСТЬ ДРУГ СОЗДАСТ ИГРУ ИЛИ НАЖМИ I И ВВЕДИ IP.",
                            (W // 2 - 300, 220, 600, 60), C_DIM, 2, "center")
        for i, srv in enumerate(found[:8]):
            y = 206 + i * 42
            sel = (i == self.srv_sel)
            uikit.nine(c, self.a, "ui/btn_%s" % ("hover" if sel else "norm"),
                       (W // 2 - 314, y, 628, 38), corner=5)
            self.text(srv["name"], (W // 2 - 300, y + 10), C_TEXT if sel else C_DIM, 2,
                      max_w=300)
            self.text("%s:%d · %s/%s · ДЕНЬ %s" % (srv["host"], srv["port"], srv["players"],
                                                   srv["max"], srv["day"]),
                      (W // 2 + 300, y + 10), C_DIM, 2, "right", max_w=290)
        self.text("ENTER — ПОДКЛЮЧИТЬСЯ · R — ОБНОВИТЬ · I — ВВЕСТИ IP · ESC — НАЗАД",
                  (W // 2, 566), C_TEXT, 2, "center", max_w=640)

    def draw_text_prompt(self, title):
        c = self.canvas
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((8, 8, 16, 190))
        c.blit(veil, (0, 0))
        uikit.panel(c, self.a, (W // 2 - 300, H // 2 - 80, 600, 160), "gold")
        self.text(title, (W // 2, H // 2 - 62), C_TEXT, 2, "center", max_w=560)
        uikit.panel(c, self.a, (W // 2 - 270, H // 2 - 20, 540, 40), "dark")
        caret = "_" if int(time.time() * 2) % 2 == 0 else " "
        # длинный ввод «едет» за курсором, а не вылезает из рамки
        buf = self.text_buf + caret
        while self.pix.width(buf, 3) > 500 and len(buf) > 1:
            buf = buf[1:]
        self.text(buf, (W // 2 - 256, H // 2 - 8), C_GOLD, 3, max_w=500)
        self.text("ENTER — ОК · ESC — ОТМЕНА", (W // 2, H // 2 + 40), C_DIM, 2, "center",
                  max_w=520)

    # ------------------------------------------------------------ мир
    def chunk_surf(self, lv, cx, cy):
        """Пол рисуем чанками 8x8 тайлов в кэш — иначе на переходах между биомами
        каждый кадр перебирались сотни тайлов и игра «фризила»."""
        key = (lv.name, cx, cy)
        surf = self.chunks.get(key)
        if surf is None:
            size = CHUNK * TS
            surf = pygame.Surface((size, size))
            for ty in range(cy * CHUNK, min(lv.h, (cy + 1) * CHUNK)):
                for tx in range(cx * CHUNK, min(lv.w, (cx + 1) * CHUNK)):
                    img = self.a.get(lv.tilenames[lv.floor[ty][tx]])
                    if img:
                        surf.blit(img, ((tx - cx * CHUNK) * TS, (ty - cy * CHUNK) * TS))
            if len(self.chunks) > 400:
                self.chunks.clear()
            self.chunks[key] = surf
        return surf

    def draw_world(self):
        c = self.canvas
        w = self.world
        lv = w.level
        camx, camy = self.cam()
        c.fill(C_BG)
        # ---- пол чанками ----
        cx0, cy0 = int(camx // (CHUNK * TS)), int(camy // (CHUNK * TS))
        for cy in range(cy0, cy0 + H // (CHUNK * TS) + 2):
            for cx in range(cx0, cx0 + W // (CHUNK * TS) + 2):
                if cx < 0 or cy < 0 or cx * CHUNK >= lv.w or cy * CHUNK >= lv.h:
                    continue
                c.blit(self.chunk_surf(lv, cx, cy),
                       (cx * CHUNK * TS - camx, cy * CHUNK * TS - camy))
        tx0 = max(0, int(camx // TS) - 1)
        ty0 = max(0, int(camy // TS) - 1)
        tx1 = min(lv.w, tx0 + W // TS + 3)
        ty1 = min(lv.h, ty0 + H // TS + 3)
        items = []
        for ty in range(ty0, ty1):
            for tx in range(tx0, tx1):
                st = lv.statics.get((tx, ty))
                if st:
                    items.append((st.y, "static", st))
        px, py = w.player.x, w.player.y
        for m in w.mobs:
            if abs(m.x - px) < W / SCALE and abs(m.y - py) < H / SCALE:
                items.append((m.y, "mob", m))
        for npc in (w.npcs if w.cur == "overworld" else []):
            if npc.alive and abs(npc.x - px) < W / SCALE and abs(npc.y - py) < H / SCALE:
                items.append((npc.y, "npc", npc))
        for d in w.drops:
            items.append((d.y, "drop", d))
        for pl in w.players:
            if pl is w.player or (pl.alive and abs(pl.x - px) < W / SCALE
                                  and abs(pl.y - py) < H / SCALE):
                items.append((pl.y, "player", pl))
        items.sort(key=lambda it: it[0])
        for (_, kind, obj) in items:
            self.draw_obj(kind, obj, camx, camy)
        self.draw_ghost(camx, camy)
        for pr in w.projectiles:
            col = {"fire": (255, 138, 60), "frost": (159, 232, 255), "void": (176, 107, 255),
                   "poison": (154, 255, 107), "arrow": (230, 226, 208), "earth": (170, 140, 110),
                   "sand": (232, 210, 140), "nature": (108, 201, 74), "storm": (255, 240, 107),
                   "light": (255, 240, 168), "crystal": (191, 245, 255),
                   "blood": (255, 47, 79)}.get(pr.element, (200, 200, 255))
            x, y = pr.x * SCALE - camx, pr.y * SCALE - camy
            pygame.draw.circle(c, col, (int(x), int(y)), 6 if pr.owner == "player" else 5)
            pygame.draw.circle(c, (255, 255, 255), (int(x), int(y)), 2)
        self.draw_night(camx, camy)
        for f in w.floating:
            self.text(f[2], (f[0] * SCALE - camx, f[1] * SCALE - camy), f[4], 2, "center")

    def draw_ghost(self, camx, camy):
        """Превью установки: видно, в какую клетку встанет забор/постройка."""
        w = self.world
        tgt = w.place_target(w.player)
        if not tgt:
            return
        tx, ty, ok, spr = tgt
        img = self.a.get(spr)
        if img:
            ghost = img.copy()
            ghost.set_alpha(150)
            self.canvas.blit(ghost, (tx * TS - camx + (TS - img.get_width()) // 2,
                                     ty * TS - camy + TS - img.get_height()))
        mark = self.a.get("ui/ghost_ok" if ok else "ui/ghost_bad")
        if mark:
            self.canvas.blit(mark, (tx * TS - camx, ty * TS - camy))

    def draw_obj(self, kind, obj, camx, camy):
        c = self.canvas
        a = self.a
        if kind == "static":
            img = a.get(obj.sprite)
            if img:
                c.blit(img, (obj.tx * TS - camx + (TS - img.get_width()) // 2,
                             obj.ty * TS - camy + TS - img.get_height()))
                if obj.kind == "plot" and obj.data.get("crop"):
                    cimg = a.get("flora/crop_%s_%d" % (obj.data["crop"], obj.data.get("stage", 0)))
                    if cimg:
                        c.blit(cimg, (obj.tx * TS - camx + (TS - cimg.get_width()) // 2,
                                      obj.ty * TS - camy + TS - cimg.get_height()))
                elif obj.kind == "sign" and obj.data.get("text"):
                    self.text(obj.data["text"], (obj.tx * TS - camx + TS // 2,
                                                 obj.ty * TS - camy - 16),
                              (250, 240, 210), 2, "center", outline=C_OUT, max_w=TS * 5)
            return
        if kind == "drop":
            ic = a.icon(data.item_sprite(obj.item), 22)
            if ic:
                bob = math.sin(obj.t * 4) * 3
                c.blit(ic, (obj.x * SCALE - camx - 11, obj.y * SCALE - camy - 11 + bob))
            return
        # ---- персонажи ----
        overlay = None
        if kind == "player":
            p = obj
            bare = "player/%s_bare_%s_%s_%d" % (p.sprite_base, p.dirn, p.anim, p.frame)
            hold = p.hand_overlay() if hasattr(p, "hand_overlay") else None
            if a.has(bare):
                img = a.get(bare, p.flip)
                overlay = a.hand(hold, p.dirn, p.anim, p.frame, p.flip) if hold else None
            else:
                img = a.get("player/%s_%s_%s_%d" % (p.sprite_base, p.dirn, p.anim, p.frame), p.flip)
        else:
            img = a.get(obj.sprite_key() if hasattr(obj, "sprite_key") else "items/coin", obj.flip)
        if img is None:
            return
        x = obj.x * SCALE - camx - img.get_width() // 2
        y = obj.y * SCALE - camy - img.get_height() + 10
        if getattr(obj, "invisible", 0) > 0:
            return
        if getattr(obj, "hit_flash", 0) > 0:
            tmp = img.copy()
            tmp.fill((255, 120, 120, 0), special_flags=pygame.BLEND_RGBA_ADD)
            c.blit(tmp, (x, y))
        else:
            c.blit(img, (x, y))
        if overlay is not None:
            c.blit(overlay, (x, y))
        elif kind == "player" and obj.held:
            # прочие предметы (еда, ресурсы, постройки) держим точно в кисти
            ic = a.icon(data.item_sprite(obj.held), 18)
            if ic:
                hx, hy = hand_anchor(obj.dirn, obj.anim, obj.frame)
                if obj.flip:
                    hx = 31 - hx
                c.blit(ic, (x + hx * SCALE - ic.get_width() // 2,
                            y + hy * SCALE - ic.get_height() // 2))
        if kind == "player" and self.mode != "sp" and obj is not self.world.player:
            self.text(obj.name, (x + img.get_width() // 2, y - 24), (190, 230, 255), 2, "center",
                      outline=C_OUT, max_w=140)
            wpx = 34
            bx = x + img.get_width() // 2 - wpx // 2
            pygame.draw.rect(c, (20, 18, 26), (bx, y - 5, wpx, 4))
            pygame.draw.rect(c, (108, 214, 118),
                             (bx, y - 5, int(wpx * max(0.0, obj.hp) / max(1.0, obj.max_hp)), 4))
        if kind == "npc":
            if data.shop_for(obj.key):
                ic = a.get("ui/icon_coin")
                if ic:
                    c.blit(ic, (x + img.get_width() // 2 - ic.get_width() // 2, y - 22))
            if obj.hp < obj.max_hp:
                wpx = 28
                bx = x + img.get_width() // 2 - wpx // 2
                pygame.draw.rect(c, (20, 18, 26), (bx, y - 6, wpx, 4))
                pygame.draw.rect(c, (108, 214, 118),
                                 (bx, y - 6, int(wpx * max(0.0, obj.hp) / obj.max_hp), 4))
        if kind == "mob" and not getattr(obj, "is_boss", False) and obj.hp < obj.max_hp:
            wpx = 30
            bx = x + img.get_width() // 2 - wpx // 2
            pygame.draw.rect(c, (20, 18, 26), (bx, y - 6, wpx, 4))
            pygame.draw.rect(c, C_HP, (bx, y - 6, int(wpx * obj.hp / obj.max_hp), 4))

    def light_surf(self, radius):
        key = int(radius)
        surf = self.light_cache.get(key)
        if surf is None:
            d = key * 2
            surf = pygame.Surface((d, d), pygame.SRCALPHA)
            steps = 22
            for i in range(steps, 0, -1):
                r = int(key * i / float(steps))
                al = int(255 * (1 - i / float(steps)) ** 1.6)
                pygame.draw.circle(surf, (0, 0, 0, al), (key, key), r)
            self.light_cache[key] = surf
        return surf

    def draw_night(self, camx, camy):
        w = self.world
        dk = w.darkness()
        if w.cur != "overworld":
            dk = max(dk, .82)
        if dk <= .02:
            return
        self.dark.fill((6, 8, 22, int(235 * dk)))
        for (lx, ly, r) in w.light_sources():
            sx, sy = lx * SCALE - camx, ly * SCALE - camy
            if sx < -400 or sy < -400 or sx > W + 400 or sy > H + 400:
                continue
            rr = int(r * SCALE * .8)
            self.dark.blit(self.light_surf(rr), (sx - rr, sy - rr),
                           special_flags=pygame.BLEND_RGBA_SUB)
        self.canvas.blit(self.dark, (0, 0))

    # ------------------------------------------------------------ HUD
    def draw_hud(self):
        c = self.canvas
        w = self.world
        p = w.player
        a = self.a
        uikit.panel(c, a, (0, 0, W, 66), "dark")
        # ---- сердца: 10 штук вместо полоски ----
        hp_per_heart = p.max_hp / 10.0
        for i in range(10):
            lvl = p.hp - i * hp_per_heart
            state = "full" if lvl >= hp_per_heart * .95 else ("half" if lvl > hp_per_heart * .25
                                                              else "empty")
            img = a.get("ui/hp_heart_%s" % state)
            if img:
                c.blit(img, (12 + i * 28, 8))
        self.text("%d/%d" % (int(p.hp), int(p.max_hp)), (306, 12), C_TEXT, 2)
        # ---- мана: кристаллы ----
        orbs = 10
        per = max(1.0, p.max_mana) / orbs
        for i in range(orbs):
            lvl = p.mana - i * per
            state = "full" if lvl >= per * .95 else ("half" if lvl > per * .25 else "empty")
            img = a.get("ui/mp_orb_%s" % state)
            if img:
                c.blit(img, (12 + i * 24, 40))
        self.text("%d" % int(p.mana), (262, 42), C_MANA, 2)
        # ---- голод/рассудок/бодрость ----
        for i, (icon, frac, col) in enumerate((("ui/icon_hunger", p.hunger / p.max_hunger, C_HUNGER),
                                               ("ui/icon_sanity", p.sanity / p.max_sanity, C_SANITY),
                                               ("ui/icon_stamina", p.stamina / p.max_stamina,
                                                C_STAM))):
            x = 360 + i * 150
            img = a.get(icon)
            if img:
                c.blit(img, (x, 12))
            self.bar(x + 26, 16, 110, 12, frac, col)
        # ---- день, биом, монеты ----
        self.text("ДЕНЬ %d · %s · %s" % (w.day, {"day": "ДЕНЬ", "dusk": "ЗАКАТ",
                                                 "night": "НОЧЬ"}[w.phase],
                                         data.BIOMES[w.biome]["name"].upper()),
                  (360, 40), C_TEXT, 2, max_w=440)
        coin = a.get("ui/icon_coin")
        if coin:
            c.blit(coin, (820, 38))
        self.text("%d" % p.count("coin"), (840, 40), C_GOLD, 2)
        lvic = a.get("ui/icon_level")
        if lvic:
            c.blit(lvic, (900, 38))
        self.text("УР. %d · XP %d" % (p.level, p.xp), (920, 40), C_DIM, 2, max_w=290)
        # часы
        t = (w.time % CYCLE) / CYCLE
        cx, cy = W - 44, 32
        pygame.draw.circle(c, (44, 40, 60), (cx, cy), 20)
        pygame.draw.arc(c, C_GOLD, (cx - 20, cy - 20, 40, 40), 0, math.tau * (1 - t), 3)
        ang = -math.tau * t - math.pi / 2
        pygame.draw.line(c, C_TEXT, (cx, cy), (cx + math.cos(ang) * 14, cy + math.sin(ang) * 14), 2)
        # ---- босс ----
        if w.active_boss and w.active_boss.alive:
            b = w.active_boss
            bw = 620
            x0 = W // 2 - bw // 2
            uikit.panel(c, a, (x0 - 6, 72, bw + 12, 36), "dark")
            pygame.draw.rect(c, (90, 30, 40), (x0, 80, bw, 18))
            pygame.draw.rect(c, (226, 64, 78), (x0, 80, int(bw * b.hp / float(b.max_hp)), 18))
            self.text("%s  %d/%d  ФАЗА %d" % (b.name.upper(), int(b.hp), b.max_hp, b.phase),
                      (W // 2, 82), C_TEXT, 2, "center", max_w=bw - 20)
        # ---- хотбар ----
        hb_w = 10 * 46
        x0, y0 = W // 2 - hb_w // 2, H - 58
        for i in range(10):
            slot = p.slots[i]
            rect = pygame.Rect(x0 + i * 46, y0, 42, 42)
            img = a.scaled("ui/slot_selected" if i == p.sel else "ui/slot", 42, 42)
            if img:
                c.blit(img, rect.topleft)
            if slot[0]:
                ic = a.icon(data.item_sprite(slot[0]), 30)
                if ic:
                    c.blit(ic, (rect.x + 6, rect.y + 6))
                if slot[1] > 1:
                    self.text(str(slot[1]), (rect.right - 4, rect.bottom - 18), C_TEXT, 2, "right")
            self.text(str((i + 1) % 10), (rect.x + 3, rect.y + 2), C_DIM, 2)
        held = p.held
        if held:
            self.text(data.item_name(held).upper(), (W // 2, y0 - 24), C_GOLD, 2, "center",
                      max_w=520)
            if data.item_type(held) == "place":
                self.text("R — ПОВОРОТ (%s)" % ("БОКОМ" if getattr(p, "orient", 0) else "ВДОЛЬ"),
                          (W // 2, y0 - 44), C_NET, 2, "center", max_w=520)
        # ---- сообщения (обрезаем по ширине, чтобы не лезли на хотбар) ----
        for i, (text, ttl) in enumerate(w.messages[-5:]):
            self.text(text, (14, H - 210 + i * 22), (235, 235, 245), 2, outline=C_OUT,
                      max_w=W // 2 - 40)
        # ---- подсказка действия ----
        it = w.interactable()
        if it:
            kind, obj = it
            if kind == "npc":
                label = ("торговать с %s" % obj.title) if data.shop_for(obj.key) else \
                    ("поговорить с %s" % obj.title)
            elif kind == "animal":
                label = "собрать продукт"
            else:
                label = {"chest": "открыть сундук", "workbench": "верстак", "anvil": "наковальня",
                         "alchemy": "алхимия", "pot": "котёл", "campfire": "костёр",
                         "cave_entrance": "спуститься в пещеру",
                         "ladder_up": "выйти на поверхность", "plot": "грядка", "gate": "калитка",
                         "sign": "написать на табличке",
                         "market": "прилавок деревни"}.get(obj.kind, "использовать")
            self.text("[E] %s" % label.upper(), (W // 2, H - 96), C_GOLD, 2, "center",
                      outline=C_OUT, max_w=W - 80)
        if self.mode != "sp":
            self.draw_net_panel()
        self.text("WASD ХОДИТЬ · ЛКМ/ПРОБЕЛ БИТЬ · E ДЕЙСТВИЕ · F ЕДА/ПОСТАВИТЬ · Q ВЫБРОСИТЬ · "
                  "TAB ИНВЕНТАРЬ · C КРАФТ · F5 СОХРАНИТЬ · H СПРАВКА",
                  (W // 2, H - 18), C_DIM, 2, "center", max_w=W - 24)

    def draw_net_panel(self):
        c = self.canvas
        w = self.world
        x0, y0 = W - 250, 70
        rows = w.players[:8]
        bg = pygame.Surface((244, 26 + 20 * len(rows)), pygame.SRCALPHA)
        bg.fill((14, 16, 28, 165))
        c.blit(bg, (x0 - 10, y0 - 6))
        if self.mode == "host":
            head = "LAN-ХОСТ %s:%d · ИГРОКОВ %d" % (net.local_ip(), self.net.port,
                                                    self.net.player_count)
        else:
            head = "В ГОСТЯХ · ПИНГ %d МС" % int(self.net.ping)
        self.text(head, (x0, y0), C_NET, 2, max_w=234)
        for i, pl in enumerate(rows):
            y = y0 + 20 + i * 20
            col = C_GOLD if pl is w.player else (C_TEXT if pl.alive else (170, 110, 110))
            self.text(pl.name, (x0, y), col, 2, max_w=140)
            frac = max(0.0, pl.hp) / max(1.0, pl.max_hp)
            pygame.draw.rect(c, (30, 28, 38), (x0 + 150, y + 4, 80, 9))
            pygame.draw.rect(c, C_HP, (x0 + 150, y + 4, int(80 * frac), 9))

    def draw_chat_input(self):
        c = self.canvas
        uikit.panel(c, self.a, (20, H - 132, W - 40, 36), "dark")
        caret = "_" if int(time.time() * 2) % 2 == 0 else " "
        hint = "ENTER — ОТПРАВИТЬ · ESC — ОТМЕНА"
        hint_w = self.pix.width(hint, 2)
        room = W - 68 - hint_w - 20
        line = "ЧАТ: " + self.chat_buf + caret
        while self.pix.width(line, 2) > room and len(line) > 6:   # текст едет за курсором
            line = "ЧАТ: " + line[6:]
        self.text(line, (34, H - 122), C_TEXT, 2, max_w=room)
        self.text(hint, (W - 34, H - 122), C_DIM, 2, "right", max_w=hint_w + 4)

    def bar(self, x, y, w_, h_, frac, col, label=None):
        c = self.canvas
        pygame.draw.rect(c, (18, 16, 24), (x - 1, y - 1, w_ + 2, h_ + 2))
        pygame.draw.rect(c, (52, 48, 66), (x, y, w_, h_))
        pygame.draw.rect(c, col, (x, y, int(w_ * max(0.0, min(1.0, frac))), h_))
        if label:
            self.text(label, (x + 4, y + (h_ - 14) // 2), (240, 240, 248), 2)

    # ------------------------------------------------------------ инвентарь
    def draw_inventory(self):
        c = self.canvas
        p = self.world.player
        a = self.a
        uikit.panel(c, a, (W // 2 - 5 * 46 - 24, H // 2 - 104, 10 * 46 + 48, 220), "gold")
        self.text("ИНВЕНТАРЬ · TAB ЗАКРЫТЬ · КЛИК — ВЫБРАТЬ · Q ВЫБРОСИТЬ · SHIFT+Q ВСЮ СТОПКУ",
                  (W // 2, H // 2 - 92), C_TEXT, 2, "center", max_w=10 * 46 + 20)
        x0, y0 = W // 2 - 5 * 46, H // 2 - 60
        for i in range(20):
            r, col = divmod(i, 10)
            rect = pygame.Rect(x0 + col * 46, y0 + r * 46, 42, 42)
            img = a.scaled("ui/slot_selected" if i == p.sel else "ui/slot", 42, 42)
            if img:
                c.blit(img, rect.topleft)
            slot = p.slots[i]
            if slot[0]:
                ic = a.icon(data.item_sprite(slot[0]), 30)
                if ic:
                    c.blit(ic, (rect.x + 6, rect.y + 6))
                if slot[1] > 1:
                    self.text(str(slot[1]), (rect.right - 4, rect.bottom - 18), C_TEXT, 2, "right")
        if p.held:
            st = data.item_stats(p.held)
            desc = "  ".join("%s %s" % (k, v) for k, v in list(st.items())[:5])
            self.text("%s — %s" % (data.item_name(p.held), desc or "ресурс"),
                      (W // 2, H // 2 + 84), C_GOLD, 2, "center", max_w=10 * 46 + 20)

    # ------------------------------------------------------------ магазин
    def draw_shop(self):
        c = self.canvas
        w = self.world
        p = w.player
        npc_key = self.ui.split(":", 1)[1]
        buy, sell = w.shop_lines(npc_key)
        shop = data.shop_for(npc_key) or {}
        uikit.panel(c, self.a, (W // 2 - 330, 120, 660, 500), "gold")
        self.text(shop.get("name", "ЛАВКА").upper(), (W // 2, 136), C_GOLD, 3, "center",
                  max_w=620)
        coin = self.a.get("ui/icon_coin")
        if coin:
            c.blit(coin, (W // 2 - 60, 166))
        self.text("У ТЕБЯ %d МОНЕТ" % p.count("coin"), (W // 2 - 36, 168), C_TEXT, 2)
        self.text("КУПИТЬ", (W // 2 - 300, 178), C_GOLD if self.shop_side == 0 else C_DIM, 2)
        self.text("ПРОДАТЬ", (W // 2 + 20, 178), C_GOLD if self.shop_side == 1 else C_DIM, 2)
        for side, rows, x0 in ((0, buy, W // 2 - 300), (1, sell, W // 2 + 20)):
            for i, (item, price) in enumerate(rows[:13]):
                y = 200 + i * 30
                sel = (side == self.shop_side and i == self.sel_shop)
                uikit.nine(c, self.a, "ui/btn_%s" % ("hover" if sel else "norm"),
                           (x0, y, 280, 26), corner=5)
                ic = self.a.icon(data.item_sprite(item), 18)
                if ic:
                    c.blit(ic, (x0 + 4, y + 4))
                have = p.count(item)
                price_txt = "%d%s" % (price, "" if side == 0 else "  x%d" % have)
                self.text(data.item_name(item), (x0 + 26, y + 6),
                          C_TEXT if sel else C_DIM, 2,
                          max_w=280 - 32 - self.pix.width(price_txt, 2) - 8)
                col = C_GOLD if (side == 0 and p.count("coin") >= price) or \
                    (side == 1 and have > 0) else (150, 110, 110)
                self.text(price_txt, (x0 + 274, y + 6), col, 2, "right")
        self.text("↑↓ ВЫБОР · TAB — КУПИТЬ/ПРОДАТЬ · ENTER — СДЕЛКА · ESC — ЗАКРЫТЬ",
                  (W // 2, 600), C_DIM, 2, "center", max_w=640)

    # ------------------------------------------------------------ крафт
    def cur_recipes(self):
        station = (self.ui or "craft:hand").split(":", 1)[1]
        return self.world.recipes_for(station)

    def draw_craft(self):
        c = self.canvas
        w = self.world
        station = (self.ui or "craft:hand").split(":", 1)[1]
        recs = self.cur_recipes()
        panel = pygame.Rect(W - 470, 120, 450, H - 260)
        uikit.panel(c, self.a, panel, "gold")
        self.text("КРАФТ: %s" % data.STATIONS.get(station, station).upper(),
                  (panel.x + 16, panel.y + 12), C_GOLD, 2, max_w=panel.w - 32)
        self.text("↑↓ ВЫБОР · ENTER — СОЗДАТЬ · ESC — ЗАКРЫТЬ",
                  (panel.x + 16, panel.y + 34), C_DIM, 2, max_w=panel.w - 32)
        vis = (panel.h - 70) // 26
        self.sel_recipe = max(0, min(len(recs) - 1, self.sel_recipe))
        self.recipe_scroll = max(0, min(max(0, len(recs) - vis), self.sel_recipe - vis // 2))
        for i in range(self.recipe_scroll, min(len(recs), self.recipe_scroll + vis)):
            (res, n, ing, st) = recs[i]
            y = 150 + (i - self.recipe_scroll) * 26
            ok = w.can_craft(ing)
            if i == self.sel_recipe:
                uikit.nine(c, self.a, "ui/btn_hover", (panel.x + 8, y - 3, panel.w - 16, 25),
                           corner=5)
            ic = self.a.icon(data.item_sprite(res), 20)
            if ic:
                c.blit(ic, (panel.x + 14, y))
            self.text("%s x%d" % (data.item_name(res), n), (panel.x + 40, y + 3),
                      (200, 255, 200) if ok else (185, 130, 130), 2, max_w=160)
            need = " · ".join("%s %d/%d" % (data.item_name(k), w.player.count(k), v)
                              for k, v in ing.items())
            self.text(need, (panel.x + 210, y + 3), C_DIM, 2, max_w=panel.w - 226)

    # ------------------------------------------------------------ прочее
    def overlay_text(self, title, sub):
        c = self.canvas
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((8, 8, 16, 190))
        c.blit(veil, (0, 0))
        self.text(title, (W // 2, H // 2 - 60), C_GOLD, 5, "center", outline=C_OUT,
                  max_w=W - 60)
        self.text_block(sub, (60, H // 2 + 20, W - 120, 80), C_TEXT, 2, "center")

    def draw_help(self):
        c = self.canvas
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((8, 8, 16, 205))
        c.blit(veil, (0, 0))
        panel = pygame.Rect(W // 2 - 400, 60, 800, 610)
        uikit.panel(c, self.a, panel, "gold")
        lines = [
            ("УПРАВЛЕНИЕ", C_GOLD),
            ("WASD — идти · SHIFT — бег · ЛКМ/ПРОБЕЛ — удар или выстрел посохом", C_TEXT),
            ("E — действие: сундук, станок, грядка, пещера, табличка, торговля с NPC", C_TEXT),
            ("F — съесть или поставить · R — повернуть постройку (забор боком)", C_TEXT),
            ("Q — выбросить предмет · SHIFT+Q — выбросить всю стопку · подобрать — подойти", C_TEXT),
            ("TAB — инвентарь · C — крафт · F5 — сохранить · F11 — полный экран · M — музыка", C_TEXT),
            ("T — чат (в сетевой игре) · ESC — пауза · H — эта справка", C_TEXT),
            ("", C_TEXT),
            ("МИР", C_GOLD),
            ("Мир конечный, но большой: остров с неровным берегом, дальше — море.", C_TEXT),
            ("Чем дальше от деревни, тем сильнее мобы и богаче сундуки.", C_TEXT),
            ("Размер мира и сложность выбираются в НАСТРОЙКАХ до начала игры.", C_TEXT),
            ("Сохранения: 6 слотов, автосохранение каждые 2 минуты и при выходе.", C_TEXT),
            ("", C_TEXT),
            ("ДЕРЕВНЯ И ТОРГОВЛЯ", C_GOLD),
            ("Жители заняты делом: фермер сажает и собирает урожай, хозяйка доит коров,", C_TEXT),
            ("пекарь печёт хлеб, и всё это уносят на прилавок — там это можно купить.", C_TEXT),
            ("Стражник и кузнец отбивают мобов, мобы нападают и на жителей.", C_TEXT),
            ("В загоне живут коровы, свиньи, козы, овцы и куры — E, чтобы собрать продукт.", C_TEXT),
            ("У NPC с монеткой над головой можно покупать и продавать (E).", C_TEXT),
            ("", C_TEXT),
            ("КАК ИГРАТЬ", C_GOLD),
            ("1. Все начинают с киркой: руби деревья, добывай камень и руду.", C_TEXT),
            ("2. Скрафти верстак (8 досок + 2 бревна), потом инструменты и заборы.", C_TEXT),
            ("3. Грядка + семена (E) → полей → собери урожай. Ставь таблички и пиши на них.", C_TEXT),
            ("4. Ночью держись у костра: во тьме падает рассудок.", C_TEXT),
            ("5. Ищи пещеры: руда, кристаллы, золотые и АЛМАЗНЫЕ сундуки.", C_TEXT),
            ("6. Алмазный ключ: 3 осколка с боссов + 2 золотых слитка + алмаз на наковальне.", C_GOLD),
            ("7. 8 боссов, у каждого своя музыка и своя атака.", C_TEXT),
            ("", C_TEXT),
            ("H / ESC — ЗАКРЫТЬ СПРАВКУ", C_DIM),
        ]
        # высота строки подбирается так, чтобы всё влезло в панель,
        # а каждая строка обрезается по её ширине
        lh = max(15, min(20, (panel.h - 34) // max(1, len(lines))))
        y = panel.y + 18
        for (text, col) in lines:
            if text:
                self.text(text, (panel.x + 22, y), col, 2, max_w=panel.w - 44)
            y += lh


def main(headless=False, max_frames=None, sprite_scale=SCALE, autostart=None, nick=None,
         seed=None, windowed=False):
    """autostart: None | ("host",) | ("join", ip, port) | ("load", slot)."""
    if headless:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.init()
    try:
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
    except Exception:
        pass
    cfg = uikit.Settings()
    if windowed:
        cfg["fullscreen"] = False
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Farm Survival — пиксельная выживалка-ферма")
    assets = Assets(scale=sprite_scale)
    font = pygame.font.Font(None, 28)
    screen.fill(C_BG)
    msg = font.render("Загружаю спрайты...", True, C_TEXT)
    screen.blit(msg, (W // 2 - msg.get_width() // 2, H // 2))
    pygame.display.flip()

    def progress(frac):
        screen.fill(C_BG)
        screen.blit(msg, (W // 2 - msg.get_width() // 2, H // 2 - 30))
        pygame.draw.rect(screen, C_PANEL2, (W // 2 - 200, H // 2 + 10, 400, 16))
        pygame.draw.rect(screen, C_GOLD, (W // 2 - 200, H // 2 + 10, int(400 * frac), 16))
        pygame.display.flip()
        pygame.event.pump()

    assets.load(progress)
    music = MusicMan(assets, volume=cfg["music"])
    game = Game(screen, assets, music, cfg)
    if nick:
        game.nick = nick[:16]
    if seed:
        game.seed = int(seed)
    if autostart:
        kind = list(data.PLAYERS.keys())[0]
        if autostart[0] == "host":
            game.pending = "host"
            game.start_host(kind)
        elif autostart[0] == "join":
            game.pending = "client"
            game.pending_server = (autostart[1], autostart[2])
            if not game.start_client(kind):
                print("Не подключился: %s" % game.status)
        elif autostart[0] == "load":
            game.load_slot(int(autostart[1]))
    game.run(max_frames=max_frames)
    pygame.quit()
    return game
