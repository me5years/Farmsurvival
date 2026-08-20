# -*- coding: utf-8 -*-
"""Пиксельный шрифт из спрайтов: у каждой буквы, цифры и знака — свой PNG.

Рендерит строки, кэширует результат, умеет обводку, тень, выравнивание и
перенос по ширине. Если спрайты шрифта почему-то не загрузились, мягко
откатывается на системный шрифт pygame — игра не падает.
"""
import pygame

WHITE = (255, 255, 255)


class PixelFont(object):
    def __init__(self, assets, scale=2, tracking=1, line_gap=3):
        self.a = assets
        self.scale = int(scale)
        self.tracking = tracking
        self.line_gap = line_gap
        self.glyph_h = 7
        self._glyphs = {}
        self._cache = {}
        self._fallback = None
        for key, img in assets.raw.items():
            if key.startswith("font/g"):
                try:
                    self._glyphs[chr(int(key[6:], 16))] = img
                except ValueError:
                    pass
        self.ok = len(self._glyphs) > 20
        if not self.ok:
            self._fallback = pygame.font.Font(None, 8 * max(1, scale) * 2)

    # ------------------------------------------------------------ метрики
    def _glyph(self, ch):
        g = self._glyphs.get(ch)
        if g is None:
            g = self._glyphs.get(ch.upper())
        if g is None:
            g = self._glyphs.get(ch.lower())
        return g

    def char_w(self, ch, scale=None):
        s = self.scale if scale is None else scale
        g = self._glyph(ch)
        return ((g.get_width() if g is not None else 3) + self.tracking) * s

    def height(self, scale=None):
        s = self.scale if scale is None else scale
        return self.glyph_h * s

    def size(self, text, scale=None):
        s = self.scale if scale is None else scale
        text = str(text)
        if not self.ok:
            w = 0
            for ln in text.split("\n"):
                w = max(w, self._fallback.size(ln)[0])
            lines = text.count("\n") + 1
            return (w, self._fallback.size("A")[1] * lines + (lines - 1) * self.line_gap)
        lines = str(text).split("\n")
        w = 0
        for ln in lines:
            lw = sum(self.char_w(ch, s) for ch in ln)
            w = max(w, max(0, lw - self.tracking * s))
        h = len(lines) * self.height(s) + (len(lines) - 1) * self.line_gap * s
        return (w, h)

    # ------------------------------------------------------------ рендер
    def render(self, text, color=WHITE, scale=None, outline=None, shadow=False):
        s = self.scale if scale is None else int(scale)
        text = str(text)
        key = (text, tuple(color), s, tuple(outline) if outline else None, bool(shadow))
        surf = self._cache.get(key)
        if surf is not None:
            return surf
        if not self.ok:
            surf = self._fallback.render(text, True, color)
            self._cache[key] = surf
            return surf
        w, h = self.size(text, s)
        pad = s if (outline or shadow) else 0
        surf = pygame.Surface((max(1, w + pad * 2), max(1, h + pad * 2)), pygame.SRCALPHA)
        body = self._plain(text, color, s)
        if outline:
            oc = self._plain(text, outline, s)
            for dx, dy in ((-s, 0), (s, 0), (0, -s), (0, s), (-s, -s), (s, -s), (-s, s), (s, s)):
                surf.blit(oc, (pad + dx, pad + dy))
        elif shadow:
            sh = self._plain(text, (0, 0, 0), s)
            surf.blit(sh, (pad + s, pad + s))
        surf.blit(body, (pad, pad))
        if len(self._cache) > 2500:
            self._cache.clear()
        self._cache[key] = surf
        return surf

    def _plain(self, text, color, s):
        w, h = self.size(text, s)
        surf = pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)
        y = 0
        for ln in text.split("\n"):
            x = 0
            for ch in ln:
                g = self._glyph(ch)
                if g is not None:
                    gw, gh = g.get_size()
                    big = pygame.transform.scale(g, (gw * s, gh * s))
                    tinted = big.copy()
                    tinted.fill(tuple(color) + (255,), special_flags=pygame.BLEND_RGBA_MULT)
                    surf.blit(tinted, (x, y))
                x += self.char_w(ch, s)
            y += self.height(s) + self.line_gap * s
        return surf

    # ------------------------------------------------------------ помощники
    def draw(self, target, text, pos, color=WHITE, scale=None, align="left",
             outline=None, shadow=False, max_w=None):
        if max_w:
            text = self.fit(text, max_w, scale)
        img = self.render(text, color, scale, outline, shadow)
        x, y = pos
        if align == "center":
            x -= img.get_width() // 2
        elif align == "right":
            x -= img.get_width()
        target.blit(img, (int(x), int(y)))
        return img.get_rect(topleft=(int(x), int(y)))

    # ------------------------------------------------------- обрезка/перенос
    def fit(self, text, max_w, scale=None, ellipsis=".."):
        """Обрезает строку по ФАКТИЧЕСКОЙ ширине (не по числу символов).

        Возвращает текст, который гарантированно рисуется не шире max_w.
        """
        text = str(text)
        s = self.scale if scale is None else scale
        if max_w is None or max_w <= 0 or self.width(text, s) <= max_w:
            return text
        ew = self.width(ellipsis, s)
        if ew > max_w:                       # места нет даже под многоточие
            ellipsis, ew = "", 0
        out, w = "", 0
        for ch in text:
            cw = self.char_w(ch, s)
            if w + cw + ew > max_w:
                break
            out += ch
            w += cw
        return (out.rstrip() + ellipsis) if out else ellipsis

    def width(self, text, scale=None):
        return self.size(text, scale)[0]

    def wrap(self, text, max_w, scale=None, max_lines=None):
        """Перенос по ширине. Длинные слова (ссылки, ники) режутся по буквам,
        переводы строк в тексте сохраняются, лишние строки схлопываются."""
        s = self.scale if scale is None else scale
        max_w = max(1, int(max_w or 1))
        out = []
        for para in str(text).split("\n"):
            line = ""
            for word in para.split(" "):
                while self.width(word, s) > max_w:      # слово шире строки — рубим
                    cut, w = "", 0
                    for ch in word:
                        cw = self.char_w(ch, s)
                        if w + cw > max_w and cut:
                            break
                        cut += ch
                        w += cw
                    if line:
                        out.append(line)
                        line = ""
                    out.append(cut)
                    word = word[len(cut):]
                probe = (line + " " + word).strip()
                if line and self.width(probe, s) > max_w:
                    out.append(line)
                    line = word
                else:
                    line = probe
            out.append(line)
        while len(out) > 1 and not out[-1]:
            out.pop()
        if max_lines and len(out) > max_lines:
            out = out[:max_lines]
            out[-1] = self.fit(out[-1] + "..", max_w, s)
        return out or [""]
