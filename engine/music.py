# -*- coding: utf-8 -*-
"""Процедурный саундтрек на numpy: лобби, тема каждого биома и каждого босса.
Никаких сэмплов — всё синтезируется: осцилляторы, ADSR, FM-колокола, шумовые
барабаны, гребенчатый ревер. Экспорт в WAV (и OGG, если есть ffmpeg)."""
import math
import os
import shutil
import struct
import subprocess
import wave

import numpy as np

SR = 22050          # частота дискретизации (хватает для чиптюн-оркестра, файлы мелкие)

# ------------------------------------------------------------------ ноты
NOTE = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7,
        'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
SCALES = {
    "major":            (0, 2, 4, 5, 7, 9, 11),
    "minor":            (0, 2, 3, 5, 7, 8, 10),
    "harmonic_minor":   (0, 2, 3, 5, 7, 8, 11),
    "dorian":           (0, 2, 3, 5, 7, 9, 10),
    "phrygian_dominant": (0, 1, 4, 5, 7, 8, 10),
    "lydian":           (0, 2, 4, 6, 7, 9, 11),
    "pentatonic":       (0, 2, 4, 7, 9),
    "pent_minor":       (0, 3, 5, 7, 10),
    "whole_tone":       (0, 2, 4, 6, 8, 10),
    "locrian":          (0, 1, 3, 5, 6, 8, 10),
}


def hz(note, octave=4):
    """hz('A', 4) -> 440.0"""
    return 440.0 * (2 ** ((NOTE[note] - 9 + (octave - 4) * 12) / 12.0))


def scale_hz(root, scale, degree, octave=3):
    """Ступень лада (может выходить за октаву в обе стороны)."""
    steps = SCALES[scale]
    n = len(steps)
    oct_off, idx = divmod(degree, n)
    semi = steps[idx] + 12 * oct_off
    return hz(root, octave) * (2 ** (semi / 12.0))


# ------------------------------------------------------------------ утилиты
def adsr(n, a=.01, d=.1, s=.7, r=.2):
    a_n, d_n, r_n = int(SR * a), int(SR * d), int(SR * r)
    a_n = min(a_n, n)
    d_n = min(d_n, max(0, n - a_n))
    r_n = min(r_n, max(0, n - a_n - d_n))
    s_n = max(0, n - a_n - d_n - r_n)
    env = np.concatenate([
        np.linspace(0, 1, a_n, endpoint=False) if a_n else np.zeros(0),
        np.linspace(1, s, d_n, endpoint=False) if d_n else np.zeros(0),
        np.full(s_n, s),
        np.linspace(s, 0, r_n) if r_n else np.zeros(0),
    ])
    if len(env) < n:
        env = np.concatenate([env, np.zeros(n - len(env))])
    return env[:n]


def _phase(freq, n, vib=0.0, vrate=5.0, glide=0.0):
    t = np.arange(n) / float(SR)
    f = np.full(n, float(freq))
    if glide:
        f = f * np.linspace(1.0 + glide, 1.0, n)
    if vib:
        f = f * (1.0 + vib * np.sin(2 * math.pi * vrate * t))
    return 2 * math.pi * np.cumsum(f) / SR


def osc(kind, freq, n, vib=0.0, detune=0.0, glide=0.0):
    ph = _phase(freq, n, vib, 5.0, glide)
    if kind == "sine":
        w = np.sin(ph)
    elif kind == "tri":
        w = 2.0 / math.pi * np.arcsin(np.sin(ph))
    elif kind == "saw":
        w = 2.0 * (ph / (2 * math.pi) % 1.0) - 1.0
    elif kind == "square":
        w = np.sign(np.sin(ph))
    elif kind == "pulse":
        w = np.where((ph / (2 * math.pi) % 1.0) < .25, 1.0, -1.0)
    elif kind == "noise":
        w = np.random.uniform(-1, 1, n)
    else:
        w = np.sin(ph)
    if detune:
        ph2 = _phase(freq * (1 + detune), n, vib, 4.3, glide)
        w = .6 * w + .5 * (2.0 * (ph2 / (2 * math.pi) % 1.0) - 1.0)
    return w


def lowpass(x, cutoff):
    """Однополюсный ФНЧ (дешёвый и стабильный)."""
    if cutoff >= SR / 2.0:
        return x
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):        # numpy-версия рекурсии через lfilter не нужна: треки короткие
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def lowpass_fast(x, cutoff):
    """Быстрый ФНЧ через свёртку скользящим средним (для длинных буферов)."""
    k = max(1, int(SR / max(60.0, cutoff)))
    if k <= 1:
        return x
    ker = np.hanning(k * 2 + 1)
    ker /= ker.sum()
    return np.convolve(x, ker, mode="same")


def reverb(x, mix=.3, decay=.42, delays=(0.031, 0.047, 0.071, 0.093)):
    out = np.copy(x)
    for i, d in enumerate(delays):
        dn = int(d * SR)
        if dn <= 0 or dn >= len(x):
            continue
        echo = np.zeros_like(x)
        g = decay * (0.85 ** i)
        buf = np.copy(x)
        for rep in range(1, 5):
            sh = dn * rep
            if sh >= len(x):
                break
            echo[sh:] += buf[:-sh] * (g ** rep)
        out += echo * mix
    return out


def delay_fx(x, time=0.24, feedback=.3, mix=.25):
    dn = int(time * SR)
    if dn <= 0 or dn >= len(x):
        return x
    out = np.copy(x)
    tap = np.copy(x)
    for rep in range(1, 6):
        sh = dn * rep
        if sh >= len(x):
            break
        out[sh:] += tap[:-sh] * (feedback ** rep) * mix * 4
    return out


class Track(object):
    """Буфер трека с примитивами «поставить нотуinstrument в момент t»."""

    def __init__(self, seconds):
        self.n = int(seconds * SR)
        self.buf = np.zeros(self.n)

    # ---- вспомогательное ----
    def add(self, at, wave_, gain=1.0):
        i = int(at * SR)
        if i >= self.n or len(wave_) == 0:
            return
        j = min(self.n, i + len(wave_))
        self.buf[i:j] += wave_[:j - i] * gain

    # ---- инструменты ----
    def pluck(self, at, freq, dur, gain=.5, kind="tri", bright=1.0):
        n = int(dur * SR)
        w = osc(kind, freq, n) * adsr(n, .004, .10 * bright, .25, dur * .55)
        w += .25 * osc("sine", freq * 2, n) * adsr(n, .004, .05, .1, dur * .3)
        self.add(at, w, gain)

    def bell(self, at, freq, dur, gain=.4, ratio=3.5, index=6.0):
        """FM-колокол: зимняя/пещерная атмосфера."""
        n = int(dur * SR)
        t = np.arange(n) / float(SR)
        mod = np.sin(2 * math.pi * freq * ratio * t) * index * np.exp(-t * 5)
        w = np.sin(2 * math.pi * freq * t + mod) * np.exp(-t * 2.2)
        self.add(at, w, gain)

    def pad(self, at, freqs, dur, gain=.22, cutoff=1800, kind="saw"):
        n = int(dur * SR)
        acc = np.zeros(n)
        for f in freqs:
            acc += osc(kind, f, n, vib=.004, detune=.008)
        acc /= max(1, len(freqs))
        acc = lowpass_fast(acc, cutoff) * adsr(n, dur * .25, dur * .2, .8, dur * .35)
        self.add(at, acc, gain)

    def bass(self, at, freq, dur, gain=.5, kind="tri"):
        n = int(dur * SR)
        w = osc(kind, freq, n) * adsr(n, .01, .08, .8, dur * .3)
        w += .4 * osc("sine", freq / 2.0, n) * adsr(n, .01, .1, .7, dur * .3)
        self.add(at, w, gain)

    def brass(self, at, freq, dur, gain=.4):
        """Медь для боссов: saw + быстрый фильтр + вибрато."""
        n = int(dur * SR)
        w = osc("saw", freq, n, vib=.006, detune=.012)
        w = lowpass_fast(w, 2600) * adsr(n, .03, .12, .75, dur * .3)
        self.add(at, w, gain)

    def choir(self, at, freqs, dur, gain=.3):
        n = int(dur * SR)
        acc = np.zeros(n)
        for f in freqs:
            for k, amp in ((1, 1.0), (2, .35), (3, .18), (4, .1)):
                acc += amp * osc("sine", f * k, n, vib=.008 + .002 * k, detune=.004)
        acc /= max(1, len(freqs) * 2.0)
        acc *= adsr(n, dur * .3, dur * .2, .85, dur * .4)
        self.add(at, acc, gain)

    def flute(self, at, freq, dur, gain=.32):
        n = int(dur * SR)
        w = osc("sine", freq, n, vib=.012) + .12 * osc("noise", freq, n)
        w = lowpass_fast(w, 2200) * adsr(n, .06, .1, .8, dur * .35)
        self.add(at, w, gain)

    def kick(self, at, gain=.9, f0=110, f1=42, dur=.28):
        n = int(dur * SR)
        t = np.arange(n) / float(SR)
        f = f1 + (f0 - f1) * np.exp(-t * 24)
        w = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
        self.add(at, w, gain)

    def taiko(self, at, gain=.85, f0=170, dur=.5):
        n = int(dur * SR)
        t = np.arange(n) / float(SR)
        f = f0 * np.exp(-t * 3.2) + 55
        body = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 5.5)
        skin = np.random.uniform(-1, 1, n) * np.exp(-t * 40) * .35
        self.add(at, body + skin, gain)

    def snare(self, at, gain=.5, dur=.16, tone=1.0):
        n = int(dur * SR)
        t = np.arange(n) / float(SR)
        w = np.random.uniform(-1, 1, n) * np.exp(-t * 26)
        w += .3 * np.sin(2 * math.pi * 190 * tone * t) * np.exp(-t * 22)
        self.add(at, w, gain)

    def hat(self, at, gain=.22, dur=.06):
        n = int(dur * SR)
        t = np.arange(n) / float(SR)
        w = np.random.uniform(-1, 1, n) * np.exp(-t * 70)
        self.add(at, w * 0.7, gain)

    def tom(self, at, gain=.45, f=150, dur=.22):
        n = int(dur * SR)
        t = np.arange(n) / float(SR)
        w = np.sin(2 * math.pi * (f * np.exp(-t * 5) + 60) * t) * np.exp(-t * 12)
        self.add(at, w, gain)

    def drip(self, at, gain=.3):
        n = int(.25 * SR)
        t = np.arange(n) / float(SR)
        f = 1400 * np.exp(-t * 20) + 320
        w = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 16)
        self.add(at, w, gain)

    def wind(self, gain=.10, cutoff=700):
        w = np.random.uniform(-1, 1, self.n)
        w = lowpass_fast(w, cutoff)
        lfo = .5 + .5 * np.sin(2 * math.pi * .07 * np.arange(self.n) / SR)
        self.buf += w * lfo * gain

    def rumble(self, gain=.16, freq=42):
        t = np.arange(self.n) / float(SR)
        w = np.sin(2 * math.pi * freq * t) * (.6 + .4 * np.sin(2 * math.pi * .12 * t))
        self.buf += w * gain

    # ---- финализация ----
    def finish(self, rev=.28, dly=None, peak=.89, loop_at=None):
        """loop_at — длина в секундах, кратная тактам: трек обрезается ровно по
        сетке, а «хвост» ревера заворачивается в начало → шва на цикле не слышно."""
        out = self.buf
        if dly:
            out = delay_fx(out, *dly)
        if rev:
            out = reverb(out, mix=rev)
        if loop_at:
            L = int(loop_at * SR)
            if 0 < L < len(out):
                tail = out[L:]
                head = out[:L].copy()
                k = min(len(tail), L)
                head[:k] += tail[:k]          # хвост ревера уезжает в начало цикла
                out = head
        m = np.max(np.abs(out)) or 1.0
        out = out / m * peak
        # мягкое насыщение — чуть «ламповее» и без клиппинга
        out = np.tanh(out * 1.25) / math.tanh(1.25)
        return out


def save_wav(path, mono, stereo_spread=.12):
    """Пишем 16-бит стерео (лёгкий псевдо-стерео разлёт)."""
    d = int(SR * stereo_spread * 0.01)
    left = mono
    right = np.concatenate([np.zeros(d), mono[:-d]]) if d else mono
    inter = np.empty(len(mono) * 2)
    inter[0::2] = left
    inter[1::2] = right
    data = (np.clip(inter, -1, 1) * 32767).astype('<i2').tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data)


def to_ogg(wav_path, remove_wav=True, quality="1"):
    """Конвертация в OGG, если в системе есть ffmpeg. Возвращает итоговый путь."""
    ff = shutil.which("ffmpeg")
    if not ff:
        return wav_path
    ogg = os.path.splitext(wav_path)[0] + ".ogg"
    try:
        subprocess.check_call([ff, "-y", "-loglevel", "error", "-i", wav_path,
                               "-c:a", "libvorbis", "-q:a", quality, ogg])
    except Exception:
        return wav_path
    if remove_wav and os.path.exists(ogg):
        os.remove(wav_path)
    return ogg


# ================================================================ ТРЕКИ
def _grid(bars, bpm, beats=4):
    spb = 60.0 / bpm
    return spb, bars * beats * spb


def lobby_theme(seconds=48):
    """Тёплая ностальгическая тема меню: арпеджио + флейта + мягкие барабаны."""
    bpm, root, scale = 96, 'F', "major"
    spb, _ = _grid(1, bpm)
    t = Track(seconds + 4)
    prog = ((0, 4), (5, 4), (3, 4), (4, 4))          # I-vi-IV-V (ступенями)
    rnd = np.random.RandomState(11)
    pos = 0.0
    bar = 0
    while pos < seconds - 4 * spb:
        deg, _ = prog[bar % len(prog)]
        chord = [scale_hz(root, scale, deg + k, 3) for k in (0, 2, 4)]
        t.pad(pos, chord, 4 * spb, gain=.20, cutoff=1500)
        t.bass(pos, scale_hz(root, scale, deg, 2), spb * 1.8, gain=.42)
        t.bass(pos + 2 * spb, scale_hz(root, scale, deg + 4, 2), spb * 1.4, gain=.34)
        for i in range(8):                            # арпеджио
            f = scale_hz(root, scale, deg + (0, 2, 4, 6, 4, 2, 0, 2)[i], 4)
            t.pluck(pos + i * spb * .5, f, spb * .55, gain=.24, kind="tri")
        if bar % 2 == 0:                              # мелодия флейтой
            for i, st in enumerate((0, 2, 4, 3)):
                t.flute(pos + i * spb, scale_hz(root, scale, deg + st + 7, 4),
                        spb * .9, gain=.24 + .04 * rnd.rand())
        for b in range(4):
            t.kick(pos + b * spb, gain=.42)
            t.hat(pos + b * spb + spb * .5, gain=.14)
        if bar % 4 == 3:
            t.snare(pos + 3.5 * spb, gain=.3)
        pos += 4 * spb
        bar += 1
    return t.finish(rev=.34, dly=(.30, .25, .18), loop_at=pos)


def biome_theme(name, seconds=56):
    """Атмосферные темы биомов: у каждого свой лад, тембр и перкуссия."""
    cfg = {
        "farm":   dict(bpm=100, root='C', scale="major", pads=.18, mood="bright"),
        "forest": dict(bpm=84, root='G', scale="dorian", pads=.22, mood="warm"),
        "winter": dict(bpm=68, root='A', scale="minor", pads=.24, mood="bells"),
        "jungle": dict(bpm=112, root='E', scale="pent_minor", pads=.18, mood="tribal"),
        "desert": dict(bpm=92, root='D', scale="phrygian_dominant", pads=.20, mood="dry"),
        "swamp":  dict(bpm=72, root='B', scale="locrian", pads=.22, mood="murk"),
        "cave":   dict(bpm=60, root='F', scale="minor", pads=.26, mood="dark"),
    }[name]
    bpm, root, scale = cfg["bpm"], cfg["root"], cfg["scale"]
    spb = 60.0 / bpm
    t = Track(seconds + 4)
    rnd = np.random.RandomState(abs(hash(name)) % 9999)

    if cfg["mood"] in ("dark", "murk"):
        t.rumble(gain=.18, freq=40 if cfg["mood"] == "dark" else 46)
    if cfg["mood"] in ("dry", "bells"):
        t.wind(gain=.09 if cfg["mood"] == "dry" else .07, cutoff=900)

    prog = {"bright": ((0, 3, 4), (5, 3, 4), (3, 3, 4), (4, 3, 4)),
            "warm": ((0, 3, 4), (4, 3, 4), (2, 3, 4), (5, 3, 4)),
            "bells": ((0, 3, 4), (2, 3, 4), (5, 3, 4), (4, 3, 4)),
            "tribal": ((0, 3, 4), (3, 3, 4), (0, 3, 4), (4, 3, 4)),
            "dry": ((0, 3, 4), (1, 3, 4), (0, 3, 4), (4, 3, 4)),
            "murk": ((0, 3, 4), (6, 3, 4), (2, 3, 4), (5, 3, 4)),
            "dark": ((0, 3, 4), (5, 3, 4), (3, 3, 4), (0, 3, 4))}[cfg["mood"]]
    pos, bar = 0.0, 0
    while pos < seconds - 4 * spb:
        deg = prog[bar % len(prog)][0]
        chord = [scale_hz(root, scale, deg + k, 3) for k in (0, 2, 4)]
        t.pad(pos, chord, 4 * spb, gain=cfg["pads"],
              cutoff=900 if cfg["mood"] in ("dark", "murk") else 1700)
        t.bass(pos, scale_hz(root, scale, deg, 2), 3.2 * spb, gain=.40)
        m = cfg["mood"]
        if m == "bright":
            for i in range(8):
                if rnd.rand() < .8:
                    t.pluck(pos + i * spb * .5, scale_hz(root, scale, deg + (0, 2, 4, 2)[i % 4], 4),
                            spb * .5, gain=.22)
            for b in range(4):
                t.kick(pos + b * spb, gain=.36)
                t.hat(pos + b * spb + .5 * spb, gain=.12)
        elif m == "warm":
            for i in (0, 3, 5):
                t.pluck(pos + i * spb * .75, scale_hz(root, scale, deg + rnd.randint(0, 5), 4),
                        spb * 1.1, gain=.20, kind="sine")
            if bar % 2 == 0:
                t.flute(pos + spb, scale_hz(root, scale, deg + 4, 4), spb * 1.6, gain=.20)
            t.kick(pos, gain=.3)
            t.tom(pos + 2.5 * spb, gain=.22, f=120)
        elif m == "bells":
            for i in (0, 2, 3):
                t.bell(pos + i * spb, scale_hz(root, scale, deg + (0, 4, 7)[i % 3], 5),
                       spb * 2.2, gain=.30, ratio=2.01, index=4.0)
            if bar % 2 == 1:
                t.choir(pos, [scale_hz(root, scale, deg + k, 4) for k in (0, 2)], 4 * spb, gain=.16)
        elif m == "tribal":
            for b in range(8):
                if b % 2 == 0:
                    t.tom(pos + b * spb * .5, gain=.40, f=150 + (b % 4) * 30)
                if b % 4 == 3:
                    t.snare(pos + b * spb * .5, gain=.26, tone=1.4)
            t.kick(pos, gain=.5)
            t.kick(pos + 1.5 * spb, gain=.4)
            if bar % 2 == 0:
                for i in range(4):
                    t.flute(pos + i * spb, scale_hz(root, scale, deg + rnd.randint(0, 4), 5),
                            spb * .8, gain=.22)
        elif m == "dry":
            for i in range(6):
                t.pluck(pos + i * spb * .66, scale_hz(root, scale, deg + (0, 1, 4, 3)[i % 4], 4),
                        spb * .6, gain=.20, kind="square", bright=.6)
            t.tom(pos, gain=.34, f=180)
            t.tom(pos + 1.75 * spb, gain=.26, f=140)
            t.hat(pos + 2.5 * spb, gain=.14)
        elif m == "murk":
            t.choir(pos, [scale_hz(root, scale, deg + k, 3) for k in (0, 3)], 4 * spb, gain=.18)
            for i in range(3):
                if rnd.rand() < .7:
                    t.drip(pos + rnd.rand() * 4 * spb, gain=.22)
            t.kick(pos, gain=.28, f0=90, f1=38)
        else:  # dark / cave
            t.choir(pos, [scale_hz(root, scale, deg + k, 3) for k in (0, 2)], 4 * spb, gain=.20)
            for i in range(2):
                t.bell(pos + (1 + i * 2) * spb, scale_hz(root, scale, deg + (0, 5)[i], 5),
                       spb * 3, gain=.20, ratio=1.41, index=7.0)
            if rnd.rand() < .6:
                t.drip(pos + rnd.rand() * 4 * spb, gain=.26)
        pos += 4 * spb
        bar += 1
    return t.finish(rev=.42 if cfg["mood"] in ("dark", "murk") else .32,
                    dly=(.33, .28, .16), loop_at=pos)


BOSS_MUSIC = {
    # имя: (bpm, тоника, лад, характер)
    "boss_treant":        (132, 'E', "minor", "forest_wrath"),
    "boss_frost_archmage": (138, 'C', "harmonic_minor", "frost_storm"),
    "boss_spider_queen":  (150, 'D', "locrian", "creeping"),
    "boss_sand_wyrm":     (144, 'A', "phrygian_dominant", "sand_fury"),
    "boss_bog_horror":    (126, 'F', "locrian", "abyss"),
    "boss_stone_golem":   (120, 'G', "minor", "titan"),
    "boss_cave_serpent":  (156, 'B', "harmonic_minor", "crystal_rage"),
    "boss_harvest_king":  (140, 'D', "minor", "harvest_doom"),
}


def boss_theme(name, seconds=64):
    """Эпик: тайко, медь, хор, остинато баса, тритоновые стабы."""
    bpm, root, scale, mood = BOSS_MUSIC[name]
    spb = 60.0 / bpm
    t = Track(seconds + 4)
    rnd = np.random.RandomState(abs(hash(name)) % 9999)
    t.rumble(gain=.14, freq=38)

    # интро: удар + нарастающий хор
    t.taiko(0.0, gain=1.0, f0=200, dur=.9)
    t.choir(0.0, [scale_hz(root, scale, k, 3) for k in (0, 2, 4)], 4 * spb, gain=.26)

    pos, bar = 0.0, 0
    prog_map = {
        "forest_wrath": (0, 5, 3, 4),
        "frost_storm": (0, 4, 5, 0),
        "creeping": (0, 1, 5, 4),
        "sand_fury": (0, 1, 4, 0),
        "abyss": (0, 6, 2, 5),
        "titan": (0, 3, 5, 4),
        "crystal_rage": (0, 4, 6, 4),
        "harvest_doom": (0, 5, 4, 3),
    }
    prog = prog_map[mood]
    while pos < seconds - 4 * spb:
        deg = prog[bar % len(prog)]
        low = scale_hz(root, scale, deg, 1)
        # остинато баса (16-е)
        for i in range(8):
            t.bass(pos + i * spb * .5, low * (2 if i % 4 == 3 else 1), spb * .45,
                   gain=.48, kind="saw")
        # аккордовый слой
        t.pad(pos, [scale_hz(root, scale, deg + k, 3) for k in (0, 2, 4)], 4 * spb,
              gain=.16, cutoff=1400)
        t.choir(pos, [scale_hz(root, scale, deg + k, 3) for k in (0, 4)], 4 * spb, gain=.20)
        # барабаны
        for b in range(4):
            t.taiko(pos + b * spb, gain=.75 if b % 2 == 0 else .55,
                    f0=190 if b % 2 == 0 else 150)
            t.hat(pos + b * spb + .5 * spb, gain=.16)
        if bar % 2 == 1:
            t.snare(pos + 3.25 * spb, gain=.4, tone=1.2)
            t.snare(pos + 3.5 * spb, gain=.45, tone=1.3)
            t.snare(pos + 3.75 * spb, gain=.5, tone=1.4)
        # медь / лид
        if mood in ("titan", "forest_wrath", "harvest_doom"):
            for i, st in enumerate((0, 3, 4, 3)):
                t.brass(pos + i * spb, scale_hz(root, scale, deg + st, 3), spb * .95, gain=.34)
        elif mood in ("frost_storm", "crystal_rage"):
            for i in range(8):
                t.pluck(pos + i * spb * .5, scale_hz(root, scale, deg + (0, 4, 7, 4)[i % 4], 5),
                        spb * .45, gain=.24, kind="square", bright=.5)
            t.bell(pos, scale_hz(root, scale, deg, 5), 3 * spb, gain=.26, ratio=2.01, index=5.0)
        elif mood == "creeping":
            for i in range(6):
                t.pluck(pos + i * spb * .66, scale_hz(root, scale, deg + rnd.randint(0, 6), 4),
                        spb * .5, gain=.22, kind="pulse")
            t.brass(pos + 2 * spb, scale_hz(root, scale, deg + 6, 3), spb * 1.4, gain=.26)
        elif mood == "sand_fury":
            for i in range(8):
                t.pluck(pos + i * spb * .5, scale_hz(root, scale, deg + (0, 1, 4, 1)[i % 4], 4),
                        spb * .45, gain=.24, kind="saw", bright=.7)
            t.brass(pos + 3 * spb, scale_hz(root, scale, deg + 4, 3), spb, gain=.3)
        else:  # abyss
            t.brass(pos, scale_hz(root, scale, deg, 2), 2 * spb, gain=.34)
            t.brass(pos + 2 * spb, scale_hz(root, scale, deg + 6, 2), 2 * spb, gain=.30)
            if rnd.rand() < .5:
                t.drip(pos + rnd.rand() * 4 * spb, gain=.3)
        # тритоновый стаб в конце фразы
        if bar % 4 == 3:
            t.brass(pos + 3.5 * spb, scale_hz(root, scale, deg, 3) * (2 ** (6 / 12.0)),
                    spb * .5, gain=.42)
            t.taiko(pos + 3.5 * spb, gain=.9, f0=210)
        pos += 4 * spb
        bar += 1
    return t.finish(rev=.30, dly=(.26, .22, .14), peak=.94, loop_at=pos)


TRACKS = {}
TRACKS["lobby"] = lambda: lobby_theme()
for _b in ("farm", "forest", "winter", "jungle", "desert", "swamp", "cave"):
    TRACKS["biome_%s" % _b] = (lambda bb=_b: biome_theme(bb))
for _n in BOSS_MUSIC:
    TRACKS["%s" % _n] = (lambda nn=_n: boss_theme(nn))


def build_all(out_dir, ogg=True, verbose=True):
    os.makedirs(out_dir, exist_ok=True)
    made = []
    for name, fn in TRACKS.items():
        np.random.seed(abs(hash(name)) % 100000)
        audio = fn()
        wav = os.path.join(out_dir, name + ".wav")
        save_wav(wav, audio)
        path = to_ogg(wav) if ogg else wav
        made.append(path)
        if verbose:
            print("  music: %-24s %5.1fs %6.0f KB" % (os.path.basename(path),
                                                      len(audio) / float(SR),
                                                      os.path.getsize(path) / 1024.0))
    return made
