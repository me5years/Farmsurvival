# -*- coding: utf-8 -*-
"""Заглушка pygame для тестов без окна и без установленного pygame.

Считает настоящую геометрию (размеры поверхностей, Rect, clip), но ничего не
растеризует — этого достаточно, чтобы прогнать весь кадр отрисовки, проверить
попадания мышью и, главное, поймать текст, который вылезает за панель/экран.

    from tests import pygame_stub
    pg = pygame_stub.install()          # подменяет sys.modules['pygame']

Каждый blit пишется в журнал pygame.BLITS (включается blit_log()), поэтому
тест раскладки может проверить, что текст не вышел за clip-область.
"""
import os
import sys
import types

# ------------------------------------------------------------------ константы
SRCALPHA = 0x00010000
FULLSCREEN = 0x80000000
RESIZABLE = 0x10
DOUBLEBUF = 0x40000000
HWSURFACE = 0x1

BLEND_RGBA_ADD = 6
BLEND_RGBA_SUB = 7
BLEND_RGBA_MULT = 8
BLEND_RGB_ADD = 1

QUIT = 256
KEYDOWN = 768
KEYUP = 769
MOUSEBUTTONDOWN = 1025
MOUSEBUTTONUP = 1026
MOUSEMOTION = 1024
USEREVENT = 32850

KMOD_NONE = 0
KMOD_SHIFT = 0x0003
KMOD_CTRL = 0x00C0
KMOD_ALT = 0x0300

K_BACKSPACE = 8
K_TAB = 9
K_RETURN = 13
K_ESCAPE = 27
K_SPACE = 32
K_KP_ENTER = 1073741912
K_UP = 1073741906
K_DOWN = 1073741905
K_RIGHT = 1073741903
K_LEFT = 1073741904
K_LSHIFT = 1073742049
K_RSHIFT = 1073742053
K_LCTRL = 1073742048
K_LALT = 1073742050
K_F1 = 1073741882
K_F5 = 1073741886
K_F11 = 1073741892
K_DELETE = 127

for _i in range(ord('a'), ord('z') + 1):          # буквы/цифры — как в pygame
    globals()["K_%s" % chr(_i)] = _i
for _i in range(0, 10):
    globals()["K_%d" % _i] = ord('0') + _i
error = RuntimeError

# --------------------------------------------------------------------- журнал
BLITS = []          # (dest, src, x, y, w, h, clip)
_LOG = [False]


def blit_log(on=True):
    """Включить/выключить журнал блитов (по умолчанию выключен — так быстрее)."""
    _LOG[0] = bool(on)
    del BLITS[:]
    return BLITS


# ----------------------------------------------------------------------- Rect
class Rect(object):
    __slots__ = ("x", "y", "w", "h")

    def __init__(self, *a):
        if len(a) == 1:
            v = a[0]
            if isinstance(v, Rect):
                x, y, w, h = v.x, v.y, v.w, v.h
            elif len(v) == 4:
                x, y, w, h = v
            else:
                (x, y), (w, h) = v
        elif len(a) == 2:
            (x, y), (w, h) = a
        elif len(a) == 4:
            x, y, w, h = a
        else:
            raise TypeError("Rect: неверные аргументы %r" % (a,))
        self.x, self.y, self.w, self.h = int(x), int(y), int(w), int(h)

    @property
    def width(self):
        return self.w

    @property
    def height(self):
        return self.h

    @property
    def left(self):
        return self.x

    @property
    def top(self):
        return self.y

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def centerx(self):
        return self.x + self.w // 2

    @property
    def centery(self):
        return self.y + self.h // 2

    @property
    def center(self):
        return (self.centerx, self.centery)

    @property
    def topleft(self):
        return (self.x, self.y)

    @topleft.setter
    def topleft(self, v):
        self.x, self.y = int(v[0]), int(v[1])

    @property
    def size(self):
        return (self.w, self.h)

    def copy(self):
        return Rect(self.x, self.y, self.w, self.h)

    def move(self, dx, dy):
        return Rect(self.x + dx, self.y + dy, self.w, self.h)

    def move_ip(self, dx, dy):
        self.x += int(dx)
        self.y += int(dy)

    def inflate(self, dw, dh):
        return Rect(self.x - dw // 2, self.y - dh // 2, self.w + dw, self.h + dh)

    def clip(self, other):
        o = Rect(other)
        x0, y0 = max(self.x, o.x), max(self.y, o.y)
        x1, y1 = min(self.right, o.right), min(self.bottom, o.bottom)
        return Rect(x0, y0, max(0, x1 - x0), max(0, y1 - y0))

    def union(self, other):
        o = Rect(other)
        x0, y0 = min(self.x, o.x), min(self.y, o.y)
        x1, y1 = max(self.right, o.right), max(self.bottom, o.bottom)
        return Rect(x0, y0, x1 - x0, y1 - y0)

    def contains(self, other):
        o = Rect(other)
        return (self.x <= o.x and self.y <= o.y
                and self.right >= o.right and self.bottom >= o.bottom)

    def colliderect(self, other):
        o = Rect(other)
        return self.x < o.right and o.x < self.right and self.y < o.bottom and o.y < self.bottom

    def collidepoint(self, *p):
        if len(p) == 1:
            p = p[0]
        return self.x <= p[0] < self.right and self.y <= p[1] < self.bottom

    def __iter__(self):
        return iter((self.x, self.y, self.w, self.h))

    def __getitem__(self, i):
        return (self.x, self.y, self.w, self.h)[i]

    def __len__(self):
        return 4

    def __eq__(self, other):
        try:
            o = Rect(other)
        except Exception:
            return NotImplemented
        return (self.x, self.y, self.w, self.h) == (o.x, o.y, o.w, o.h)

    def __repr__(self):
        return "<Rect(%d, %d, %d, %d)>" % (self.x, self.y, self.w, self.h)


# -------------------------------------------------------------------- Surface
class Surface(object):
    def __init__(self, size, flags=0, depth=32):
        w, h = size
        self.w, self.h = max(0, int(w)), max(0, int(h))
        self.flags = flags
        self._clip = None
        self._alpha = 255
        self._opaque_box = None      # для get_bounding_rect у загруженных PNG

    def get_width(self):
        return self.w

    def get_height(self):
        return self.h

    def get_size(self):
        return (self.w, self.h)

    def get_rect(self, **kw):
        r = Rect(0, 0, self.w, self.h)
        if "topleft" in kw:
            r.topleft = kw["topleft"]
        if "center" in kw:
            cx, cy = kw["center"]
            r.x, r.y = cx - self.w // 2, cy - self.h // 2
        return r

    def get_bounding_rect(self, min_alpha=1):
        if self._opaque_box is not None:
            return Rect(self._opaque_box)
        return Rect(0, 0, self.w, self.h)

    def get_flags(self):
        return self.flags

    def get_alpha(self):
        return self._alpha

    def copy(self):
        s = Surface((self.w, self.h), self.flags)
        s._opaque_box = self._opaque_box
        s._alpha = self._alpha
        return s

    def convert(self, *a):
        return self

    def convert_alpha(self, *a):
        self.flags |= SRCALPHA
        return self

    def set_alpha(self, a, flags=0):
        self._alpha = a

    def set_colorkey(self, *a):
        pass

    def fill(self, color, rect=None, special_flags=0):
        return Rect(rect) if rect is not None else Rect(0, 0, self.w, self.h)

    def set_at(self, pos, color):
        pass

    def get_at(self, pos):
        return (0, 0, 0, 0)

    def set_clip(self, rect=None):
        self._clip = Rect(rect) if rect is not None else None

    def get_clip(self):
        return Rect(self._clip) if self._clip is not None else Rect(0, 0, self.w, self.h)

    def subsurface(self, *a):
        r = Rect(a[0]) if len(a) == 1 else Rect(*a)
        if r.x < 0 or r.y < 0 or r.right > self.w or r.bottom > self.h:
            raise ValueError("subsurface вне поверхности: %r в %dx%d" % (r, self.w, self.h))
        return Surface((r.w, r.h), self.flags)

    def blit(self, src, dest, area=None, special_flags=0):
        if isinstance(dest, Rect) or (hasattr(dest, "__len__") and len(dest) == 4):
            x, y = dest[0], dest[1]
        else:
            x, y = dest[0], dest[1]
        w, h = (area[2], area[3]) if area is not None else src.get_size()
        if _LOG[0]:
            BLITS.append((self, src, int(x), int(y), int(w), int(h),
                          Rect(self._clip) if self._clip is not None else None))
        return Rect(int(x), int(y), int(w), int(h))

    def blits(self, seq, doreturn=1):
        return [self.blit(*item) for item in seq]

    def __repr__(self):
        return "<Surface(%dx%d)>" % (self.w, self.h)


# ---------------------------------------------------------------------- Event
class Event(object):
    def __init__(self, type_, dict_=None, **kw):
        self.type = type_
        d = dict(dict_ or {})
        d.update(kw)
        self.__dict__.update(d)
        self.dict = d

    def __repr__(self):
        return "<Event(%d %r)>" % (self.type, self.dict)


# ------------------------------------------------------------------ подмодули
class _Display(object):
    def __init__(self):
        self.surface = None
        self.caption = ""
        self.flips = 0

    def set_mode(self, size, flags=0, depth=0, vsync=0):
        self.surface = Surface(size)
        return self.surface

    def get_surface(self):
        return self.surface

    def set_caption(self, s, *a):
        self.caption = s

    def flip(self):
        self.flips += 1

    def update(self, *a):
        self.flips += 1

    def Info(self):
        info = types.SimpleNamespace()
        info.current_w, info.current_h = 1920, 1080
        return info

    def get_window_size(self):
        return self.surface.get_size() if self.surface else (0, 0)

    def toggle_fullscreen(self):
        pass

    def quit(self):
        pass


class _Draw(object):
    @staticmethod
    def rect(surf, color, rect, width=0, **kw):
        return Rect(rect)

    @staticmethod
    def circle(surf, color, center, radius, width=0, **kw):
        return Rect(center[0] - radius, center[1] - radius, radius * 2, radius * 2)

    @staticmethod
    def line(surf, color, start, end, width=1):
        return Rect(min(start[0], end[0]), min(start[1], end[1]),
                    abs(end[0] - start[0]) + 1, abs(end[1] - start[1]) + 1)

    @staticmethod
    def lines(surf, color, closed, points, width=1):
        return Rect(0, 0, 0, 0)

    @staticmethod
    def polygon(surf, color, points, width=0):
        return Rect(0, 0, 0, 0)

    @staticmethod
    def arc(surf, color, rect, start, stop, width=1):
        return Rect(rect)

    @staticmethod
    def ellipse(surf, color, rect, width=0):
        return Rect(rect)


class _Transform(object):
    @staticmethod
    def scale(surf, size, dest=None):
        return Surface((int(size[0]), int(size[1])), surf.get_flags())

    @staticmethod
    def smoothscale(surf, size, dest=None):
        return Surface((int(size[0]), int(size[1])), surf.get_flags())

    @staticmethod
    def scale_by(surf, k):
        return Surface((int(surf.get_width() * k), int(surf.get_height() * k)), surf.get_flags())

    @staticmethod
    def flip(surf, x, y):
        return Surface(surf.get_size(), surf.get_flags())

    @staticmethod
    def rotate(surf, angle):
        return Surface(surf.get_size(), surf.get_flags())


class _Image(object):
    """Загрузка PNG: настоящий размер берём через Pillow, пиксели не держим."""

    @staticmethod
    def load(path):
        w = h = 8
        box = None
        try:
            from PIL import Image
            with Image.open(path) as im:
                w, h = im.size
                if im.mode in ("RGBA", "LA", "P"):
                    bb = im.convert("RGBA").getbbox()
                    if bb:
                        box = (bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1])
        except Exception:
            if not os.path.exists(path):
                raise error("нет файла %s" % path)
        s = Surface((w, h), SRCALPHA)
        s._opaque_box = box
        return s

    @staticmethod
    def save(surf, path):
        pass


class _Font(object):
    """Системный шрифт-заглушка: метрики пропорциональны размеру."""

    def __init__(self, path=None, size=12):
        self.size_px = max(4, int(size))
        self._cw = max(3, int(self.size_px * 0.5))

    def size(self, text):
        return (self._cw * len(str(text)), self.size_px)

    def render(self, text, aa=True, color=None, bg=None):
        w, h = self.size(text)
        return Surface((max(1, w), max(1, h)), SRCALPHA)

    def get_linesize(self):
        return self.size_px + 2

    def get_height(self):
        return self.size_px

    def set_bold(self, *a):
        pass


class _FontMod(object):
    Font = _Font

    @staticmethod
    def init():
        pass

    @staticmethod
    def get_init():
        return True

    @staticmethod
    def SysFont(name, size, bold=False, italic=False):
        return _Font(None, size)

    @staticmethod
    def get_default_font():
        return "stub.ttf"


class _MusicMod(object):
    def __init__(self):
        self.cur = None
        self.vol = 1.0
        self.playing = False

    def load(self, path):
        self.cur = path

    def play(self, loops=0, start=0.0, fade_ms=0):
        self.playing = True

    def stop(self):
        self.playing = False

    def fadeout(self, ms):
        self.playing = False

    def set_volume(self, v):
        self.vol = v

    def get_volume(self):
        return self.vol

    def get_busy(self):
        return self.playing

    def unload(self):
        self.cur = None

    def queue(self, path):
        pass


class _Mixer(object):
    def __init__(self):
        self.music = _MusicMod()
        self.ready = False

    def init(self, *a, **kw):
        self.ready = True

    def pre_init(self, *a, **kw):
        pass

    def quit(self):
        self.ready = False

    def get_init(self):
        return (22050, -16, 2) if self.ready else None

    def set_num_channels(self, n):
        pass

    def Sound(self, *a, **kw):
        return types.SimpleNamespace(play=lambda *x, **y: None, set_volume=lambda v: None)


class _EventMod(object):
    def __init__(self):
        self.queue = []

    def get(self, *a, **kw):
        out, self.queue = self.queue, []
        return out

    def post(self, ev):
        self.queue.append(ev)
        return True

    def pump(self):
        pass

    def clear(self, *a, **kw):
        self.queue = []

    def peek(self, *a, **kw):
        return bool(self.queue)

    def set_allowed(self, *a):
        pass

    def wait(self):
        return self.queue.pop(0) if self.queue else Event(0)


class _KeyMod(object):
    """state — словарь {код: нажата}; тесты подменяют его напрямую."""

    def __init__(self):
        self.state = {}
        self.mods = 0

    def get_pressed(self):
        st = self.state

        class _Keys(object):
            def __getitem__(self, k):
                return bool(st.get(k, False))

            def __len__(self):
                return 512
        return _Keys()

    def get_mods(self):
        return self.mods

    def set_repeat(self, *a):
        pass

    def name(self, k):
        return chr(k) if 32 <= k < 127 else "key%d" % k


class _MouseMod(object):
    def __init__(self):
        self.pos = (0, 0)
        self.buttons = (False, False, False)

    def get_pos(self):
        return self.pos

    def get_pressed(self, num_buttons=3):
        return tuple(self.buttons) + (False,) * max(0, num_buttons - 3)

    def set_visible(self, v):
        pass

    def get_focused(self):
        return True


class _Clock(object):
    def __init__(self):
        self.t = 0

    def tick(self, fps=0):
        step = int(1000.0 / fps) if fps else 16
        self.t += step
        _TIME.ticks += step
        return step

    def tick_busy_loop(self, fps=0):
        return self.tick(fps)

    def get_fps(self):
        return 60.0


class _TimeMod(object):
    Clock = _Clock

    def __init__(self):
        self.ticks = 0

    def get_ticks(self):
        return self.ticks

    def delay(self, ms):
        self.ticks += int(ms)

    def wait(self, ms):
        self.ticks += int(ms)

    def set_timer(self, *a, **kw):
        pass


_TIME = _TimeMod()


# ------------------------------------------------------------------ установка
def install():
    """Собирает модуль-заглушку и подменяет им pygame в sys.modules."""
    m = types.ModuleType("pygame")
    for k, v in list(globals().items()):
        if (k.startswith(("K_", "KMOD_", "BLEND_")) or k in (
                "SRCALPHA", "FULLSCREEN", "RESIZABLE", "DOUBLEBUF", "HWSURFACE", "QUIT",
                "KEYDOWN", "KEYUP", "MOUSEBUTTONDOWN", "MOUSEBUTTONUP", "MOUSEMOTION",
                "USEREVENT", "Rect", "Surface", "Event", "error", "BLITS", "blit_log")):
            setattr(m, k, v)
    m.display = _Display()
    m.draw = _Draw()
    m.transform = _Transform()
    m.image = _Image()
    m.font = _FontMod()
    m.mixer = _Mixer()
    m.event = _EventMod()
    m.key = _KeyMod()
    m.mouse = _MouseMod()
    m.time = _TIME
    m.version = types.SimpleNamespace(ver="stub-1.0", vernum=(2, 1, 0))
    m.init = lambda *a, **kw: (6, 0)
    m.quit = lambda *a, **kw: None
    m.get_init = lambda: True
    m.get_error = lambda: ""
    m.set_error = lambda *a: None
    m.Color = lambda *a: tuple(a)
    m.mask = types.SimpleNamespace(from_surface=lambda s, t=127: None)
    sys.modules["pygame"] = m
    return m
