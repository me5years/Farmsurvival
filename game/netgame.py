# -*- coding: utf-8 -*-
"""Кооператив по локальной сети.

Модель простая и надёжная: **хост авторитетен**.
  * хост крутит настоящий World и рассылает снапшоты 20 раз в секунду;
  * клиент генерирует тот же мир по сиду (генерация детерминирована), поэтому
    по сети летят только сущности и правки мира — пара килобайт на тик;
  * клиент шлёт хосту ввод и действия, локально предсказывая своё движение.
"""
import math
import time

from game import data, entities as E, net, worldgen
from game.world import World, CYCLE
from game.worldgen import TILE

PROTOCOL = 1
SNAP_HZ = 20.0
INPUT_HZ = 30.0
DIRS = ("front", "back", "side")
ANIMS = ("idle", "walk", "attack")


def _di(d):
    return DIRS.index(d) if d in DIRS else 0


def _ai(a):
    return ANIMS.index(a) if a in ANIMS else 0


# =========================================================================== хост
class HostSession(object):
    """Сервер: раздаёт мир, принимает ввод, рассылает состояние."""

    def __init__(self, world, server_name="LAN-игра", port=net.DEFAULT_PORT, max_players=8):
        self.world = world
        self.world.multiplayer = True
        self.server = net.LanServer(server_name, port, max_players, info_cb=self._info)
        self.port = self.server.start()
        self.clients = {}                 # cid -> {"player":Player,"name":..,"ready":bool}
        self._acc = 0.0
        self._nid = 1
        self.log = []                     # последние события для интерфейса

    # ---- служебное ----
    def _info(self):
        return {"day": self.world.day, "seed": self.world.seed,
                "players": len(self.clients) + 1}

    def nid(self):
        self._nid += 1
        return self._nid

    @property
    def player_count(self):
        return len(self.clients) + 1

    def stop(self):
        try:
            self.server.broadcast({"t": "bye", "why": "Хост завершил игру"})
            time.sleep(.05)
        except Exception:
            pass
        self.server.stop()

    # ---- основной цикл ----
    def pump(self, dt):
        self._handle_messages()
        events = self.world.events
        if events:
            self.server.broadcast({"t": "ev", "e": events})
            self.world.events = []
        self._acc += dt
        if self._acc >= 1.0 / SNAP_HZ:
            self._acc = 0.0
            self._send_snapshots()

    def _handle_messages(self):
        w = self.world
        for cid, msg in self.server.poll():
            t = msg.get("t")
            if t == "_connect":
                self.clients[cid] = {"player": None, "name": "Гость", "addr": msg.get("addr")}
            elif t == "_disconnect":
                c = self.clients.pop(cid, None)
                if c and c["player"] is not None:
                    w.remove_player(c["player"])
            elif t == "hello":
                self._on_hello(cid, msg)
            elif t == "in":
                self._on_input(cid, msg)
            elif t == "act":
                self._on_action(cid, msg)
            elif t == "ping":
                self.server.send(cid, {"t": "pong", "ts": msg.get("ts")})

    def _on_hello(self, cid, msg):
        c = self.clients.get(cid)
        if c is None:                       # страховка от гонки с "_connect"
            c = self.clients[cid] = {"player": None, "name": "Гость", "addr": "?"}
        if c.get("player") is not None:
            return
        w = self.world
        name = (msg.get("name") or "Гость")[:16]
        kind = msg.get("kind") if msg.get("kind") in data.PLAYERS else "player_hero"
        if msg.get("ver") != PROTOCOL:
            self.server.send(cid, {"t": "bye", "why": "Разные версии игры"})
            self.server.kick(cid)
            return
        p = w.add_player(kind, name)
        c["player"], c["name"] = p, name
        log = []
        for lvname, cells in w.static_log.items():
            for (tx, ty), d in cells.items():
                log.append([lvname, tx, ty, d])
        self.server.send(cid, {"t": "welcome", "ver": PROTOCOL, "pid": p.pid, "seed": w.seed,
                               "lv": w.cur, "tm": w.time, "day": w.day, "kind": kind,
                               "log": log, "x": p.x, "y": p.y,
                               "host": w.player.name})
        self.log.append("%s подключился" % name)

    def _on_input(self, cid, msg):
        c = self.clients.get(cid)
        if not c or c["player"] is None:
            return
        p = c["player"]
        m = msg.get("m") or (0, 0)
        p.input = (float(m[0]), float(m[1]))
        p.sprint = bool(msg.get("sp"))
        d = msg.get("d")
        if d in DIRS:
            p.dirn = d
            p.flip = bool(msg.get("f"))

    def _on_action(self, cid, msg):
        c = self.clients.get(cid)
        if not c or c["player"] is None:
            return
        w, p, a = self.world, c["player"], msg.get("a")
        if a == "attack":
            w.player_attack(p)
        elif a == "use":
            w.use_held(p)
        elif a == "interact":
            res = w.interact(p)
            if res and res[0] == "ui":
                self.server.send(cid, {"t": "ui", "v": res[1]})
        elif a == "sel":
            try:
                p.sel = max(0, min(19, int(msg.get("v", 0))))
            except Exception:
                pass
        elif a == "drop":
            n = int(msg.get("n", 1))
            w.drop_item(p, p.held, max(1, n))
        elif a == "orient":
            p.orient = int(msg.get("v", 0)) % 2
        elif a == "buy":
            w.buy(msg.get("npc", ""), msg.get("item", ""), p)
        elif a == "sell":
            w.sell(msg.get("npc", ""), msg.get("item", ""), p)
        elif a == "sign":
            try:
                tx, ty = int(msg.get("tx", 0)), int(msg.get("ty", 0))
            except (TypeError, ValueError):
                return
            w.set_sign_text(tx, ty, msg.get("v", ""), p)
        elif a == "craft":
            recs = w.recipes_for(msg.get("st", "hand"))
            i = int(msg.get("i", -1))
            if 0 <= i < len(recs):
                w.craft(recs[i], p)
        elif a == "chat":
            text = (msg.get("v") or "").strip()[:120]
            if text:
                w.msg("%s: %s" % (p.name, text))

    # ---- снапшот ----
    def _send_snapshots(self):
        if not self.server.peers:
            return
        w = self.world
        pl = []
        for p in w.players:
            pl.append([p.pid, round(p.x, 1), round(p.y, 1), _di(p.dirn), int(p.flip),
                       _ai(p.anim), p.frame, int(p.hp), int(p.max_hp), p.held or "",
                       int(p.alive), p.name, p.kind, round(p.dead_t, 1)])
        mb = []
        for m in w.mobs:
            nid = getattr(m, "nid", 0)
            if not nid:
                nid = m.nid = self.nid()
            mb.append([nid, m.key, round(m.x, 1), round(m.y, 1), _di(m.dirn), int(m.flip),
                       _ai(m.anim), m.frame, int(m.hp), int(m.max_hp), int(m.is_boss),
                       round(getattr(m, "invisible", 0.0), 2), round(m.hit_flash, 2),
                       getattr(m, "phase", 1)])
        dr = []
        for d in w.drops:
            if not d.nid:
                d.nid = self.nid()
            dr.append([d.nid, d.item, d.count, round(d.x, 1), round(d.y, 1)])
        pj = [[round(pr.x, 1), round(pr.y, 1), pr.element, int(pr.owner == "player")]
              for pr in w.projectiles]
        plots = []
        for st in w.level.statics.values():
            if st.kind == "plot" and st.data.get("crop"):
                plots.append([st.tx, st.ty, st.data["crop"], st.data.get("stage", 0),
                              int(bool(st.data.get("watered")))])
        boss = None
        b = w.active_boss
        if b is not None and b.alive:
            boss = [b.name, int(b.hp), int(b.max_hp), b.phase, getattr(b, "nid", 0)]
        base = {"t": "s", "tm": round(w.time, 2), "d": w.day, "lv": w.cur, "pl": pl, "mb": mb,
                "dr": dr, "pj": pj, "plots": plots, "boss": boss}
        for cid, c in list(self.clients.items()):
            p = c["player"]
            if p is None:
                continue
            snap = dict(base)
            snap["me"] = self._private(p)
            self.server.send(cid, snap)

    @staticmethod
    def _private(p):
        return {"hp": round(p.hp, 1), "mhp": p.max_hp, "mana": round(p.mana, 1),
                "mmana": p.max_mana, "hun": round(p.hunger, 1), "san": round(p.sanity, 1),
                "sta": round(p.stamina, 1), "xp": p.xp, "lvl": p.level, "sel": p.sel,
                "slots": [[s[0], s[1]] for s in p.slots], "alive": int(p.alive),
                "dead_t": round(p.dead_t, 1), "armor": p.armor,
                "inv": round(p.invuln, 2), "stats": p.stats, "coins": p.coins_earned}


# =========================================================================== клиент
class ClientSession(object):
    """Клиент: держит зеркало мира и синхронизирует его со снапшотами хоста."""

    def __init__(self):
        self.cli = net.LanClient()
        self.world = None
        self.pid = -1
        self.player = None
        self.connected = False
        self.error = None
        self.bye = None
        self.ping = 0.0
        self._acc_in = 0.0
        self._last_ping = 0.0
        self._mobs = {}
        self._drops = {}
        self.ui_request = None

    # ---- подключение ----
    def connect(self, host, port, name, kind, timeout=8.0, progress=None):
        if not self.cli.connect(host, port, timeout=min(6.0, timeout)):
            self.error = "Не удалось подключиться: %s" % (self.cli.error or "нет ответа")
            return False
        self.cli.send({"t": "hello", "ver": PROTOCOL, "name": name, "kind": kind})
        t_end = time.time() + timeout
        welcome = None
        while time.time() < t_end and welcome is None:
            for msg in self.cli.poll():
                if msg.get("t") == "welcome":
                    welcome = msg
                    break
                if msg.get("t") == "bye":
                    self.error = msg.get("why", "Хост отклонил подключение")
                    self.cli.close()
                    return False
                if msg.get("t") == "_disconnect":
                    self.error = "Соединение разорвано"
                    return False
            if welcome is None:
                time.sleep(.02)
        if welcome is None:
            self.error = "Хост не ответил"
            self.cli.close()
            return False
        if progress:
            progress("Генерирую мир (сид %s)..." % welcome["seed"])
        w = World(welcome["seed"], kind, multiplayer=True, mirror=True, player_name=name)
        self.world = w
        self.pid = welcome["pid"]
        self.player = w.player
        self.player.pid = self.pid
        self.player.x, self.player.y = welcome.get("x", w.player.x), welcome.get("y", w.player.y)
        w.time = welcome.get("tm", w.time)
        w.day = welcome.get("day", 1)
        for (lvname, tx, ty, d) in welcome.get("log", []):
            w.static_log.setdefault(lvname, {})[(tx, ty)] = d
            if lvname in w.levels:
                w.apply_static(lvname, tx, ty, d)
        if welcome.get("lv") and welcome["lv"] != w.cur:
            if progress:
                progress("Загружаю уровень %s..." % welcome["lv"])
            w.switch_level(welcome["lv"], keep_pos=True)
        self.connected = True
        return True

    def stop(self):
        self.connected = False
        try:
            self.cli.close()
        except Exception:
            pass

    # ---- исходящее ----
    def send_input(self, dt, move, sprint, dirn, flip):
        self._acc_in += dt
        if self._acc_in >= 1.0 / INPUT_HZ:
            self._acc_in = 0.0
            self.cli.send({"t": "in", "m": [round(move[0], 3), round(move[1], 3)],
                           "sp": bool(sprint), "d": dirn, "f": bool(flip)})
        now = time.time()
        if now - self._last_ping > 2.0:
            self._last_ping = now
            self.cli.send({"t": "ping", "ts": now})

    def act(self, action, **kw):
        d = {"t": "act", "a": action}
        d.update(kw)
        self.cli.send(d)

    def chat(self, text):
        self.act("chat", v=text)

    def buy(self, npc_key, item):
        self.act("buy", npc=npc_key, item=item)

    def sell(self, npc_key, item):
        self.act("sell", npc=npc_key, item=item)

    def set_sign(self, tx, ty, text):
        self.act("sign", tx=tx, ty=ty, v=text)

    def set_orient(self, orient):
        self.act("orient", v=int(orient))

    # ---- предсказание своего движения ----
    def predict(self, dt, move, sprint):
        w, p = self.world, self.player
        if not p.alive:
            return
        mx, my = move
        n = math.hypot(mx, my)
        speed = p.speed * (1.55 if (sprint and p.stamina > 1) else 1.0)
        if n:
            mx, my = mx / n, my / n
            p.dirn, p.flip = E.dir_from_vec(mx, my, p.dirn, p.flip)
            w.move_entity(p, mx * speed, my * speed, dt)
        p.animate(dt, n > 0, p.attacking > 0)
        p.cool = max(0.0, p.cool - dt)
        p.attacking = max(0.0, p.attacking - dt)

    # ---- входящее ----
    def pump(self, dt):
        if self.world is None:
            return
        self.world.time += dt                       # плавные часы между снапшотами
        self.world.update_mirror(dt)
        self.smooth(dt)                             # интерполяция чужих персонажей
        for msg in self.cli.poll():
            t = msg.get("t")
            if t == "s":
                self._apply_snapshot(msg)
            elif t == "ev":
                for ev in msg.get("e", []):
                    self._apply_event(ev)
            elif t == "ui":
                self.ui_request = msg.get("v")
            elif t == "pong":
                self.ping = (time.time() - msg.get("ts", time.time())) * 1000.0
            elif t == "bye":
                self.bye = msg.get("why", "Хост завершил игру")
                self.connected = False
            elif t == "_disconnect":
                self.bye = self.bye or "Связь с хостом потеряна"
                self.connected = False

    # ---- сглаживание движения (снапшоты приходят 20 раз в секунду) ----
    @staticmethod
    def _mark(e, x, y, now):
        """Запоминает серверную позицию и скорость сущности для интерполяции."""
        px, py, pt = getattr(e, "net_x", None), getattr(e, "net_y", None), getattr(e, "net_t", None)
        if px is not None and pt is not None and now > pt:
            span = min(.5, max(1e-3, now - pt))
            e.net_vx = max(-320.0, min(320.0, (x - px) / span))
            e.net_vy = max(-320.0, min(320.0, (y - py) / span))
        else:
            e.net_vx = e.net_vy = 0.0
            e.x, e.y = x, y
        e.net_x, e.net_y, e.net_t = x, y, now
        if abs(e.x - x) > 140 or abs(e.y - y) > 140:      # телепорт/рассинхрон — снимаем сразу
            e.x, e.y = x, y

    def smooth(self, dt):
        """Тянем сущности к серверной позиции с учётом их скорости.
        Без этого на пинге даже 30 мс чужие персонажи «дёргаются» 20 раз в секунду."""
        now = time.time()
        k = min(1.0, dt * 16.0)
        for e in list(self.world.players) + list(self.world.mobs):
            nx = getattr(e, "net_x", None)
            if nx is None or e is self.player:
                continue
            age = min(.18, max(0.0, now - getattr(e, "net_t", now)))
            tx = nx + getattr(e, "net_vx", 0.0) * age
            ty = getattr(e, "net_y", e.y) + getattr(e, "net_vy", 0.0) * age
            e.x += (tx - e.x) * k
            e.y += (ty - e.y) * k

    # ---- применение состояния ----
    def _apply_snapshot(self, s):
        w = self.world
        w.time = s["tm"]
        w.day = s["d"]
        if s["lv"] != w.cur:
            w.switch_level(s["lv"], keep_pos=True)
        self._apply_players(s["pl"])
        self._apply_mobs(s["mb"], s.get("boss"))
        self._apply_drops(s["dr"])
        w.projectiles = []
        for (x, y, el, mine) in s["pj"]:
            pr = E.Projectile(x, y, 1, 0, 0, "player" if mine else "mob", el, 0, 0)
            w.projectiles.append(pr)
        for (tx, ty, crop, stage, watered) in s.get("plots", []):
            st = w.level.statics.get((tx, ty))
            if st is not None and st.kind == "plot":
                st.data.update(crop=crop, stage=stage, watered=bool(watered))
        me = s.get("me")
        if me:
            p = self.player
            p.hp, p.max_hp = me["hp"], me["mhp"]
            p.mana, p.max_mana = me["mana"], me["mmana"]
            p.hunger, p.sanity, p.stamina = me["hun"], me["san"], me["sta"]
            p.xp, p.level, p.sel = me["xp"], me["lvl"], me["sel"]
            p.slots = [[it, n] for (it, n) in me["slots"]]
            p.alive = bool(me["alive"])
            p.dead_t = me["dead_t"]
            p.armor, p.invuln = me["armor"], me["inv"]
            p.stats = me["stats"]
            p.coins_earned = me["coins"]

    def _apply_players(self, rows):
        w = self.world
        seen = set()
        for (pid, x, y, di, flip, ai, frame, hp, mhp, held, alive, name, kind, dead_t) in rows:
            seen.add(pid)
            p = w.player_by_pid(pid)
            if p is None:
                p = E.Player(x, y, kind if kind in data.PLAYERS else "player_hero")
                p.pid, p.name = pid, name
                w.players.append(p)
            p.name, p.dead_t = name, dead_t
            p.hit_flash = max(0.0, p.hit_flash)
            if pid == self.pid:
                # своё положение только мягко подтягиваем к серверному (предсказание)
                d = math.hypot(p.x - x, p.y - y)
                if d > 90:
                    p.x, p.y = x, y
                elif d > 1.5:
                    p.x += (x - p.x) * .18
                    p.y += (y - p.y) * .18
                continue
            self._mark(p, x, y, time.time())
            p.dirn, p.flip = DIRS[di], bool(flip)
            p.anim, p.frame = ANIMS[ai], frame
            p.hp, p.max_hp, p.alive = hp, mhp, bool(alive)
            p.slots[p.sel] = [held or None, 1 if held else 0]
        for p in list(w.players):
            if p.pid not in seen and p.pid != self.pid:
                w.players.remove(p)

    def _apply_mobs(self, rows, boss):
        w = self.world
        seen = set()
        boss_nid = boss[4] if boss else None
        for (nid, key, x, y, di, flip, ai, frame, hp, mhp, is_boss, invis, flash, phase) in rows:
            seen.add(nid)
            m = self._mobs.get(nid)
            if m is None:
                try:
                    m = E.Boss(x, y, key) if is_boss else E.Mob(x, y, key, 1)
                except Exception:
                    continue
                m.nid = nid
                self._mobs[nid] = m
                w.mobs.append(m)
                m.x, m.y = x, y
            self._mark(m, x, y, time.time())
            m.dirn, m.flip = DIRS[di], bool(flip)
            m.anim, m.frame = ANIMS[ai], frame
            m.hp, m.max_hp = hp, max(1, mhp)
            m.hit_flash = flash
            if is_boss:
                m.invisible = invis
                m.phase = phase
        for nid in list(self._mobs):
            if nid not in seen:
                m = self._mobs.pop(nid)
                if m in w.mobs:
                    w.mobs.remove(m)
        w.active_boss = self._mobs.get(boss_nid) if boss_nid else None

    def _apply_drops(self, rows):
        w = self.world
        seen = set()
        for (nid, item, count, x, y) in rows:
            seen.add(nid)
            d = self._drops.get(nid)
            if d is None:
                d = E.Drop(x, y, item, count)
                d.nid = nid
                d.vx = d.vy = 0.0
                self._drops[nid] = d
                w.drops.append(d)
            d.x, d.y, d.count = x, y, count
        for nid in list(self._drops):
            if nid not in seen:
                d = self._drops.pop(nid)
                if d in w.drops:
                    w.drops.remove(d)

    def _apply_event(self, ev):
        w = self.world
        kind = ev[0]
        if kind == "msg":
            pid, text = ev[1], ev[2]
            if pid in (-1, self.pid):
                w.messages.append([text, 5.0])
                if len(w.messages) > 6:
                    w.messages.pop(0)
        elif kind == "flt":
            x, y, text, color, pid = ev[1], ev[2], ev[3], ev[4], ev[5]
            if pid in (-1, self.pid):
                w.floating.append([x, y, text, .9, tuple(color)])
        elif kind == "shk":
            w.screen_shake = max(w.screen_shake, ev[1])
        elif kind == "st":
            _, lvname, tx, ty, d = ev
            w.static_log.setdefault(lvname, {})[(tx, ty)] = d
            w.apply_static(lvname, tx, ty, d)
        elif kind == "lvl":
            name, positions = ev[1], ev[2]
            if name != w.cur:
                w.switch_level(name, keep_pos=True)
            self._mobs.clear()
            self._drops.clear()
            for (pid, x, y) in positions:
                p = w.player_by_pid(pid)
                if p is not None:
                    p.x, p.y = x, y
        elif kind == "resp":
            p = w.player_by_pid(ev[1])
            if p is not None:
                p.x, p.y, p.alive, p.dead_t = ev[2], ev[3], True, 0.0
