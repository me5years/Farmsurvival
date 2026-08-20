# -*- coding: utf-8 -*-
"""Мир: тайлы, статики, сущности, день/ночь, урожай, крафт, сундуки, боссы.
Чистая логика (без pygame) — можно гонять headless-тестами.

Мир умеет держать нескольких игроков (кооп по LAN):
  * self.players   — все игроки (локальный всегда players[0] == self.player);
  * self.events    — лог событий для рассылки клиентам;
  * self.static_log — все правки мира относительно генерации (для поздних гостей).
"""
import math
import random

from game import data, entities as E, worldgen
from game.worldgen import TILE, Static

DAY_LEN = 300.0
DUSK_LEN = 55.0
NIGHT_LEN = 130.0
CYCLE = DAY_LEN + DUSK_LEN + NIGHT_LEN
RESPAWN_TIME = 8.0                  # секунд до возрождения в кооперативе


def roll(drops, rnd=random):
    out = []
    for (item, a, b, chance) in drops:
        if chance <= 0 or item not in data.ITEMS:
            continue
        if rnd.random() <= chance:
            n = rnd.randint(int(a), int(b)) if b >= a else int(a)
            if n > 0:
                out.append((item, n))
    return out


DIFF_PRESETS = {
    "easy":   {"mob_hp": .8, "mob_dmg": .7, "budget": .8},
    "normal": {"mob_hp": 1.0, "mob_dmg": 1.0, "budget": 1.0},
    "hard":   {"mob_hp": 1.35, "mob_dmg": 1.4, "budget": 1.35},
}


class World(object):
    def __init__(self, seed=1, player_kind="player_hero", multiplayer=False, mirror=False,
                 player_name="Игрок", size=None, difficulty="normal"):
        self.seed = seed
        self.rnd = random.Random(seed)
        self.multiplayer = bool(multiplayer)
        self.mirror = bool(mirror)          # зеркало на клиенте: логику не крутим
        self.size = int(size or worldgen.OVERWORLD_W)
        self.difficulty = difficulty if difficulty in DIFF_PRESETS else "normal"
        self.diff = DIFF_PRESETS[self.difficulty]
        self.levels = {"overworld": worldgen.gen_overworld(seed, self.size)}
        self.caves = {}
        self.cur = "overworld"
        lv = self.level
        sx, sy = lv.spawn
        self.player = E.Player(sx * TILE + 16, sy * TILE + 16, player_kind)
        self.player.pid = 0
        self.player.name = player_name
        self.players = [self.player]
        self._next_pid = 1
        self.events = []                    # [[тип, ...]] — уходит клиентам
        self.static_log = {}                # {уровень: {(tx,ty): dict|None}}
        self.mobs = []
        self.npcs = []
        self.projectiles = []
        self.drops = []
        self.time = 60.0                # стартуем утром
        self.day = 1
        self.messages = []              # [(text, ttl)]
        self.active_boss = None
        self.boss_bar = None
        self.spawned_bosses = set()
        self.music = None
        self.floating = []              # всплывающие цифры урона [(x,y,text,ttl,color)]
        self.screen_shake = 0.0
        self.paused = False
        self.game_over = False
        self.tips_shown = set()
        # ---- кэши для производительности (свет и грядки не пересчитываем каждый кадр) ----
        self._dirty = True
        self._lights = []
        self._lights_t = -1.0
        self._plots = {}
        self._foes = []
        self._foe_npcs = []
        self.shop_stock = {}                # {npc_key: {item: кол-во}} — что вырастили NPC
        self.village_coins = 0
        self.sign_edit = None
        self._spawn_village_npcs()
        self._spawn_pen_animals()
        if not self.mirror:
            self.spawn_wave(initial=True)
            self.msg("Добро пожаловать на ферму! WASD — идти, ЛКМ/Пробел — действие, "
                     "E — взять/открыть.")

    # ------------------------------------------------------------ доступ
    @property
    def level(self):
        return self.levels[self.cur]

    @property
    def biome(self):
        lv = self.level
        tx, ty = int(self.player.x // TILE), int(self.player.y // TILE)
        if 0 <= tx < lv.w and 0 <= ty < lv.h:
            return lv.biome[ty][tx]
        return "farm"

    def event(self, *args):
        """Складывает событие для рассылки клиентам (в одиночке — no-op)."""
        if self.multiplayer and not self.mirror:
            self.events.append(list(args))

    def msg(self, text, pl=None):
        """pl=None — сообщение всем, иначе только этому игроку."""
        if pl is None or pl is self.player:
            self.messages.append([text, 5.0])
            if len(self.messages) > 6:
                self.messages.pop(0)
        self.event("msg", -1 if pl is None else pl.pid, text)

    def float_text(self, x, y, text, color=(255, 240, 200), pl=None):
        if pl is None or pl is self.player:
            self.floating.append([x, y, text, .9, color])
        self.event("flt", int(x), int(y), text, list(color), -1 if pl is None else pl.pid)

    def shake(self, v):
        self.screen_shake = max(self.screen_shake, v)
        self.event("shk", v)

    # ------------------------------------------------------------ игроки
    def spawn_point(self):
        lv = self.level
        sx, sy = lv.spawn
        return (sx * TILE + 16, sy * TILE + 16)

    def add_player(self, kind="player_hero", name="Гость"):
        """Добавляет сетевого игрока. Возвращает объект Player."""
        x, y = self.spawn_point()
        p = E.Player(x + self.rnd.uniform(-40, 40), y + self.rnd.uniform(-40, 40), kind)
        p.pid = self._next_pid
        self._next_pid += 1
        p.name = name
        self.players.append(p)
        self.msg("%s присоединился к игре" % name)
        return p

    def remove_player(self, p):
        if p in self.players and p is not self.player:
            self.players.remove(p)
            self.msg("%s вышел из игры" % p.name)

    def player_by_pid(self, pid):
        for p in self.players:
            if p.pid == pid:
                return p
        return None

    def alive_players(self):
        return [p for p in self.players if p.alive]

    def nearest_player(self, x, y, alive_only=True):
        best, bd = None, 1e18
        for p in (self.alive_players() if alive_only else self.players):
            d = (p.x - x) ** 2 + (p.y - y) ** 2
            if d < bd:
                best, bd = p, d
        return best

    def dist_to_players(self, x, y):
        if not self.players:
            return 1e9
        return min(math.hypot(p.x - x, p.y - y) for p in self.players)

    def respawn(self, p):
        x, y = self.spawn_point()
        p.x, p.y = x + self.rnd.uniform(-30, 30), y + self.rnd.uniform(-30, 30)
        p.alive = True
        p.hp = max(1.0, p.max_hp * .6)
        p.hunger = max(p.hunger, 45.0)
        p.sanity = max(p.sanity, 45.0)
        p.stamina = p.max_stamina
        p.invuln = 3.0
        p.dead_t = 0.0
        self.msg("%s возродился в деревне" % p.name)
        self.event("resp", p.pid, int(p.x), int(p.y))

    # ------------------------------------------------------------ время суток
    @property
    def phase(self):
        t = self.time % CYCLE
        if t < DAY_LEN:
            return "day"
        if t < DAY_LEN + DUSK_LEN:
            return "dusk"
        return "night"

    def darkness(self):
        """0 — светло, 1 — глухая ночь."""
        t = self.time % CYCLE
        if t < DAY_LEN:
            return 0.0
        if t < DAY_LEN + DUSK_LEN:
            return (t - DAY_LEN) / DUSK_LEN * .78
        k = (t - DAY_LEN - DUSK_LEN) / NIGHT_LEN
        return .78 if k < .85 else .78 * (1 - (k - .85) / .15)

    # ------------------------------------------------------------ NPC деревни
    def _spawn_village_npcs(self):
        lv = self.levels["overworld"]
        cx, cy = lv.w // 2, lv.h // 2
        rnd = self.rnd
        pen = lv.pen or (cx - 10, cy + 6, 9, 6)
        # у каждого жителя своё рабочее место: фермер у грядок, доярка у загона и т.д.
        homes = {"villager_farmer": (cx + 6, cy + 8), "villager_farmwife": (pen[0] + 4, pen[1] - 2),
                 "villager_merchant": (cx, cy - 3), "villager_baker": (cx + 3, cy + 4),
                 "villager_blacksmith": (cx + 4, cy + 1), "villager_carpenter": (cx + 2, cy + 1),
                 "villager_herbalist": (cx + 7, cy + 2), "villager_fisher": (cx - 6, cy - 2),
                 "villager_miner": (cx - 5, cy - 4), "villager_guard": (cx + 1, cy - 6),
                 "villager_elder": (cx - 2, cy + 5), "villager_mayor": (cx - 1, cy - 6),
                 "villager_child": (cx - 3, cy + 4)}
        for i, key in enumerate(data.VILLAGER_NPCS):
            hx, hy = homes.get(key, (cx + rnd.randint(-7, 7), cy + rnd.randint(-7, 7)))
            tx, ty = worldgen.free_spot_near(lv, hx, hy, 4, rnd)
            self.npcs.append(E.Npc(tx * TILE + 16, ty * TILE + 16, key))
        for i, key in enumerate(data.WIZARD_NPCS):
            ang = i / float(len(data.WIZARD_NPCS)) * math.tau
            tx = int(cx + math.cos(ang) * 12)
            ty = int(cy + math.sin(ang) * 12)
            tx, ty = worldgen.free_spot_near(lv, tx, ty, 3, rnd)
            self.npcs.append(E.Npc(tx * TILE + 16, ty * TILE + 16, key))

    def _spawn_pen_animals(self):
        """В загоне у спавна теперь реально живут коровы, свиньи, козы и куры."""
        if self.mirror:
            return
        lv = self.levels["overworld"]
        pen = lv.pen
        if not pen:
            return
        px, py, w, h = pen
        herd = [("farm_cow", 3), ("farm_pig", 2), ("farm_goat", 2), ("farm_chicken", 4),
                ("farm_duck", 2), ("farm_sheep", 2)]
        box = (px * TILE + TILE, py * TILE + TILE, (px + w - 1) * TILE, (py + h) * TILE)
        for (key, n) in herd:
            for _ in range(n):
                x = self.rnd.uniform(box[0] + 12, box[2] - 12)
                y = self.rnd.uniform(box[1] + 12, box[3] - 12)
                m = E.Mob(x, y, key, 1)
                m.pen = box
                m.penned = True
                self.mobs.append(m)

    # ------------------------------------------------------------ спавн мобов
    def spawn_wave(self, initial=False):
        lv = self.level
        budget = int((lv.mob_budget + 12 * (len(self.players) - 1)) * self.diff["budget"]) \
            - len([m for m in self.mobs if not getattr(m, "penned", False)])
        if budget <= 0:
            return
        anchor = self.rnd.choice(self.alive_players() or self.players)
        px, py = anchor.x, anchor.y
        night = self.phase == "night"
        cx, cy = lv.w // 2, lv.h // 2
        for _ in range(budget if initial else min(6, budget)):
            for _try in range(24):
                if initial:
                    ptx, pty = int(px // TILE), int(py // TILE)
                    tx = ptx + self.rnd.randint(-38, 38)
                    ty = pty + self.rnd.randint(-38, 38)
                    if not (0 <= tx < lv.w and 0 <= ty < lv.h):
                        continue
                    if math.hypot(tx - ptx, ty - pty) < 9:
                        continue
                else:
                    ang = self.rnd.uniform(0, math.tau)
                    dist = self.rnd.uniform(420, 700)
                    tx = int((px + math.cos(ang) * dist) // TILE)
                    ty = int((py + math.sin(ang) * dist) // TILE)
                if not lv.free(tx, ty):
                    continue
                b = lv.biome[ty][tx]
                pool = data.BIOME_MOBS.get(b, data.BIOME_MOBS["forest"])
                key = self.rnd.choice(pool)
                behav = data.MOBS[key][4]
                hostile = behav not in ("passive", "skittish")
                if self.cur == "overworld":
                    dist_c = math.hypot(tx - cx, ty - cy)
                    if hostile and dist_c < 22:      # деревню не трогаем
                        continue
                    if not hostile and dist_c > 40 and self.rnd.random() < .5:
                        continue
                if not hostile and night and self.rnd.random() < .6:
                    continue
                wx, wy = tx * TILE + 16, ty * TILE + 16
                if not initial and self.dist_to_players(wx, wy) < 360:
                    continue
                # чем дальше от деревни — тем злее и сильнее мобы
                lvl = 1 + int(lv.danger(tx, ty) * 8)
                m = E.Mob(wx, wy, key, lvl)
                m.max_hp *= self.diff["mob_hp"]
                m.hp = m.max_hp
                m.dmg *= self.diff["mob_dmg"]
                self.mobs.append(m)
                break
        # ночные тени при низком рассудке
        if night and anchor.sanity < 45 and self.rnd.random() < .4:
            ang = self.rnd.uniform(0, math.tau)
            self.mobs.append(E.Mob(px + math.cos(ang) * 300, py + math.sin(ang) * 300, "any_ghost",
                                   2))

    def village_foes(self):
        """Враждебные мобы рядом с деревней — считаем один раз за кадр, а не на каждого NPC."""
        return self._foes

    def _rebuild_foes(self):
        lv = self.levels["overworld"]
        cx, cy = lv.center
        vx, vy = cx * TILE, cy * TILE
        out = []
        if self.cur == "overworld":
            for m in self.mobs:
                if not m.alive or m.behav in ("passive", "skittish") or getattr(m, "penned", False):
                    continue
                if abs(m.x - vx) < 1100 and abs(m.y - vy) < 1100:
                    out.append(m)
        self._foes = out

    def mob_target(self, m):
        """Цель моба: ближайший живой игрок или житель деревни (мобы нападают и на NPC).
        Пересчитываем не каждый кадр — иначе на сотне мобов это съедает FPS."""
        tgt = getattr(m, "_tgt", None)
        if tgt is not None and getattr(tgt, "alive", False) and m._tgt_t > 0:
            return tgt
        m._tgt_t = self.rnd.uniform(.25, .45)
        best = self.nearest_player(m.x, m.y)
        bd = math.hypot(best.x - m.x, best.y - m.y) if best else 1e18
        if m.behav not in ("passive", "skittish") and self.cur == "overworld":
            for npc in self._foe_npcs:
                d = math.hypot(npc.x - m.x, npc.y - m.y)
                if d < bd and d < max(260.0, m.aggro):
                    best, bd = npc, d
        m._tgt = best
        return best or (self.players[0] if self.players else None)

    def try_activate_boss(self):
        lv = self.level
        for (key, tx, ty) in lv.boss_spots:
            tag = (self.cur, key, tx, ty)
            if tag in self.spawned_bosses:
                continue
            wx, wy = tx * TILE + 16, ty * TILE + 16
            if self.dist_to_players(wx, wy) < 420:
                self.spawned_bosses.add(tag)
                boss = E.Boss(wx, wy, key)
                self.mobs.append(boss)
                self.active_boss = boss
                self.msg("!!! %s пробуждается !!!" % boss.name)
                self.shake(1.2)
                return boss
        return None

    # ------------------------------------------------------------ коллизии
    def solid_at_px(self, x, y):
        lv = self.level
        return lv.is_solid_at(int(x // TILE), int(y // TILE))

    def move_entity(self, ent, vx, vy, dt):
        r = ent.r
        nx = ent.x + vx * dt
        if not (self.solid_at_px(nx - r * .6, ent.y) or self.solid_at_px(nx + r * .6, ent.y)):
            ent.x = nx
        ny = ent.y + vy * dt
        if not (self.solid_at_px(ent.x, ny - r * .3) or self.solid_at_px(ent.x, ny + r * .6)):
            ent.y = ny
        lv = self.level
        ent.x = max(8, min(lv.w * TILE - 8, ent.x))
        ent.y = max(8, min(lv.h * TILE - 8, ent.y))

    # ------------------------------------------------------------ основной апдейт
    def update_player(self, p, dt):
        """Движение, анимация и «жизненные показатели» одного игрока."""
        if not p.alive:
            if self.multiplayer:
                if p.dead_t <= 0:
                    p.dead_t = RESPAWN_TIME
                    p.deaths += 1
                    self.msg("%s погиб. Возрождение через %d с." % (p.name, int(RESPAWN_TIME)))
                    self.event("die", p.pid)
                else:
                    p.dead_t -= dt
                    if p.dead_t <= 0:
                        self.respawn(p)
            elif not self.game_over:
                self.game_over = True
                self.msg("Ты погиб... Нажми R, чтобы начать заново.")
            return
        mx, my = getattr(p, "input", (0, 0))
        sprint = getattr(p, "sprint", False)
        n = math.hypot(mx, my)
        speed = p.speed * (1.55 if (sprint and p.stamina > 1) else 1.0)
        if sprint and n:
            p.stamina = max(0.0, p.stamina - dt * 26)
        if n:
            mx, my = mx / n, my / n
            p.dirn, p.flip = E.dir_from_vec(mx, my, p.dirn, p.flip)
            self.move_entity(p, mx * speed, my * speed, dt)
        near_light = self.near_light(p.x, p.y)
        monsters_near = any(m.behav not in ("passive", "skittish")
                            and math.hypot(m.x - p.x, m.y - p.y) < 150 for m in self.mobs)
        p.animate(dt, n > 0, p.attacking > 0)
        p.update(dt, self.phase == "night", near_light, monsters_near)
        if not p.alive:
            self.update_player(p, 0.0)          # сразу оформим смерть

    def update(self, dt, keys_move=(0, 0), sprint=False):
        if self.paused or self.game_over:
            return
        self.time += dt
        prev_day = self.day
        self.day = 1 + int(self.time // CYCLE)
        if self.day != prev_day:
            self.msg("День %d. Ты выжил ещё одну ночь." % self.day)

        # ---- игроки ----
        self.player.input = keys_move
        self.player.sprint = sprint
        for p in list(self.players):
            self.update_player(p, dt)
        p = self.player

        # ---- мобы ----
        self._rebuild_foes()
        self._foe_npcs = [n for n in self.npcs if n.alive] if self.cur == "overworld" else []
        for m in list(self.mobs):
            if not m.alive:
                self.kill_mob(m)
                continue
            d_pl = self.dist_to_players(m.x, m.y)
            if d_pl > 1400 and not m.is_boss:
                self.mobs.remove(m)
                continue
            # далёкие мобы «спят»: логику не крутим, пока игрок их не видит
            if d_pl > 950 and not m.is_boss and not getattr(m, "penned", False):
                if not any(abs(m.x - n.x) < 400 and abs(m.y - n.y) < 400 for n in self._foe_npcs):
                    continue
            m._tgt_t = getattr(m, "_tgt_t", 0.0) - dt
            target = self.mob_target(m)
            vx, vy = m.think(dt, target, self)
            self.move_entity(m, vx, vy, dt)
            if getattr(m, "pen", None):          # скот не выходит из загона
                x0, y0, x1, y1 = m.pen
                m.x = min(max(m.x, x0), x1)
                m.y = min(max(m.y, y0), y1)

        # ---- NPC: работают, торгуют и защищают деревню ----
        for npc in self.npcs:
            if self.cur != "overworld":
                break
            if not npc.alive:
                npc.dead_t -= dt
                if npc.dead_t <= 0:
                    npc.revive()
                    self.msg("%s снова на ногах" % npc.title)
                continue
            if self.dist_to_players(npc.x, npc.y) < 1100:
                vx, vy = npc.think(dt, self)
                self.move_entity(npc, vx, vy, dt)

        # ---- снаряды ----
        for pr in list(self.projectiles):
            pr.update(dt)
            if not pr.alive or self.solid_at_px(pr.x, pr.y):
                if pr in self.projectiles:
                    self.projectiles.remove(pr)
                continue
            if pr.owner == "player":
                for m in self.mobs:
                    if math.hypot(m.x - pr.x, m.y - pr.y) < m.r + pr.r + 4:
                        self.hit_mob(m, pr.dmg, pr.element, self.player_by_pid(pr.pid))
                        if pr.pierce > 0:
                            pr.pierce -= 1
                        else:
                            pr.alive = False
                        break
            else:
                for tgt in self.alive_players():
                    if math.hypot(tgt.x - pr.x, tgt.y - pr.y) < tgt.r + pr.r + 3:
                        if tgt.hurt(pr.dmg):
                            self.float_text(tgt.x, tgt.y - 20, "-%d" % int(pr.dmg),
                                            (255, 120, 120))
                        pr.alive = False
                        break
            if not pr.alive and pr in self.projectiles:
                self.projectiles.remove(pr)

        # ---- дроп ----
        for d in list(self.drops):
            d.update(dt)
            if d.t < getattr(d, "delay", 0.0):
                continue
            taker = self.nearest_player(d.x, d.y)
            if taker and math.hypot(d.x - taker.x, d.y - taker.y) < 26:
                got = taker.give(d.item, d.count)
                if got:
                    if d.item == "coin":
                        taker.coins_earned += got
                    self.float_text(taker.x, taker.y - 26,
                                    "+%d %s" % (got, data.item_name(d.item)), (200, 255, 200),
                                    pl=taker)
                    d.count -= got
                    if d.count <= 0:
                        self.drops.remove(d)
                else:
                    self.msg("Инвентарь полон!", pl=taker)
        # ---- грядки ----
        farm_k = max(pl.spec.get("farm", 1.0) for pl in self.players)
        for st in self.plots():
            if st.data.get("crop"):
                crop = data.CROPS[st.data["crop"]]
                rate = farm_k * (1.6 if st.data.get("watered") else 1.0)
                st.data["t"] += dt * rate
                stg = min(3, int(st.data["t"] / (crop["time"] / 4.0)))
                st.data["stage"] = stg
                if st.data["t"] > crop["time"] * .5:
                    st.data["watered"] = False

        # ---- служебное ----
        self.update_cosmetics(dt)
        if self.active_boss and (not self.active_boss.alive or
                                 self.dist_to_players(self.active_boss.x,
                                                      self.active_boss.y) > 900):
            self.active_boss = None
        if self.active_boss is None:
            self.try_activate_boss()
        if self.rnd.random() < dt * .55:
            self.spawn_wave()
        self.music = self.desired_music()

    def update_cosmetics(self, dt):
        """Всплывающий текст, сообщения, тряска — то, что нужно и клиенту-зеркалу."""
        for f in list(self.floating):
            f[3] -= dt
            f[1] -= dt * 18
            if f[3] <= 0:
                self.floating.remove(f)
        for m in list(self.messages):
            m[1] -= dt
            if m[1] <= 0:
                self.messages.remove(m)
        self.screen_shake = max(0.0, self.screen_shake - dt * 2)

    def update_mirror(self, dt):
        """Апдейт клиентского зеркала: только косметика, всё остальное — с сервера."""
        self.update_cosmetics(dt)
        for d in self.drops:
            d.t += dt
        if self.cur == "overworld":
            for npc in self.npcs:
                if self.dist_to_players(npc.x, npc.y) < 900:
                    vx, vy = npc.think(dt)
                    self.move_entity(npc, vx, vy, dt)
        self.music = self.desired_music()

    def desired_music(self):
        if self.active_boss and self.active_boss.alive:
            return self.active_boss.key
        return data.BIOMES[self.biome]["music"]

    # ------------------------------------------------------------ свет
    def static_lights(self):
        """Свет от построек — тяжёлый обход статиков, поэтому кэшируем."""
        if self._lights_t < 0 or self._dirty:
            out = []
            for s in self.level.statics.values():
                if s.sprite.endswith("campfire") or s.sprite.endswith("torch_stand"):
                    out.append((s.x, s.y, 190))
                elif s.kind == "crystal":
                    out.append((s.x, s.y, 90))
            self._lights = out
            self._lights_t = self.time
            self._dirty = False
        return self._lights

    def light_sources(self):
        """[(x, y, радиус)] — костры, факелы, кристаллы и предметы в руках игроков."""
        out = list(self.static_lights())
        for p in self.players:
            st = data.item_stats(p.held) if p.held else {}
            if st.get("light"):
                out.append((p.x, p.y, st["light"]))
        return out

    def plots(self, level=None):
        """Список грядок текущего уровня (кэш: раньше обходили все статики каждый кадр)."""
        name = level or self.cur
        cached = self._plots.get(name)
        if cached is None or self._dirty:
            lv = self.levels.get(name)
            cached = [st for st in lv.statics.values() if st.kind == "plot"] if lv else []
            self._plots[name] = cached
        return cached

    def invalidate_caches(self):
        self._dirty = True
        self._plots.pop(self.cur, None)

    def near_light(self, x, y):
        for (lx, ly, r) in self.light_sources():
            if math.hypot(lx - x, ly - y) < r:
                return True
        return False

    # ------------------------------------------------------------ бой
    def spawn_projectile(self, x, y, dx, dy, dmg, owner="player", element="arcane", speed=280,
                         pierce=0, pid=0):
        pr = E.Projectile(x, y, dx, dy, dmg, owner, element, speed, pierce)
        pr.pid = pid
        self.projectiles.append(pr)
        return pr

    def hit_mob(self, m, dmg, element=None, by=None):
        p = by if by is not None else self.player
        m.last_hit_by = p
        dmg *= p.spec.get("magic", 1.0) if element not in (None, "physical") else 1.0
        if element == "fire":
            m.burn = 3.0
        elif element == "frost":
            m.slow = 2.5
        elif element == "poison":
            m.poison = 4.0
        killed = m.damage(dmg)
        self.float_text(m.x, m.y - 18, str(int(dmg)))
        if killed:
            self.kill_mob(m, p)
        return killed

    def kill_mob(self, m, by=None):
        if m in self.mobs:
            self.mobs.remove(m)
        p = by if by is not None else getattr(m, "last_hit_by", None)
        for (item, n) in roll(m.drop, self.rnd):
            self.drops.append(E.Drop(m.x, m.y, item, n))
        if p is not None:
            p.add_xp(m.xp)
        if getattr(m, "is_boss", False):
            if p is not None:
                p.stats["bosses"] += 1
            self.msg("%s повержен! Получен осколок ключа." % m.name)
            self.shake(1.0)
            if m is self.active_boss:
                self.active_boss = None
        elif p is not None:
            p.stats["mobs"] += 1

    def player_attack(self, pl=None):
        """Удар/выстрел в сторону взгляда. Возвращает True, если действие произошло."""
        p = pl or self.player
        if p.cool > 0 or not p.alive:
            return False
        st = p.held_stats()
        kind = data.item_type(p.held) if p.held else "hand"
        dmg = st.get("dmg", 6) * p.spec.get("melee", 1.0)
        rng = st.get("range", 30)
        spd = st.get("speed", 1.4)
        p.cool = 1.0 / max(.35, spd)
        p.attacking = .22
        dx, dy = self.facing_vec(p)

        if kind in ("staff", "ranged"):
            mana = st.get("mana", 0)
            if mana and p.mana < mana:
                self.msg("Не хватает маны", pl=p)
                return False
            p.mana -= mana
            if st.get("cost_hp"):
                p.hp = max(1, p.hp - st["cost_hp"])
            dmg = st.get("dmg", 10) * (p.spec.get("magic", 1.0) if kind == "staff" else 1.0)
            self.spawn_projectile(p.x + dx * 14, p.y + dy * 14, dx, dy, dmg, "player",
                                  st.get("element", "arrow" if kind == "ranged" else "arcane"),
                                  260 if kind == "staff" else 320, st.get("pierce", 0),
                                  pid=p.pid)
            if st.get("heal"):
                p.heal(st["heal"])
            return True

        # ---- ближний бой: мобы + добыча ресурсов ----
        hit_any = False
        for m in list(self.mobs):
            vx, vy = m.x - p.x, m.y - p.y
            d = math.hypot(vx, vy)
            if d <= rng + m.r and (vx * dx + vy * dy) > -d * .25:
                self.hit_mob(m, dmg, st.get("element", "physical"), p)
                if st.get("lifesteal"):
                    p.heal(st["lifesteal"])
                hit_any = True
        tool = st.get("tool", "hand")
        tx, ty = int((p.x + dx * 26) // TILE), int((p.y + dy * 26) // TILE)
        for (cx, cy) in ((tx, ty), (int(p.x // TILE), int(p.y // TILE))):
            st_obj = self.level.statics.get((cx, cy))
            if st_obj and self.harvest(st_obj, tool, dmg, p):
                hit_any = True
                break
        return True if hit_any else True

    def facing_vec(self, pl=None):
        p = pl or self.player
        if p.dirn == "side":
            return (-1.0, 0.0) if p.flip else (1.0, 0.0)
        return (0.0, 1.0) if p.dirn == "front" else (0.0, -1.0)

    # ------------------------------------------------------------ правки мира
    def mark_static(self, tx, ty, level=None):
        """Фиксирует изменение статика: в журнал (сохранения, поздние гости) и в события."""
        self._dirty = True
        if self.mirror:
            return
        lvname = level or self.cur
        lv = self.levels.get(lvname)
        st = lv.statics.get((tx, ty)) if lv else None
        d = st.to_dict() if st else None
        self.static_log.setdefault(lvname, {})[(tx, ty)] = d
        if self.multiplayer:
            self.event("st", lvname, tx, ty, d)

    def apply_static(self, lvname, tx, ty, d):
        """Применяет правку статика (с сервера или из сохранения)."""
        self._dirty = True
        lv = self.levels.get(lvname)
        if lv is None:
            return
        if d is None:
            lv.statics.pop((tx, ty), None)
        else:
            lv.statics[(tx, ty)] = Static(d["kind"], d["sprite"], d["tx"], d["ty"], d["hp"],
                                          d["solid"], d["data"])

    def harvest(self, st, tool, dmg, pl=None):
        """Рубка/копка объектов. Возвращает True, если объект получил урон."""
        p = pl or self.player
        if st.kind in ("chest", "building", "workbench", "anvil", "alchemy", "pot", "campfire",
                       "cave_entrance", "ladder_up", "gate", "plot"):
            return False
        need = st.data.get("tool", "hand")
        if need in ("axe", "pick") and tool != need:
            dmg *= .25
            if dmg < 1:
                self.msg("Нужен %s" % ("топор" if need == "axe" else "кирка"), pl=p)
                return False
        st.hp -= dmg
        self.float_text(st.x, st.y - 10, str(int(dmg)), (220, 220, 255))
        if st.hp <= 0:
            for (item, n) in roll(st.data.get("drops", []), self.rnd):
                self.drops.append(E.Drop(st.x, st.y, item, n))
            p.stats["harvested"] += 1
            del self.level.statics[(st.tx, st.ty)]
            rem = st.data.get("remains")
            if rem:
                self.level.add(worldgen._static_for_prop(rem, st.tx, st.ty))
            self.mark_static(st.tx, st.ty)
        return True

    # ------------------------------------------------------------ взаимодействие
    def interactable(self, pl=None):
        """Ближайший объект/NPC/животное для действия E."""
        p = pl or self.player
        best, bd = None, 999
        lv = self.level
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                st = lv.statics.get((ptx + dx, pty + dy))
                if not st:
                    continue
                d = math.hypot(st.x - p.x, st.y - p.y)
                if d < 46 and d < bd and st.kind in ("chest", "workbench", "anvil", "alchemy",
                                                     "pot", "campfire", "cave_entrance",
                                                     "ladder_up", "plot", "gate", "sign",
                                                     "market"):
                    best, bd = ("static", st), d
        for npc in self.npcs:
            if not npc.alive:
                continue
            d = math.hypot(npc.x - p.x, npc.y - p.y)
            if d < 46 and d < bd:
                best, bd = ("npc", npc), d
        for m in self.mobs:
            if m.extra and math.hypot(m.x - p.x, m.y - p.y) < 40:
                d = math.hypot(m.x - p.x, m.y - p.y)
                if d < bd:
                    best, bd = ("animal", m), d
        return best

    def interact(self, pl=None):
        """Возвращает ('ui', вид) если нужно открыть окно, иначе None."""
        p = pl or self.player
        it = self.interactable(p)
        if not it:
            self.msg("Рядом нечего использовать", pl=p)
            return None
        kind, obj = it
        if kind == "npc":
            shop = data.shop_for(obj.key)
            self.msg("%s: %s" % (obj.title, obj.talk()), pl=p)
            if shop:
                return ("ui", "shop:" + obj.key)
            return None
        if kind == "animal":
            prod = obj.extra
            if "milk" in prod and p.count("bucket") >= 0:
                if obj.produce_t <= 0:
                    p.give("milk", 1)
                    obj.produce_t = 45
                    self.msg("Надоено молоко", pl=p)
                else:
                    self.msg("Животное ещё не готово (%ds)" % int(obj.produce_t), pl=p)
            elif "egg" in prod:
                if obj.produce_t <= 0:
                    p.give("egg", 1)
                    obj.produce_t = 40
                    self.msg("Собрано яйцо", pl=p)
                else:
                    self.msg("Яиц пока нет (%ds)" % int(obj.produce_t), pl=p)
            return None
        st = obj
        if st.kind == "sign":
            self.sign_edit = (self.cur, st.tx, st.ty)
            return ("ui", "sign:%d,%d" % (st.tx, st.ty))
        if st.kind == "market":
            stock = sum(sum(v.values()) for v in self.shop_stock.values())
            self.msg("Прилавок деревни: товаров %d, в казне %d монет"
                     % (stock, self.village_coins), pl=p)
            return None
        if st.kind == "chest":
            if st.data.get("locked"):
                key = st.data.get("key", "key_diamond")
                if p.count(key) > 0:
                    p.take(key, 1)
                    st.data["locked"] = False
                    self.msg("Замок открыт %s!" % data.item_name(key), pl=p)
                else:
                    self.msg("Заперто. Нужен %s (скуй из 3 осколков боссов на наковальне)"
                             % data.item_name(key), pl=p)
                    return None
            if not st.data.get("opened"):
                st.data["opened"] = True
                if not st.sprite.endswith("_open"):
                    st.sprite += "_open"
                loot = roll(data.LOOT_TABLES[st.data.get("loot", "wood")], self.rnd)
                for (item, n) in loot:
                    self.drops.append(E.Drop(st.x, st.y + 10, item, n))
                self.msg("Сундук открыт: %d предметов" % len(loot), pl=p)
                self.mark_static(st.tx, st.ty)
            else:
                self.msg("Сундук уже пуст", pl=p)
            return None
        if st.kind in ("workbench", "anvil", "alchemy", "pot", "campfire"):
            return ("ui", "craft:" + st.kind)
        if st.kind == "cave_entrance":
            self.enter_cave(st.data.get("cave", 0), p)
            return None
        if st.kind == "ladder_up":
            self.leave_cave(p)
            return None
        if st.kind == "gate":
            st.solid = not st.solid
            self.msg("Калитка %s" % ("закрыта" if st.solid else "открыта"))
            self.mark_static(st.tx, st.ty)
            return None
        if st.kind == "plot":
            return self.use_plot(st, p)
        return None

    def use_plot(self, st, pl=None):
        p = pl or self.player
        crop = st.data.get("crop")
        if crop and st.data.get("stage", 0) >= 3:
            item, n = data.CROPS[crop]["yield"]
            p.give(item, n)
            p.give(data.CROPS[crop]["seed"], 1 if self.rnd.random() < .5 else 0)
            st.data.update(crop=None, stage=0, t=0.0)
            self.msg("Собрано: %s x%d" % (data.item_name(item), n), pl=p)
            self.mark_static(st.tx, st.ty)
            return None
        if crop:
            if p.held == "watering_can" or p.count("bucket"):
                st.data["watered"] = True
                self.msg("Полито — растёт быстрее", pl=p)
                self.mark_static(st.tx, st.ty)
            else:
                self.msg("Растёт: стадия %d/3" % st.data.get("stage", 0), pl=p)
            return None
        held = p.held
        if held and data.item_type(held) == "seed":
            p.take(held, 1)
            st.data.update(crop=data.item_stats(held)["crop"], stage=0, t=0.0, watered=False)
            self.msg("Посажено: %s" % data.item_name(held), pl=p)
            self.mark_static(st.tx, st.ty)
        else:
            self.msg("Возьми семена в руку (цифры 1-9 — выбор слота)", pl=p)
        return None

    # ------------------------------------------------------------ выброс предметов
    def drop_item(self, p, item=None, count=1):
        """Выбросить предмет на землю (потом можно поднять обратно)."""
        item = item or p.held
        if not item:
            return 0
        have = p.count(item)
        n = min(count, have)
        if n <= 0 or not p.take(item, n):
            return 0
        dx, dy = self.facing_vec(p)
        d = E.Drop(p.x + dx * 22, p.y + dy * 22 + 4, item, n, delay=1.2)
        d.vx, d.vy = dx * 40, dy * 40
        self.drops.append(d)
        self.msg("Выброшено: %s x%d" % (data.item_name(item), n), pl=p)
        return n

    # ------------------------------------------------------------ торговля
    def shop_price(self, npc_key, item, mode="buy"):
        shop = data.shop_for(npc_key)
        if not shop:
            return None
        for (it, price) in shop.get(mode, []):
            if it == item:
                return price
        return None

    def shop_lines(self, npc_key):
        """Что продаёт NPC: базовый ассортимент + то, что он сам вырастил и надоил."""
        shop = data.shop_for(npc_key) or {"buy": [], "sell": []}
        buy = list(shop.get("buy", []))
        stock = self.shop_stock.get(npc_key, {})
        for item, n in sorted(stock.items()):
            if n > 0 and not any(it == item for (it, _pr) in buy):
                base = self.shop_price(npc_key, item, "sell") or 6
                buy.append((item, max(2, int(base * 1.8))))
        return buy, list(shop.get("sell", []))

    def buy(self, npc_key, item, pl=None):
        p = pl or self.player
        price = self.shop_price(npc_key, item, "buy")
        if price is None:
            stock = self.shop_stock.get(npc_key, {})
            if stock.get(item, 0) > 0:
                base = self.shop_price(npc_key, item, "sell") or 6
                price = max(2, int(base * 1.8))
        if price is None:
            self.msg("Этого тут не купить", pl=p)
            return False
        if p.count("coin") < price:
            self.msg("Не хватает монет: нужно %d" % price, pl=p)
            return False
        if not p.give(item, 1):
            self.msg("Инвентарь полон", pl=p)
            return False
        p.take("coin", price)
        stock = self.shop_stock.get(npc_key)
        if stock and stock.get(item, 0) > 0:
            stock[item] -= 1
        self.village_coins += price
        self.msg("Куплено: %s за %d монет" % (data.item_name(item), price), pl=p)
        return True

    def sell(self, npc_key, item, pl=None):
        p = pl or self.player
        price = self.shop_price(npc_key, item, "sell")
        if price is None:
            self.msg("Это здесь не скупают", pl=p)
            return False
        if p.count(item) <= 0:
            self.msg("Нечего продавать", pl=p)
            return False
        p.take(item, 1)
        p.give("coin", price)
        p.coins_earned += price
        self.msg("Продано: %s за %d монет" % (data.item_name(item), price), pl=p)
        return True

    # ------------------------------------------------------------ таблички
    def set_sign_text(self, tx, ty, text, pl=None):
        st = self.level.statics.get((tx, ty))
        if not st or st.kind != "sign":
            return False
        st.data["text"] = (text or "")[:48]
        self.mark_static(tx, ty)
        self.msg("Надпись обновлена", pl=pl)
        return True

    # ------------------------------------------------------------ работа NPC
    def free_plot_for(self, npc):
        """Ближайшая грядка, где фермеру есть работа: посадить или собрать урожай."""
        best, bd = None, 1e18
        for st in self.plots():
            crop = st.data.get("crop")
            ripe = bool(crop) and st.data.get("stage", 0) >= 3
            if crop and not ripe:
                continue
            d = (st.x - npc.x) ** 2 + (st.y - npc.y) ** 2
            if d < bd:
                best, bd = st, d
        return best

    def market_spot(self, npc):
        lv = self.levels["overworld"]
        if not lv.market:
            return None
        tx, ty = min(lv.market,
                     key=lambda m: (m[0] * TILE - npc.x) ** 2 + (m[1] * TILE - npc.y) ** 2)
        return (tx * TILE + 16, ty * TILE + 44)

    def penned_animals(self):
        return [m for m in self.mobs if getattr(m, "penned", False) and m.alive]

    def npc_sell_carry(self, npc):
        """NPC донёс товар до прилавка: пополняет ассортимент лавки и казну деревни."""
        total = 0
        stock = self.shop_stock.setdefault(npc.key, {})
        for item, n in npc.carry.items():
            stock[item] = stock.get(item, 0) + n
            self.village_coins += n * 3
            total += n
        if total:
            self.float_text(npc.x, npc.y - 26, "+%d товара" % total, (255, 236, 160))
        npc.carry = {}
        return total

    # ------------------------------------------------------------ постройка
    def place_target(self, pl=None, orient=None):
        """Куда встанет постройка: (tx, ty, можно_ли, спрайт) — для превью установки."""
        p = pl or self.player
        held = p.held
        if not held or data.item_type(held) != "place":
            return None
        dx, dy = self.facing_vec(p)
        tx, ty = int((p.x + dx * TILE) // TILE), int((p.y + dy * TILE) // TILE)
        spr = self.place_sprite(held, orient if orient is not None else getattr(p, "orient", 0))
        return (tx, ty, self.level.free(tx, ty), spr)

    @staticmethod
    def place_sprite(held, orient=0):
        """Спрайт с учётом поворота: забор и стены можно ставить боком."""
        spr = data.item_sprite(held)
        obj = data.item_stats(held).get("obj")
        if obj == "fence":
            return "buildings/fence_v" if orient % 2 else "buildings/fence_h"
        return spr

    def place_held(self, pl=None, orient=None):
        p = pl or self.player
        held = p.held
        if not held or data.item_type(held) != "place":
            return False
        if orient is None:
            orient = getattr(p, "orient", 0)
        dx, dy = self.facing_vec(p)
        tx, ty = int((p.x + dx * TILE) // TILE), int((p.y + dy * TILE) // TILE)
        lv = self.level
        if not lv.free(tx, ty):
            self.msg("Здесь занято", pl=p)
            return False
        obj = data.item_stats(held)["obj"]
        spr = self.place_sprite(held, orient)
        kind_map = {"workbench": "workbench", "anvil": "anvil", "alchemy": "alchemy", "pot": "pot",
                    "campfire": "campfire", "chest": "chest", "fence": "wall", "gate": "gate",
                    "torch_stand": "building", "bed": "building", "scarecrow": "building",
                    "plot": "plot", "wall_wood": "wall", "wall_stone": "wall", "silo": "building",
                    "barn": "building", "well": "building", "sign": "sign", "trough": "trough",
                    "market": "market"}
        kind = kind_map.get(obj, "building")
        solid = kind in ("wall", "chest", "building", "market")
        extra = {}
        if kind == "chest":
            extra = {"loot": "wood", "opened": True, "locked": False}
        if kind == "plot":
            extra = {"crop": None, "stage": 0, "t": 0.0, "watered": False}
        if kind == "sign":
            extra = {"text": ""}
        if obj == "fence":
            extra = {"orient": orient % 2}
        lv.add(Static(kind, spr, tx, ty, 60, solid, extra))
        if kind == "market" and (tx, ty) not in lv.market:
            lv.market.append((tx, ty))
        p.take(held, 1)
        self.msg("Поставлено: %s" % data.item_name(held), pl=p)
        self.mark_static(tx, ty)
        return True

    # ------------------------------------------------------------ крафт
    def recipes_for(self, station):
        out = []
        for (res, n, ing, st) in data.RECIPES:
            if st == station or (station in ("pot", "campfire") and st == "campfire"):
                out.append((res, n, ing, st))
        return out

    def can_craft(self, ing, pl=None):
        p = pl or self.player
        return all(p.count(k) >= v for k, v in ing.items())

    def craft(self, recipe, pl=None):
        p = pl or self.player
        res, n, ing, st = recipe
        if not self.can_craft(ing, p):
            self.msg("Не хватает материалов", pl=p)
            return False
        for k, v in ing.items():
            p.take(k, v)
        got = p.give(res, n)
        p.stats["crafted"] += 1
        self.msg("Создано: %s x%d" % (data.item_name(res), got), pl=p)
        return True

    # ------------------------------------------------------------ переходы
    def ensure_level(self, name):
        """Гарантирует наличие уровня (в т.ч. на клиенте — генерим по сиду)."""
        if name in self.levels:
            return self.levels[name]
        if name.startswith("cave"):
            index = int(name[4:])
            self.levels[name] = worldgen.gen_cave(self.seed, index, depth=1 + index)
        else:
            self.levels[name] = worldgen.gen_overworld(self.seed)
        for (tx, ty), d in self.static_log.get(name, {}).items():
            self.apply_static(name, tx, ty, d)
        return self.levels[name]

    def switch_level(self, name, keep_pos=False):
        """Переносит всю компанию на другой уровень."""
        self.ensure_level(name)
        prev = self.cur
        self.cur = name
        if not keep_pos:
            sx, sy = self.level.spawn
            for i, p in enumerate(self.players):
                ang = i / float(max(1, len(self.players))) * math.tau
                p.x = sx * TILE + 16 + math.cos(ang) * (0 if i == 0 else 26)
                p.y = sy * TILE + 16 + math.sin(ang) * (0 if i == 0 else 26)
        self.mobs = []
        self.projectiles = []
        self.drops = []
        self.active_boss = None
        return prev

    def enter_cave(self, index, pl=None):
        key = "cave%d" % index
        self.return_pos = (self.player.x, self.player.y)
        self.switch_level(key)
        if not self.mirror:
            self.spawn_wave(initial=True)
        self.msg("Компания спускается в пещеру %d. Возьмите факелы!" % (index + 1))
        self.event("lvl", self.cur, [[p.pid, int(p.x), int(p.y)] for p in self.players])

    def leave_cave(self, pl=None):
        ret = getattr(self, "return_pos", None)
        self.switch_level("overworld", keep_pos=bool(ret))
        if ret:
            for i, p in enumerate(self.players):
                ang = i / float(max(1, len(self.players))) * math.tau
                p.x = ret[0] + (0 if i == 0 else math.cos(ang) * 26)
                p.y = ret[1] + (0 if i == 0 else math.sin(ang) * 26)
        if not self.mirror:
            self.spawn_wave(initial=True)
        self.msg("Компания выбралась на поверхность.")
        self.event("lvl", self.cur, [[p.pid, int(p.x), int(p.y)] for p in self.players])

    def use_held(self, pl=None):
        """Съесть/выпить или поставить постройку."""
        p = pl or self.player
        held = p.held
        if not held:
            return False
        t = data.item_type(held)
        if t in ("food", "potion"):
            p.eat(held)
            p.take(held, 1)
            self.msg("Съедено: %s" % data.item_name(held), pl=p)
            return True
        if t == "place":
            return self.place_held(p)
        if t == "seed":
            it = self.interactable(p)
            if it and it[0] == "static" and it[1].kind == "plot":
                return self.use_plot(it[1], p) is None
            self.msg("Нужна грядка (скрафти 'Грядка')", pl=p)
        return False
