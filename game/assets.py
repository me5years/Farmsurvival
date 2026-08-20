# -*- coding: utf-8 -*-
"""Загрузка спрайтов и музыки + пиксельный шрифт.

Ключевые улучшения:
  * icon() обрезает прозрачные поля и масштабирует целым числом — предметы в
    инвентаре больше не выглядят мелкими и «косыми»;
  * оверлеи предмета в руке (hands/...) и глифы шрифта (font/...) грузятся
    вместе с остальными спрайтами;
  * музыка переключается в отдельном потоке — переход между биомами больше не
    даёт фриз на главном кадре.
"""
import os
import threading

import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
SPRITE_DIR = os.path.join(ASSETS, "sprites")
MUSIC_DIR = os.path.join(ASSETS, "music")


class Assets(object):
    def __init__(self, scale=2):
        self.scale = scale
        self.sprites = {}      # "cat/name" -> Surface (уже увеличенный)
        self.raw = {}          # "cat/name" -> Surface 1:1
        self.music = {}        # имя -> путь
        self.font = None
        self.font_big = None
        self.font_small = None
        self.pix = None        # PixelFont (спрайтовый шрифт)
        self._icons = {}

    # ------------------------------------------------------------ спрайты
    def load(self, progress=None):
        if not os.path.isdir(SPRITE_DIR):
            raise RuntimeError("Нет папки assets/sprites — запусти tools/build_assets.py")
        files = []
        for cat in sorted(os.listdir(SPRITE_DIR)):
            d = os.path.join(SPRITE_DIR, cat)
            if not os.path.isdir(d):
                continue
            for fn in sorted(os.listdir(d)):
                if fn.endswith(".png"):
                    files.append((cat, fn, os.path.join(d, fn)))
        big_cats = ("font",)         # шрифт держим 1:1, масштабируем при рендере
        for i, (cat, fn, path) in enumerate(files):
            key = "%s/%s" % (cat, fn[:-4])
            img = pygame.image.load(path).convert_alpha()
            self.raw[key] = img
            if cat in big_cats:
                self.sprites[key] = img
            else:
                self.sprites[key] = pygame.transform.scale(
                    img, (img.get_width() * self.scale, img.get_height() * self.scale))
            if progress and i % 200 == 0:
                progress(i / float(len(files)))
        if os.path.isdir(MUSIC_DIR):
            for fn in sorted(os.listdir(MUSIC_DIR)):
                if fn.endswith((".ogg", ".wav")):
                    self.music[os.path.splitext(fn)[0]] = os.path.join(MUSIC_DIR, fn)
        self.font = pygame.font.Font(None, 22)
        self.font_big = pygame.font.Font(None, 44)
        self.font_small = pygame.font.Font(None, 18)
        from game.pixfont import PixelFont
        self.pix = PixelFont(self, scale=2)
        return len(self.sprites)

    # ------------------------------------------------------------ доступ
    def get(self, key, flip=False):
        s = self.sprites.get(key)
        if s is None:
            s = self.sprites.get("items/coin")
        if flip and s is not None:
            fkey = key + "|flip"
            f = self.sprites.get(fkey)
            if f is None:
                f = pygame.transform.flip(s, True, False)
                self.sprites[fkey] = f
            return f
        return s

    def has(self, key):
        return key in self.sprites

    def hand(self, item_key, dirn, anim, frame, flip=False):
        """Оверлей «предмет в руке» для конкретной позы (или None)."""
        if not item_key:
            return None
        return self.get("hands/%s_%s_%s_%d" % (item_key, dirn, anim, frame), flip) \
            if self.has("hands/%s_%s_%s_%d" % (item_key, dirn, anim, frame)) else None

    def icon(self, key, size=None):
        """Аккуратная иконка предмета: обрезаем пустоту, увеличиваем целым числом."""
        src = self.raw.get(key) or self.raw.get("items/coin")
        if src is None:
            return None
        if not size:
            return src
        ck = "%s@%d" % (key, size)
        got = self._icons.get(ck)
        if got is not None:
            return got
        rect = src.get_bounding_rect() if hasattr(src, "get_bounding_rect") else None
        if rect and rect.w > 0 and rect.h > 0:
            trimmed = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            trimmed.blit(src, (0, 0), rect)
        else:
            trimmed = src
        w, h = trimmed.get_size()
        k = max(1, int(min(size / float(w), size / float(h))))
        if k > 1:
            trimmed = pygame.transform.scale(trimmed, (w * k, h * k))
        elif max(w, h) > size:                    # очень крупный спрайт — впишем
            f = size / float(max(w, h))
            trimmed = pygame.transform.scale(trimmed, (max(1, int(w * f)), max(1, int(h * f))))
        out = pygame.Surface((size, size), pygame.SRCALPHA)
        out.blit(trimmed, ((size - trimmed.get_width()) // 2,
                           (size - trimmed.get_height()) // 2))
        self._icons[ck] = out
        return out

    def scaled(self, key, w, h, flip=False):
        """Спрайт, растянутый под размер (кэшируется) — для кнопок и панелей."""
        ck = "%s#%dx%d%s" % (key, w, h, "f" if flip else "")
        got = self.sprites.get(ck)
        if got is None:
            src = self.get(key, flip)
            if src is None:
                return None
            got = pygame.transform.scale(src, (max(1, int(w)), max(1, int(h))))
            self.sprites[ck] = got
        return got


class MusicMan(object):
    """Переключение треков с кроссфейдом. Загрузка файла — в отдельном потоке,
    поэтому смена биома/боссовой темы не роняет кадры."""

    def __init__(self, assets, volume=.55):
        self.a = assets
        self.cur = None
        self.want = None
        self.volume = volume
        self.ok = False
        self.enabled = True
        self._lock = threading.Lock()
        self._busy = False
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            self.ok = True
        except Exception:
            self.ok = False

    def play(self, name, fade=900):
        if not self.ok or not self.enabled or not name or name == self.cur or name == self.want:
            return
        path = self.a.music.get(name)
        if not path:
            return
        self.want = name
        if self._busy:
            return
        self._busy = True
        threading.Thread(target=self._worker, args=(name, path, fade), daemon=True).start()

    def _worker(self, name, path, fade):
        try:
            with self._lock:
                if self.cur:
                    try:
                        pygame.mixer.music.fadeout(min(400, fade))
                    except Exception:
                        pass
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(self.volume if self.enabled else 0.0)
                pygame.mixer.music.play(-1, fade_ms=fade)
                self.cur = name
        except Exception:
            self.cur = None
        finally:
            self._busy = False
            if self.want and self.want != self.cur:
                nxt, self.want = self.want, None
                self.play(nxt, fade)

    def set_volume(self, v):
        self.volume = max(0.0, min(1.0, v))
        self.enabled = self.volume > 0
        if self.ok:
            try:
                pygame.mixer.music.set_volume(self.volume)
            except Exception:
                pass

    def toggle(self):
        self.set_volume(0 if self.volume > 0 else .55)

    def stop(self):
        if self.ok:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        self.cur = self.want = None
