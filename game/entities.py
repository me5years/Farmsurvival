# -*- coding: utf-8 -*-
"""Сущности: игрок, мобы, боссы, снаряды, дроп. Никакого pygame — чистая логика."""
import math
import random

from game import data

TILE = 32
DIR_FRONT, DIR_BACK, DIR_SIDE = "front", "back", "side"


def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


def dir_from_vec(dx, dy, old=DIR_FRONT, old_flip=False):
    """Выбор направления спрайта: вбок / вверх (спина) / вниз (лицо)."""
    if abs(dx) < 1e-4 and abs(dy) < 1e-4:
        return old, old_flip
    if abs(dx) >= abs(dy):
        return DIR_SIDE, dx < 0
    return (DIR_FRONT, old_flip) if dy > 0 else (DIR_BACK, old_flip)


class Entity(object):
    def __init__(self, x, y, r=10, hp=10):
        self.x, self.y, self.r = float(x), float(y), r
        self.hp = self.max_hp = hp
        self.alive = True
        self.dirn, self.flip = DIR_FRONT, False
        self.anim, self.frame, self.atime = "idle", 0, 0.0
        self.vx = self.vy = 0.0
        self.hit_flash = 0.0
        self.knock = [0.0, 0.0]

    # ---- анимация ----
    def animate(self, dt, moving, attacking=False):
        if attacking:
            self.anim = "attack"
            nf, spd = 2, 12.0
        elif moving:
            self.anim = "walk"
            nf, spd = 4, 9.0
        else:
            self.anim = "idle"
            nf, spd = 2, 2.2
        self.atime += dt * spd
        self.frame = int(self.atime) % nf

    def damage(self, amount):
        self.hp -= amount
        self.hit_flash = .16
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
        return not self.alive


class Player(Entity):
    def __init__(self, x, y, kind="player_hero"):
        spec = data.PLAYERS[kind]
        Entity.__init__(self, x, y, 10, spec["hp"])
        self.kind = kind
        self.spec = spec
        self.sprite_base = spec["spr"]
        # --- сетевые поля (в одиночке просто не используются) ---
        self.pid = 0                    # id игрока в сессии
        self.name = "Игрок"
        self.input = (0, 0)             # направление движения от клавиш/сети
        self.sprint = False
        self.dead_t = 0.0               # таймер возрождения в кооперативе
        self.speed = 112.0 * spec.get("speed", 1.0)
        self.hunger = self.max_hunger = 100.0
        self.sanity = self.max_sanity = 100.0
        self.stamina = self.max_stamina = 100.0
        self.mana = self.max_mana = float(spec["mana"])
        self.xp, self.level = 0, 1
        self.slots = [[None, 0] for _ in range(20)]
        self.sel = 0
        self.orient = 0                 # поворот постройки при установке (забор боком)
        self.cool = 0.0
        self.invuln = 0.0
        self.attacking = 0.0
        self.armor = 0
        self.deaths = 0
        self.coins_earned = 0
        self.stats = {"mobs": 0, "bosses": 0, "crafted": 0, "harvested": 0}
        for (it, n) in spec["start"]:
            self.give(it, n)

    # ------------------------------------------------ инвентарь
    def give(self, item, n=1):
        if item not in data.ITEMS or n <= 0:
            return 0
        cap = data.item_stack(item)
        left = n
        for s in self.slots:
            if s[0] == item and s[1] < cap:
                add = min(cap - s[1], left)
                s[1] += add
                left -= add
                if not left:
                    return n
        for s in self.slots:
            if s[0] is None:
                add = min(cap, left)
                s[0], s[1] = item, add
                left -= add
                if not left:
                    return n
        return n - left

    def count(self, item):
        return sum(s[1] for s in self.slots if s[0] == item)

    def take(self, item, n=1):
        if self.count(item) < n:
            return False
        left = n
        for s in self.slots:
            if s[0] == item:
                d = min(s[1], left)
                s[1] -= d
                left -= d
                if s[1] <= 0:
                    s[0], s[1] = None, 0
                if not left:
                    break
        return True

    @property
    def held(self):
        return self.slots[self.sel][0]

    def held_stats(self):
        return data.item_stats(self.held) if self.held else {}

    def hand_overlay(self):
        """Ключ предмета для оверлея «в руке» — персонаж реально держит то, что выбрал."""
        h = self.held
        if not h:
            return None
        t = data.item_type(h)
        if t in ("weapon", "tool", "staff", "ranged", "shield"):
            return h
        return None

    def hand_item_sprite(self):
        """Что показывать в руке персонажа (тип для генератора спрайтов)."""
        h = self.held
        if not h:
            return None
        t = data.item_type(h)
        if t == "staff":
            return "staff"
        if t in ("weapon", "tool") and "sword" in h:
            return "sword"
        if "axe" in h:
            return "axe"
        if "hoe" in h:
            return "hoe"
        if "hammer" in h:
            return "hammer"
        if "pitchfork" in h:
            return "pitchfork"
        if t == "ranged":
            return "bow"
        return "sword" if t == "weapon" else None

    # ------------------------------------------------ характеристики
    def add_xp(self, n):
        self.xp += n
        need = 60 + (self.level - 1) * 45
        while self.xp >= need:
            self.xp -= need
            self.level += 1
            self.max_hp += 10
            self.hp = self.max_hp
            self.max_mana += 6
            need = 60 + (self.level - 1) * 45
            return True
        return False

    def heal(self, n):
        self.hp = clamp(self.hp + n, 0, self.max_hp)

    def eat(self, item):
        st = data.item_stats(item)
        self.hunger = clamp(self.hunger + st.get("hunger", 0), 0, self.max_hunger)
        self.sanity = clamp(self.sanity + st.get("sanity", 0), 0, self.max_sanity)
        self.stamina = clamp(self.stamina + st.get("stamina", 0), 0, self.max_stamina)
        self.mana = clamp(self.mana + st.get("mana", 0), 0, self.max_mana)
        self.heal(st.get("hp", 0))

    def hurt(self, amount):
        if self.invuln > 0 or not self.alive:
            return False
        amount = max(1.0, amount - self.armor * .5)
        self.invuln = .55
        self.hit_flash = .2
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
        return True

    def update(self, dt, night, near_light, monsters_near):
        self.cool = max(0.0, self.cool - dt)
        self.invuln = max(0.0, self.invuln - dt)
        self.attacking = max(0.0, self.attacking - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.hunger = clamp(self.hunger - dt * .55, 0, self.max_hunger)
        self.mana = clamp(self.mana + dt * 2.4, 0, self.max_mana)
        self.stamina = clamp(self.stamina + dt * 12, 0, self.max_stamina)
        drain = 0.0
        if night and not near_light:
            drain += 1.5
        if monsters_near:
            drain += 1.0
        if near_light:
            drain -= .8
        self.sanity = clamp(self.sanity - drain * dt, 0, self.max_sanity)
        if self.hunger <= 0:
            self.hp -= dt * 2.5
        if self.sanity <= 0:
            self.hp -= dt * 1.2
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
        self.armor = 0
        for s in self.slots:
            if s[0] and data.item_type(s[0]) == "shield":
                self.armor = max(self.armor, data.item_stats(s[0]).get("armor", 0))


class Mob(Entity):
    def __init__(self, x, y, key, level=1):
        hp, dmg, spd, aggro, behav, drop, xp, extra = data.MOBS[key]
        Entity.__init__(self, x, y, 11, int(hp * (1 + .08 * (level - 1))))
        self.key = key
        self.dmg = dmg * (1 + .05 * (level - 1))
        self.speed = spd
        self.aggro = aggro
        self.behav = behav
        self.drop = drop
        self.xp = xp
        self.extra = extra
        self.cool = random.random()
        self.state = "wander"
        self.timer = random.uniform(.5, 2.5)
        self.wander = (random.uniform(-1, 1), random.uniform(-1, 1))
        self.attack_cd = 0.0
        self.charge_t = 0.0
        self.slow = 0.0
        self.burn = 0.0
        self.poison = 0.0
        self.is_boss = False
        self.pen = None                 # (x0, y0, x1, y1) — границы загона для скота
        self.penned = False
        self.last_hit_by = None
        self.sprite_cat = ("enemies" if key.startswith("enemy_") else
                           ("animals" if key.startswith("farm_") else "mobs"))
        self.produce_t = random.uniform(20, 60)

    def sprite_key(self, anim=None, frame=None):
        return "%s/%s_%s_%s_%d" % (self.sprite_cat, self.key, self.dirn,
                                   anim or self.anim, frame if frame is not None else self.frame)

    def think(self, dt, player, world):
        self.attack_cd = max(0.0, self.attack_cd - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        if player is None:
            self.animate(dt, False)
            return 0.0, 0.0
        for fld in ("burn", "poison"):
            v = getattr(self, fld)
            if v > 0:
                setattr(self, fld, max(0.0, v - dt))
                self.hp -= dt * (5 if fld == "burn" else 3)
                if self.hp <= 0:
                    self.alive = False
        if self.slow > 0:
            self.slow = max(0.0, self.slow - dt)
        dx, dy = player.x - self.x, player.y - self.y
        dist = math.hypot(dx, dy) or 1.0
        spd = self.speed * (.45 if self.slow > 0 else 1.0)
        vx = vy = 0.0
        attacking = False

        if self.behav == "passive":
            self.timer -= dt
            if self.timer <= 0:
                self.timer = random.uniform(1.5, 4.0)
                self.wander = (random.uniform(-1, 1), random.uniform(-1, 1))
            vx, vy = self.wander[0] * spd * .4, self.wander[1] * spd * .4
        elif self.behav == "skittish":
            if dist < self.aggro or (self.aggro == 0 and dist < 60):
                vx, vy = -dx / dist * spd, -dy / dist * spd
            else:
                self.timer -= dt
                if self.timer <= 0:
                    self.timer = random.uniform(1.0, 3.0)
                    self.wander = (random.uniform(-1, 1), random.uniform(-1, 1))
                vx, vy = self.wander[0] * spd * .35, self.wander[1] * spd * .35
        elif self.behav in ("chase", "pack"):
            if dist < self.aggro:
                boost = 1.15 if self.behav == "pack" else 1.0
                vx, vy = dx / dist * spd * boost, dy / dist * spd * boost
                if dist < 26 and self.attack_cd <= 0:
                    attacking = True
                    self.attack_cd = 1.1
                    player.hurt(self.dmg)
            else:
                self.timer -= dt
                if self.timer <= 0:
                    self.timer = random.uniform(1.0, 3.0)
                    self.wander = (random.uniform(-1, 1), random.uniform(-1, 1))
                vx, vy = self.wander[0] * spd * .3, self.wander[1] * spd * .3
        elif self.behav == "charge":
            if self.charge_t > 0:
                self.charge_t -= dt
                vx, vy = self.wander[0] * spd * 2.4, self.wander[1] * spd * 2.4
                attacking = True
                if dist < 30 and self.attack_cd <= 0:
                    self.attack_cd = 1.4
                    player.hurt(self.dmg * 1.3)
            elif dist < self.aggro and self.attack_cd <= 0:
                self.wander = (dx / dist, dy / dist)
                self.charge_t = .8
                self.attack_cd = 2.6
            elif dist < self.aggro:
                vx, vy = dx / dist * spd * .6, dy / dist * spd * .6
        elif self.behav == "ranged":
            if dist < self.aggro:
                if dist > 140:
                    vx, vy = dx / dist * spd, dy / dist * spd
                elif dist < 90:
                    vx, vy = -dx / dist * spd * .7, -dy / dist * spd * .7
                if self.attack_cd <= 0:
                    self.attack_cd = 1.8
                    attacking = True
                    world.spawn_projectile(self.x, self.y, dx / dist, dy / dist, self.dmg,
                                           owner="mob", element="poison" if "witch" in self.key
                                           else "arcane", speed=180)
        # производство ресурсов у животных (яйца/молоко берутся через взаимодействие)
        if self.extra:
            self.produce_t -= dt
        self.vx, self.vy = vx, vy
        self.dirn, self.flip = dir_from_vec(vx, vy, self.dirn, self.flip)
        self.animate(dt, abs(vx) + abs(vy) > 4, attacking)
        return vx, vy


class Boss(Mob):
    def __init__(self, x, y, key):
        spec = data.BOSSES[key]
        # базовые поля через словарь MOBS-подобный
        Entity.__init__(self, x, y, 22, spec["hp"])
        self.key = key
        self.spec = spec
        self.dmg = spec["dmg"]
        self.speed = spec["speed"]
        self.aggro = 620
        self.behav = "boss"
        self.drop = spec["drop"]
        self.xp = spec["xp"]
        self.extra = {}
        self.name = spec["name"]
        self.attack_kind = spec["attack"]
        self.attack_cd = 2.0
        self.phase = 1
        self.slow = self.burn = self.poison = 0.0
        self.is_boss = True
        self.sprite_cat = "bosses"
        self.state_t = 0.0
        self.invisible = 0.0
        self.produce_t = 1e9
        self.active = False

    def think(self, dt, player, world):
        self.attack_cd = max(0.0, self.attack_cd - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.burn > 0:
            self.burn -= dt
            self.hp -= dt * 6
        if self.poison > 0:
            self.poison -= dt
            self.hp -= dt * 4
        if self.hp <= 0:
            self.alive = False
            return 0, 0
        if self.hp < self.max_hp * .5 and self.phase == 1:
            self.phase = 2
            self.attack_cd = .6
        dx, dy = player.x - self.x, player.y - self.y
        dist = math.hypot(dx, dy) or 1.0
        spd = self.speed * (1.25 if self.phase == 2 else 1.0)
        vx = vy = 0.0
        attacking = False
        self.invisible = max(0.0, self.invisible - dt)

        if dist > 40:
            vx, vy = dx / dist * spd, dy / dist * spd
        if dist < 46 and self.attack_cd <= 0:
            attacking = True
            self.attack_cd = 1.2
            player.hurt(self.dmg)
        if self.attack_cd <= 0 and dist < self.aggro:
            k = self.attack_kind
            self.attack_cd = 2.6 if self.phase == 1 else 1.7
            attacking = True
            if k == "slam":            # круговая волна
                n = 10 if self.phase == 1 else 16
                for i in range(n):
                    ang = i / float(n) * math.tau
                    world.spawn_projectile(self.x, self.y, math.cos(ang), math.sin(ang),
                                           self.dmg * .6, owner="mob", element="earth", speed=150)
            elif k == "volley":        # прицельный веер
                for off in (-.35, -.15, 0, .15, .35):
                    ang = math.atan2(dy, dx) + off
                    world.spawn_projectile(self.x, self.y, math.cos(ang), math.sin(ang),
                                           self.dmg * .55, owner="mob", element="frost", speed=210)
            elif k == "dash":
                self.x += dx / dist * 90
                self.y += dy / dist * 90
                world.spawn_projectile(self.x, self.y, dx / dist, dy / dist, self.dmg * .5,
                                       owner="mob", element="void", speed=240)
            elif k == "burrow":        # уходит под землю и бьёт из-под игрока
                self.invisible = 1.1
                self.x, self.y = player.x + random.uniform(-40, 40), player.y + random.uniform(-40, 40)
                for i in range(8):
                    ang = i / 8.0 * math.tau
                    world.spawn_projectile(self.x, self.y, math.cos(ang), math.sin(ang),
                                           self.dmg * .5, owner="mob", element="sand", speed=170)
            elif k == "poison":
                for i in range(6):
                    ang = math.atan2(dy, dx) + random.uniform(-.8, .8)
                    world.spawn_projectile(self.x, self.y, math.cos(ang), math.sin(ang),
                                           self.dmg * .45, owner="mob", element="poison", speed=130)
            elif k == "sweep":
                for i in range(12):
                    ang = i / 12.0 * math.tau
                    world.spawn_projectile(self.x + math.cos(ang) * 30, self.y + math.sin(ang) * 30,
                                           math.cos(ang), math.sin(ang), self.dmg * .5,
                                           owner="mob", element="nature", speed=190)
        self.vx, self.vy = vx, vy
        self.dirn, self.flip = dir_from_vec(vx, vy, self.dirn, self.flip)
        self.animate(dt, abs(vx) + abs(vy) > 4, attacking)
        return vx, vy


class Projectile(object):
    __slots__ = ("x", "y", "dx", "dy", "speed", "dmg", "owner", "element", "life", "alive",
                 "pierce", "r", "pid")

    def __init__(self, x, y, dx, dy, dmg, owner="player", element="arcane", speed=280, pierce=0):
        n = math.hypot(dx, dy) or 1.0
        self.x, self.y = float(x), float(y)
        self.dx, self.dy = dx / n, dy / n
        self.speed = speed
        self.dmg = dmg
        self.owner = owner
        self.element = element
        self.life = 1.9
        self.alive = True
        self.pierce = pierce
        self.r = 5
        self.pid = 0                    # кто выстрелил (для сети и статистики)

    def update(self, dt):
        self.x += self.dx * self.speed * dt
        self.y += self.dy * self.speed * dt
        self.life -= dt
        if self.life <= 0:
            self.alive = False


class Drop(object):
    __slots__ = ("x", "y", "item", "count", "t", "alive", "vx", "vy", "nid", "delay")

    def __init__(self, x, y, item, count=1, delay=0.0):
        self.x, self.y = float(x), float(y)
        self.item, self.count = item, count
        self.t = 0.0
        self.alive = True
        self.nid = 0                    # сетевой id
        self.delay = float(delay)       # пока тикает — предмет нельзя подобрать назад
        ang = random.uniform(0, math.tau)
        self.vx, self.vy = math.cos(ang) * 26, math.sin(ang) * 26

    def update(self, dt):
        self.t += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= .90
        self.vy *= .90


class Npc(Entity):
    """Житель деревни: работает, торгует, дерётся с мобами и может пострадать.

    Никто больше не крутится на месте без дела: фермер сажает и собирает урожай
    и уносит его на прилавок, хозяйка доит коров и собирает яйца, пекарь печёт
    хлеб, стражник и кузнец отбивают мобов, торговец стоит у прилавка.
    """

    def __init__(self, x, y, key):
        Entity.__init__(self, x, y, 10, 140)
        self.key = key
        self.title = data.npc_title(key)
        self.job = data.NPC_JOBS.get(key, "talk")
        self.dmg = data.NPC_FIGHTERS.get(key, 0)
        self.fighter = self.dmg > 0
        self.speed = 40.0
        self.timer = random.uniform(1, 4)
        self.wander = (random.uniform(-1, 1), random.uniform(-1, 1))
        self.lines = data.NPC_LINES.get(key, ["...", "Хорошего дня."])
        self.home = (x, y)
        self.sprite_cat = "wizards" if key.startswith("wizard") else "villagers"
        # ---- работа ----
        self.state = "work"
        self.state_t = 0.0
        self.goal = None            # (x, y) куда идём
        self.job_obj = None         # грядка/животное, с которым работаем
        self.carry = {}             # что несём на продажу
        self.attack_cd = 0.0
        self.dead_t = 0.0
        self.said = 0.0

    # ------------------------------------------------------------ служебное
    def sprite_key(self):
        return "%s/%s_%s_%s_%d" % (self.sprite_cat, self.key, self.dirn, self.anim, self.frame)

    def talk(self):
        return random.choice(self.lines)

    def hurt(self, amount):
        if not self.alive:
            return False
        self.hp -= amount
        self.hit_flash = .2
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
            self.dead_t = 60.0
            self.carry = {}
        return True

    def revive(self):
        self.alive = True
        self.hp = self.max_hp
        self.x, self.y = self.home
        self.state, self.goal, self.job_obj = "work", None, None

    # ------------------------------------------------------------ движение
    def _to(self, tx, ty, k=1.0):
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d < 1.0:
            return 0.0, 0.0, 0.0
        return dx / d * self.speed * k, dy / d * self.speed * k, d

    def _idle(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            self.timer = random.uniform(1.5, 4.5)
            self.wander = (random.uniform(-1, 1), random.uniform(-1, 1))
        vx = self.wander[0] * self.speed * .55
        vy = self.wander[1] * self.speed * .55
        if math.hypot(self.x - self.home[0], self.y - self.home[1]) > 120:
            vx, vy, _d = self._to(self.home[0], self.home[1], .8)
        return vx, vy

    # ------------------------------------------------------------ мозги
    def think(self, dt, world=None):
        self.attack_cd = max(0.0, self.attack_cd - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.said = max(0.0, self.said - dt)
        self.state_t += dt
        if world is None:
            vx, vy = self._idle(dt)
            self.dirn, self.flip = dir_from_vec(vx, vy, self.dirn, self.flip)
            self.animate(dt, abs(vx) + abs(vy) > 4)
            return vx, vy

        attacking = False
        vx = vy = 0.0
        # ---------- 1. бой: защищаем деревню ----------
        foe = self._nearest_foe(world, 300.0 if self.fighter else 150.0)
        if foe is not None:
            d = math.hypot(foe.x - self.x, foe.y - self.y)
            if self.fighter:
                if d > 26:
                    vx, vy, _ = self._to(foe.x, foe.y, 1.25)
                elif self.attack_cd <= 0:
                    self.attack_cd = 1.0
                    attacking = True
                    world.hit_mob(foe, self.dmg, "physical", None)
                    if self.said <= 0 and random.random() < .25:
                        self.said = 6.0
                        world.msg("%s: держись, отбиваю!" % self.title)
                else:
                    attacking = True
            else:                                   # мирные убегают домой
                vx, vy, _ = self._to(self.home[0], self.home[1], 1.35)
            self.dirn, self.flip = dir_from_vec(vx or (foe.x - self.x), vy or (foe.y - self.y),
                                                self.dirn, self.flip)
            self.animate(dt, abs(vx) + abs(vy) > 4, attacking)
            return vx, vy

        # ---------- 2. работа ----------
        if self.job == "farm":
            vx, vy = self._job_farm(dt, world)
        elif self.job == "dairy":
            vx, vy = self._job_dairy(dt, world)
        elif self.job == "bake":
            vx, vy = self._job_bake(dt, world)
        elif self.job == "trade":
            vx, vy = self._job_market(dt, world)
        else:
            vx, vy = self._idle(dt)
        self.dirn, self.flip = dir_from_vec(vx, vy, self.dirn, self.flip)
        self.animate(dt, abs(vx) + abs(vy) > 4)
        return vx, vy

    def _nearest_foe(self, world, radius):
        best, bd = None, radius
        for m in world.village_foes():
            if not m.alive:
                continue
            d = math.hypot(m.x - self.x, m.y - self.y)
            if d < bd:
                best, bd = m, d
        return best

    # ---- фермер: сажает, поливает, собирает и продаёт ----
    def _job_farm(self, dt, world):
        if sum(self.carry.values()) >= 3:
            return self._deliver(dt, world)
        st = self.job_obj
        if st is None or st.tx is None:
            st = world.free_plot_for(self)
            self.job_obj = st
            self.state_t = 0.0
        if st is None:
            return self._idle(dt)
        vx, vy, d = self._to(st.x, st.y - 6, 1.0)
        if d > 26:
            return vx, vy
        # пришёл: работаем 1.2 с и делаем дело
        if self.state_t < 1.2:
            return 0.0, 0.0
        self.state_t = 0.0
        crop = st.data.get("crop")
        if crop and st.data.get("stage", 0) >= 3:
            item, n = data.CROPS[crop]["yield"]
            self.carry[item] = self.carry.get(item, 0) + n
            st.data.update(crop=None, stage=0, t=0.0, watered=False)
            world.mark_static(st.tx, st.ty)
            world.float_text(self.x, self.y - 24, "+%d %s" % (n, data.item_name(item)),
                             (200, 255, 200))
        elif not crop:
            seed = random.choice(data.NPC_CROP_SEEDS)
            st.data.update(crop=data.item_stats(seed)["crop"], stage=0, t=0.0, watered=True)
            world.mark_static(st.tx, st.ty)
        self.job_obj = None
        return 0.0, 0.0

    # ---- хозяйка фермы: доит коров и собирает яйца ----
    def _job_dairy(self, dt, world):
        if sum(self.carry.values()) >= 3:
            return self._deliver(dt, world)
        m = self.job_obj
        if m is None or not getattr(m, "alive", False):
            ready = [a for a in world.penned_animals() if a.extra and a.produce_t <= 0]
            m = min(ready, key=lambda a: (a.x - self.x) ** 2 + (a.y - self.y) ** 2) if ready else None
            self.job_obj = m
            self.state_t = 0.0
        if m is None:
            return self._idle(dt)
        vx, vy, d = self._to(m.x, m.y, 1.0)
        if d > 24:
            return vx, vy
        if self.state_t < 1.0:
            return 0.0, 0.0
        self.state_t = 0.0
        item = "milk" if "milk" in (m.extra or {}) else "egg"
        self.carry[item] = self.carry.get(item, 0) + 1
        m.produce_t = random.uniform(35, 60)
        world.float_text(self.x, self.y - 24, "+1 %s" % data.item_name(item), (220, 240, 255))
        self.job_obj = None
        return 0.0, 0.0

    # ---- пекарь: превращает пшеницу деревни в хлеб ----
    def _job_bake(self, dt, world):
        if self.state_t > 12.0:
            self.state_t = 0.0
            farm = world.shop_stock.get("villager_farmer", {})
            if farm.get("wheat", 0) >= 2:
                farm["wheat"] -= 2
                stock = world.shop_stock.setdefault(self.key, {})
                stock["bread"] = stock.get("bread", 0) + 1
                world.float_text(self.x, self.y - 24, "+1 хлеб", (255, 236, 160))
        return self._idle(dt)

    # ---- торговец: стоит у прилавка ----
    def _job_market(self, dt, world):
        spot = world.market_spot(self)
        if spot is None:
            return self._idle(dt)
        vx, vy, d = self._to(spot[0] + 18, spot[1], .9)
        if d < 22:
            return self._idle(dt)
        return vx, vy

    # ---- донести товар до прилавка и продать ----
    def _deliver(self, dt, world):
        spot = world.market_spot(self)
        if spot is None:
            world.npc_sell_carry(self)
            return 0.0, 0.0
        vx, vy, d = self._to(spot[0], spot[1], 1.05)
        if d > 26:
            return vx, vy
        if self.state_t < 1.0:
            return 0.0, 0.0
        self.state_t = 0.0
        n = world.npc_sell_carry(self)
        if n and self.said <= 0:
            self.said = 8.0
            world.msg("%s продал %d товаров на прилавке" % (self.title, n))
        return 0.0, 0.0
