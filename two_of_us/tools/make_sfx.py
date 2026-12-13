#!/usr/bin/env python3
"""Synthetiseur des effets sonores de 'Two of Us' (100% code : numpy + scipy, aucun echantillon, aucun reseau).

    python tools/make_sfx.py                 # regenere TOUS les sons de tools/sfx_catalogue.py -> assets/audio/sfx/<nom>.wav
    python tools/make_sfx.py door_knock good # regenere seulement ceux-la

Sortie : WAV mono 44100 Hz 16 bits. Deterministe (graine = nom du son). Pour remplacer un son par un vrai enregistrement,
deposez simplement un fichier du meme nom (mp3/ogg/wav) dans assets/audio/sfx/ : le jeu prend mp3, ogg, puis wav.
Pour changer un son : modifiez sa fonction ci-dessous (chaque son = une fonction decoree par @sfx("nom")) puis relancez.
"""
import os, sys, zlib, wave
import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sfx_catalogue as CAT

OUT = os.path.join(ROOT, "assets", "audio", "sfx")
SR = 44100
RNG = np.random.default_rng(0)
PEAK_DB = {"ui": -6, "stinger": -4, "fx": -7, "step": -9, "foley": -5, "ambience": -8}   # niveau crete par categorie
REG = {}

# C majeur / A mineur
C5, D5, E5, G5, A5, B5 = 523.25, 587.33, 659.25, 783.99, 880.0, 987.77
C6, E6, G6, A6 = 1046.5, 1318.5, 1568.0, 1760.0


def sfx(name):
    def deco(fn):
        REG[name] = fn
        return fn
    return deco


# ============================================================== briques de synthese
def T(d):
    return np.arange(int(round(d * SR))) / SR


def noise(d):
    return RNG.standard_normal(int(round(d * SR)))


def ex(d, tau):
    return np.exp(-T(d) / tau)


def _sos(kind, f, order):
    return signal.butter(order, f, btype=kind, fs=SR, output="sos")


def lp(x, f, order=2):
    return signal.sosfilt(_sos("low", min(f, SR * 0.45), order), x)


def hp(x, f, order=2):
    return signal.sosfilt(_sos("high", min(f, SR * 0.45), order), x)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(_sos("band", [lo, min(hi, SR * 0.45)], order), x)


def nrm(x):
    return x / (np.percentile(np.abs(x), 99.5) + 1e-12)


def sinc(f, d, tau=None):
    s = np.sin(2 * np.pi * f * T(d))
    return s * ex(d, tau) if tau else s


def modal(freqs, taus, amps, d, jit=0.0):
    """Synthese modale : somme de sinusoides amorties (ceramique, bois, metal...)."""
    t = T(d)
    out = np.zeros_like(t)
    for f, tau, a in zip(freqs, taus, amps):
        f = f * (1 + jit * RNG.standard_normal())
        out += a * np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
    return out


def osc(f, kind="sin"):
    ph = np.cumsum(f) / SR
    if kind == "sin":
        return np.sin(2 * np.pi * ph)
    if kind == "saw":
        return 2 * (ph % 1) - 1
    if kind == "tri":
        return 2 * np.abs(2 * (ph % 1) - 1) - 1
    return np.sign(np.sin(2 * np.pi * ph))


def pts(d, points):
    """Enveloppe lineaire par morceaux : [(t, valeur), ...]."""
    return np.interp(T(d), [p[0] for p in points], [p[1] for p in points])


def smoothrand(d, rate):
    s = lp(noise(d), rate, 1)
    return s / (np.std(s) + 1e-12)


def gran(d, rate, depth=0.6):
    """Modulation 'granuleuse' dans [1-depth, 1] (eau, terre, friction)."""
    return 1 - depth + depth * (0.5 + 0.5 * np.tanh(smoothrand(d, rate)))


def canvas(d):
    return np.zeros(int((d + 0.5) * SR))


def add(out, sig, t0, g=1.0):
    i = int(round(t0 * SR))
    if i < 0 or i >= len(out):
        return
    j = min(len(out), i + len(sig))
    out[i:j] += g * sig[:j - i]


def rv(x, rt=0.4, wet=0.25, damp=5000):
    """Petite reverberation : convolution avec un bruit a decroissance exponentielle."""
    n = int(rt * SR)
    ir = RNG.standard_normal(n) * np.exp(-np.arange(n) / SR / (rt / 6.9))
    ir = lp(ir, damp, 1)
    ir[:int(0.008 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-12
    w = signal.fftconvolve(x, ir)
    y = np.zeros(len(w))
    y[:len(x)] += x
    return y + wet * w * (np.sqrt(np.mean(x ** 2)) / (np.sqrt(np.mean(w ** 2)) + 1e-12)) * 1.0


def crackle(d, points, lo, hi, power=2.5):
    """Froissement : impulsions aleatoires (densite variable) filtrees."""
    t = T(d)
    r = np.interp(t, [p[0] for p in points], [p[1] for p in points])
    hit = RNG.random(len(t)) < r / SR
    imp = hit * (RNG.random(len(t)) ** power) * np.where(RNG.random(len(t)) < 0.5, -1, 1)
    y = bp(imp, lo, hi, 2)
    return np.tanh(y / (3 * np.std(y) + 1e-12))


def stickslip(d, rate, lo, hi):
    n = bp(noise(d), lo, hi)
    m = np.clip(0.45 + 0.8 * smoothrand(d, rate), 0, None) ** 1.5
    return nrm(n * m)


def bubble(f0, d=0.05):
    t = T(d)
    f = f0 * (1 + 3.5 * t / d * 0.6)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (d / 3))


def mbox(f, d=0.8, tau=0.35, bright=1.0):
    """Timbre boite a musique / celesta : partiels legerement inharmoniques + petit clic de marteau."""
    t = T(d)
    out = np.zeros_like(t)
    for r, a, k in ((1, 1, 1), (2.0, 0.33, 0.5), (3.01, 0.16 * bright, 0.3), (5.4, 0.07 * bright, 0.15)):
        out += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (tau * k))
    out += 0.06 * bp(noise(d), 3000, 9000) * np.exp(-t / 0.004)
    return out


def marimba(f, d=0.5, tau=0.12):
    t = T(d)
    out = np.zeros_like(t)
    for r, a, k in ((1, 1, 1), (3.9, 0.3, 0.3), (9.2, 0.1, 0.12)):
        out += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (tau * k))
    out += 0.12 * lp(noise(d), 1500) * np.exp(-t / 0.006)
    return out


def pluck(f, d=0.3, tau=0.1):
    t = T(d)
    out = np.zeros_like(t)
    for k in range(1, 9):
        out += (1 / k ** 1.2) * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (tau / k ** 0.6))
    return out


def ceramic(f, d=0.4, tau=0.1, jit=0.01):
    x = modal([f, f * 2.32, f * 4.1, f * 6.3], [tau, tau * .6, tau * .35, tau * .2], [1, .55, .3, .15], d, jit)
    return x + 0.5 * bp(noise(d), 2000, 7000) * np.exp(-T(d) / 0.004)


def thud(f, d=0.25, tau=0.07, lpf=500):
    return sinc(f, d, tau) + 0.7 * lp(noise(d), lpf) * np.exp(-T(d) / (tau * 0.5))


def seq(out, notes, t0, step, fn, g=1.0, gains=None):
    for i, f in enumerate(notes):
        add(out, fn(f), max(0.0, t0 + i * step + RNG.normal(0, 0.002)), g * (gains[i] if gains else 1.0))


def wah_saw(freqs, d, lo=450, hi=2400, w=None):
    """Son de trombone bouche : dent de scie + filtre qui s'ouvre puis se referme ('wah')."""
    s = osc(freqs, "saw")
    dark, bright = lp(s, lo), lp(s, hi)
    w = w if w is not None else np.sin(np.pi * np.linspace(0, 1, len(s)))
    return dark * (1 - w) + bright * w + 0.3 * osc(freqs, "sin")


# ============================================================== INTERFACE
def _blip(f, wood=0.3):
    d = 0.03
    x = sinc(f, d, 0.009) + wood * sinc(f * 2.4, d, 0.005) + 0.15 * bp(noise(d), 1500, 5000) * ex(d, 0.002)
    return x


@sfx("blip")
def _():
    return _blip(1100)


@sfx("blip_narrator")
def _():
    return _blip(520, 0.45)


@sfx("blip_emma")
def _():
    return _blip(900)


@sfx("blip_adam")
def _():
    return _blip(650, 0.35)


@sfx("tick")
def _():
    d = 0.045
    return modal([1900, 950], [0.012, 0.02], [1, 0.5], d) + 0.6 * bp(noise(d), 1500, 5000) * ex(d, 0.003)


@sfx("confirm")
def _():
    out = canvas(0.14)
    add(out, marimba(E5, 0.14, 0.07), 0)
    add(out, marimba(A5, 0.14, 0.08), 0.06, 0.9)
    return out


@sfx("back")
def _():
    out = canvas(0.12)
    add(out, marimba(A5, 0.12, 0.06), 0, 0.8)
    add(out, marimba(E5, 0.12, 0.07), 0.055)
    return out


@sfx("choose")
def _():
    return pluck(660, 0.14, 0.09) + 0.3 * bp(noise(0.14), 1200, 4000) * ex(0.14, 0.003)


@sfx("pause")
def _():
    d = 0.3
    t = T(d)
    body = np.sin(2 * np.pi * np.cumsum(150 * (55 / 150) ** (t / d)) / SR) * np.exp(-t / 0.09)
    wh = lp(noise(d), 1400) * pts(d, [(0, 0), (0.02, 1), (0.3, 0)])
    wh = lp(wh, 400, 1) * 0.8
    return body + 0.5 * wh


@sfx("page_turn")
def _():
    d = 0.35
    sw = bp(noise(d), 1500, 7000) * pts(d, [(0, 0), (0.07, 0.9), (0.14, 0.4), (0.25, 0.8), (0.35, 0)]) * gran(d, 90, 0.5)
    cr = crackle(d, [(0, 200), (0.35, 50)], 2500, 9000) * 0.5
    return nrm(sw) + cr


@sfx("journal_write")
def _():
    out = canvas(0.7)
    for t0, ln in ((0.02, 0.18), (0.26, 0.2), (0.5, 0.15)):
        s = stickslip(ln, 40, 2500, 6500) * pts(ln, [(0, 0), (0.03, 1), (ln - 0.04, 0.8), (ln, 0)])
        add(out, s, t0, 0.8)
        add(out, bp(noise(ln), 300, 800) * pts(ln, [(0, 0), (0.05, 1), (ln, 0)]), t0, 0.15)
    return out


@sfx("card")
def _():
    out = canvas(1.3)
    seq(out, [C6, E6, G6], 0.0, 0.2, lambda f: mbox(f, 1.0, 0.45), 1.0, [0.8, 0.9, 1.0])
    return rv(out, 0.9, 0.3)


@sfx("start")
def _():
    out = canvas(1.0)
    seq(out, [C5, E5, G5, C6, E6], 0.0, 0.09, lambda f: 0.6 * marimba(f, 0.8, 0.2) + 0.6 * mbox(f, 0.8, 0.3), 1.0, [.7, .75, .8, .9, 1.0])
    return rv(out, 0.5, 0.25)


@sfx("pop")
def _():
    d = 0.1
    t = T(d)
    f = 400 + 900 * np.minimum(t / 0.03, 1)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.02) + 0.2 * bp(noise(d), 1500, 5000) * np.exp(-t / 0.004)


# ============================================================== STINGERS
@sfx("good")
def _():
    out = canvas(0.75)
    seq(out, [C5, E5, G5, C6], 0.0, 0.085, lambda f: 0.7 * marimba(f, 0.6, 0.18) + 0.5 * mbox(f, 0.6, 0.25), 1.0, [.75, .8, .9, 1.1])
    return rv(out, 0.3, 0.25)


@sfx("bad")
def _():
    d = 0.7
    out = canvas(d)
    t1 = T(0.22)
    f1 = 392 * np.ones(len(t1))
    n1 = wah_saw(f1, 0.22, 400, 1800) * pts(0.22, [(0, 0), (0.015, 1), (0.17, 0.9), (0.22, 0)])
    t2 = T(0.4)
    f2 = 311 * (0.93 ** (np.clip(t2 - 0.12, 0, None) / 0.28)) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t2))
    n2 = wah_saw(f2, 0.4, 400, 1800, w=0.2 + 0.7 * np.sin(np.pi * np.minimum(t2 / 0.3, 1))) * pts(0.4, [(0, 0), (0.015, 1), (0.28, 0.8), (0.4, 0)])
    add(out, n1, 0)
    add(out, n2, 0.23)
    return rv(out, 0.2, 0.12)


@sfx("clue")
def _():
    out = canvas(0.9)
    seq(out, [A5, C6, E6, A6], 0.0, 0.12, lambda f: mbox(f, 0.7, 0.3, 1.3), 1.0, [.7, .75, .85, 1.0])
    t = T(0.5)
    add(out, 0.12 * bp(noise(0.5), 5000, 10000) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t)) * pts(0.5, [(0, 0), (0.1, 1), (0.5, 0)]), 0.4)
    return rv(out, 0.7, 0.35)


@sfx("stat_up")
def _():
    return modal([1568, 2349], [0.08, 0.05], [1, 0.4], 0.25)


@sfx("stat_down")
def _():
    d = 0.25
    t = T(d)
    f = 330 * (250 / 330) ** (t / d)
    return lp(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.08) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.04), 1500)


@sfx("womp")
def _():
    d = 1.0
    out = canvas(d)
    notes = [(311, 0.0, 0.18), (294, 0.2, 0.18), (277, 0.4, 0.18), (262, 0.6, 0.4)]
    for i, (f, t0, ln) in enumerate(notes):
        t = T(ln)
        last = i == 3
        fc = f * (0.9 ** (t / ln) if last else np.ones(len(t))) * (1 + (0.015 * np.sin(2 * np.pi * 5 * t) if last else 0))
        w = np.sin(np.pi * np.minimum(t / (ln * 0.75), 1)) * 0.9 + 0.1
        s = wah_saw(fc, ln, 350, 2000, w) * pts(ln, [(0, 0), (0.012, 1), (ln * 0.8, 0.85), (ln, 0)])
        add(out, s, t0)
    return rv(out, 0.25, 0.1)


@sfx("found")
def _():
    d = 0.7
    out = canvas(d)
    for f, t0, ln in ((523.25, 0.0, 0.13), (783.99, 0.15, 0.5)):
        t = T(ln)
        fc = f * (1 + 0.006 * np.sin(2 * np.pi * 6 * t))
        s = osc(fc, "saw") * 0.6 + osc(fc, "square") * 0.25
        s = bp(s, 600, 1400) + 0.5 * bp(s, 1800, 2800)
        s *= pts(ln, [(0, 0), (0.015, 1), (ln * 0.6, 0.8), (ln, 0)])
        add(out, s, t0)
    return rv(out, 0.25, 0.15)


@sfx("reveal")
def _():
    out = canvas(2.4)
    notes = [C5, E5, G5, C6, E6, G6]
    seq(out, notes, 0.05, 0.2, lambda f: mbox(f, 1.4, 0.4), 1.0, [.55, .6, .65, .75, .85, .9])
    for f, g in ((C6, .35), (E6, .3), (G6, .3), (2093, .2)):
        add(out, mbox(f, 1.1, 0.5), 1.3 + RNG.uniform(0, 0.03), g)
    for k in range(4):
        add(out, mbox(RNG.choice([2093, 2637, 3136]), 0.5, 0.15), 1.5 + k * 0.12, 0.12)
    return rv(out, 0.8, 0.3)


@sfx("drumroll")
def _():
    d = 1.1
    out = canvas(d)
    n = 0.95
    t = T(n)
    rate = 14 + 26 * t / n
    pulses = (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(rate) / SR)) ** 2
    amp = np.interp(t, [0, n], [0.15, 1])
    sn = bp(noise(n), 1500, 7500) * pulses * amp + 0.25 * sinc(190, n) * pulses * amp
    add(out, sn, 0)
    add(out, hp(noise(0.5), 4000) * ex(0.5, 0.15), 0.96, 0.4)
    add(out, mbox(2093, 0.5, 0.2), 0.96, 0.35)
    return rv(out, 0.3, 0.15)


@sfx("caught")
def _():
    d = 0.8
    out = canvas(d)

    def hit(f0, ln, tau, vib=0.0):
        t = T(ln)
        f = f0 * (1 + 0.6 * np.exp(-t / 0.03)) * (1 + vib * np.sin(2 * np.pi * 6 * t))
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / tau)
        body += 0.4 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR) * np.exp(-t / (tau * 0.5))
        return body + 0.5 * lp(noise(ln), 700) * np.exp(-t / 0.03)
    add(out, hit(110, 0.3, 0.1), 0)
    add(out, hit(92, 0.5, 0.2, 0.03), 0.28)
    return rv(out, 0.35, 0.2)


# ============================================================== EFFETS D'ICONES
@sfx("heart")
def _():
    out = canvas(0.5)
    add(out, mbox(G5, 0.5, 0.2), 0, 0.8)
    add(out, mbox(C6, 0.45, 0.22), 0.1)
    add(out, mbox(3136, 0.3, 0.1), 0.17, 0.2)
    return rv(out, 0.3, 0.25)


@sfx("anger")
def _():
    d = 0.6
    t = T(d)
    rum = lp(noise(d), 180) * (0.6 + 0.4 * np.sin(2 * np.pi * 22 * t)) * pts(d, [(0, 0), (0.03, 1), (0.35, 0.8), (0.6, 0)])
    rum = nrm(rum) + 0.35 * lp(osc(55 * np.ones(len(t)), "saw"), 220) * pts(d, [(0, 0), (0.05, 1), (0.6, 0)])
    hiss = hp(noise(d), 5000) * pts(d, [(0, 0), (0.15, 0), (0.3, 0.6), (0.6, 0)]) * 0.35
    return rum + nrm(hiss) * 0.3


@sfx("question")
def _():
    d = 0.45
    t = T(d)
    f = 240 * np.exp(1.2 * t / d) * (1 + 0.05 * np.sin(2 * np.pi * 28 * t) * np.exp(-t / 0.2))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.35 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return x * pts(d, [(0, 0), (0.01, 1), (0.15, 0.9), (0.45, 0)])


@sfx("sweat")
def _():
    out = canvas(0.4)
    add(out, bubble(1100, 0.05), 0)
    t = T(0.14)
    g = lp(np.sin(2 * np.pi * np.cumsum(260 - 140 * t / 0.14) / SR) + 0.3 * lp(noise(0.14), 500), 900) * pts(0.14, [(0, 0), (0.02, 1), (0.14, 0)])
    add(out, g, 0.16, 0.8)
    return rv(out, 0.15, 0.1)


@sfx("sparkle")
def _():
    out = canvas(0.6)
    for t0, f in zip((0, 0.09, 0.19), (2093, 2637, 3136)):
        add(out, mbox(f * (1 + RNG.normal(0, 0.003)), 0.4, 0.12, 0.6), t0, 0.8)
    return rv(out, 0.4, 0.25)


@sfx("bubbles")
def _():
    out = canvas(0.7)
    for t0 in sorted(RNG.uniform(0, 0.62, 5)):
        add(out, bubble(RNG.uniform(600, 1900), 0.06), t0, RNG.uniform(0.6, 1.0))
    add(out, bubble(1500, 0.07), 0.64, 0.4)
    return out


@sfx("dust")
def _():
    d = 0.35
    return lp(noise(d), 600) * pts(d, [(0, 0), (0.012, 1), (0.1, 0.35), (0.35, 0)]) + 0.5 * sinc(80, d, 0.06)


@sfx("zzz")
def _():
    d = 0.8
    t = T(d)
    breath = bp(noise(d), 400, 900) * pts(d, [(0, 0), (0.3, 0.7), (0.5, 0.5), (0.8, 0)])
    f = (300 - 100 * t / d) * (1 + 0.04 * np.sin(2 * np.pi * 3 * t))
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * pts(d, [(0, 0), (0.25, 0.8), (0.5, 0.5), (0.8, 0)])
    return nrm(breath) * 0.5 + 0.6 * tone


# ============================================================== PAS
def _step(f, br=1.0, seed_tau=0.035):
    d = 0.14
    body = modal([f, f * 1.9], [seed_tau, 0.02], [1, 0.4], d)
    click = bp(noise(d), 700 * br, 2600 * br) * ex(d, 0.012) * 0.8
    heel = hp(noise(d), 3000) * ex(d, 0.004) * 0.15
    return rv(body + click + heel, 0.08, 0.12)


@sfx("step_1")
def _():
    return _step(150)


@sfx("step_2")
def _():
    return _step(175, 1.1)


@sfx("step_3")
def _():
    return _step(130, 0.9, 0.04)


@sfx("step_4")
def _():
    return _step(160, 1.0, 0.03)


def _tile(f, br=1.0):
    d = 0.1
    return (modal([f, f * 2.0, f * 3.26], [0.02, 0.012, 0.008], [1, 0.6, 0.3], d)
            + bp(noise(d), 2000 * br, 6000) * ex(d, 0.006) + 0.6 * sinc(190, d, 0.02))


@sfx("tile_1")
def _():
    return _tile(950)


@sfx("tile_2")
def _():
    return _tile(1050, 1.1)


@sfx("tile_3")
def _():
    return _tile(880, 0.9)


# ============================================================== FOLEY
@sfx("interact")
def _():
    d = 0.1
    return sinc(650, d, 0.02) * 0.8 + 0.4 * bp(noise(d), 1500, 4000) * ex(d, 0.003)


@sfx("door_knock")
def _():
    out = canvas(0.95)
    for t0, g in ((0.0, 1.0), (0.29 + RNG.normal(0, 0.01), 0.85), (0.57 + RNG.normal(0, 0.012), 0.95)):
        k = modal([140, 290, 560, 900], [0.05, 0.04, 0.025, 0.015], [1, 0.6, 0.4, 0.25], 0.3, 0.01)
        k += 0.8 * bp(noise(0.3), 500, 2000) * ex(0.3, 0.01)
        add(out, k, t0, g)
    return rv(out, 0.25, 0.2)


@sfx("door_open")
def _():
    d = 1.2
    out = canvas(d)
    add(out, modal([2000, 3200, 1300], [0.012, 0.008, 0.02], [1, 0.5, 0.4], 0.06) + 0.5 * bp(noise(0.06), 1500, 6000) * ex(0.06, 0.006), 0.0, 0.7)
    add(out, modal([1500, 2600], [0.008, 0.005], [1, 0.6], 0.04) + bp(noise(0.04), 1000, 5000) * ex(0.04, 0.004), 0.15, 1.0)
    # grincement : dent de scie a frequence qui derive + resonances de bois
    n = 0.8
    t = T(n)
    f = np.interp(t, [0, 0.3, 0.55, 0.8], [180, 230, 210, 270]) * (1 + 0.04 * smoothrand(n, 25) * 0.5)
    s = osc(f, "saw")
    cr = bp(s, 700, 1200) + 0.7 * bp(s, 1500, 2300) + 0.3 * bp(noise(n), 800, 3000) * 0.2
    cr *= pts(n, [(0, 0), (0.08, 0.7), (0.35, 1), (0.6, 0.7), (0.8, 0)]) * (0.6 + 0.4 * np.clip(0.6 + smoothrand(n, 20) * 0.5, 0, 1.4))
    add(out, nrm(cr), 0.3, 0.55)
    add(out, thud(90, 0.2, 0.05, 300), 1.0, 0.25)
    return rv(out, 0.25, 0.12)


def _dial(up):
    out = canvas(0.75)
    for i in range(6):
        k = i if up else 5 - i
        t0 = 0.02 + i * 0.085 + RNG.normal(0, 0.004)
        f = 1300 + k * 170
        c = modal([f, f * 2.3], [0.006, 0.004], [1, 0.5], 0.03) + 0.6 * bp(noise(0.03), 2000, 6000) * ex(0.03, 0.003)
        add(out, c, t0, 0.8)
    f = 1760 if up else 880
    b = (np.sin(2 * np.pi * f * T(0.16)) + 0.2 * np.sin(4 * np.pi * f * T(0.16))) * pts(0.16, [(0, 0), (0.005, 1), (0.12, 1), (0.16, 0)])
    add(out, b, 0.58, 0.35)
    return out


@sfx("dial_up")
def _():
    return _dial(True)


@sfx("dial_down")
def _():
    return _dial(False)


@sfx("heater_on")
def _():
    d = 1.9
    out = canvas(d)
    add(out, modal([2600, 4100], [0.004, 0.003], [1, 0.5], 0.03) + bp(noise(0.03), 2000, 8000) * ex(0.03, 0.003), 0, 0.9)
    n = d - 0.04
    fan = nrm(bp(noise(n), 250, 1400)) * pts(n, [(0, 0), (0.1, 0.05), (1.2, 0.7), (1.5, 0.7), (n, 0)]) * gran(n, 8, 0.2)
    hum = (sinc(100, n) * 0.3 + sinc(200, n) * 0.1) * pts(n, [(0, 0), (0.3, 0.1), (1.0, 0.5), (1.5, 0.5), (n, 0)])
    add(out, fan * 0.6 + hum, 0.04)
    for t0, g in ((0.45, 0.35), (0.95, 0.25)):
        add(out, modal([1400, 2210, 3130], [0.18, 0.12, 0.08], [1, 0.6, 0.3], 0.5, 0.01), t0, g)
    return rv(out, 0.2, 0.1)


@sfx("couch_drag")
def _():
    d = 0.95
    out = canvas(d)
    n = 0.75
    t = T(n)
    m = np.clip(0.5 + 0.8 * smoothrand(n, 14), 0, None) ** 1.5
    env = pts(n, [(0, 0), (0.05, 1), (0.6, 0.9), (n, 0)])
    fr = lp(noise(n), 700) * m * env
    rumble = bp(noise(n), 50, 180) * m * env * 2
    add(out, nrm(fr) * 0.7 + nrm(rumble) * 0.6, 0)
    add(out, thud(85, 0.3, 0.07, 300), 0.72, 0.9)
    return rv(out, 0.2, 0.1)


@sfx("couch_stuck")
def _():
    d = 0.55
    out = canvas(d)
    n = 0.4
    t = T(n)
    f = np.interp(t, [0, n], [95, 70]) * (1 + 0.03 * smoothrand(n, 30) * 0.5)
    gr = bp(osc(f, "saw"), 200, 700) * (0.6 + 0.4 * np.sin(2 * np.pi * 18 * t)) * pts(n, [(0, 0), (0.05, 1), (0.3, 0.8), (n, 0)])
    add(out, nrm(gr), 0, 0.6)
    add(out, thud(65, 0.25, 0.08, 300), 0.12, 0.8)
    add(out, thud(70, 0.2, 0.06, 300), 0.3, 0.6)
    return out


@sfx("plastic_rustle")
def _():
    d = 0.95
    cr = crackle(d, [(0, 40), (0.2, 250), (0.6, 300), (0.9, 60)], 3000, 9000)
    hiss = nrm(hp(noise(d), 4000)) * np.clip(0.4 + 0.3 * smoothrand(d, 12), 0, 1) * 0.6
    return (cr * 0.8 + hiss) * pts(d, [(0, 0), (0.03, 1), (0.8, 1), (0.95, 0)])


@sfx("cushion")
def _():
    d = 0.3
    return lp(noise(d), 500) * ex(d, 0.05) * 0.9 + sinc(85, d, 0.06) + 0.3 * lp(noise(d), 300) * ex(d, 0.1)


@sfx("coin_flip")
def _():
    d = 1.1
    out = canvas(d)

    def ring(dd, f=3100):
        return modal([f, f * 1.63, f * 2.32], [0.4, 0.25, 0.15], [1, 0.5, 0.25], dd)
    add(out, ring(0.5), 0, 0.5)
    n = 0.55
    t = T(n)
    rate = 8 + 40 * t / n
    am = 0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(rate) / SR)
    add(out, np.sin(2 * np.pi * 3300 * t) * am * pts(n, [(0, 0), (0.05, 0.4), (0.45, 0.4), (n, 0)]), 0.08, 0.25)
    for t0, g in ((0.66, 0.9), (0.76, 0.55), (0.84, 0.35), (0.9, 0.22), (0.94, 0.14)):
        add(out, ring(0.25, 3100 * RNG.uniform(0.98, 1.02)), t0, g)
        add(out, lp(noise(0.05), 1200) * ex(0.05, 0.01), t0, g * 0.5)
    r = 0.15
    add(out, np.sin(2 * np.pi * 3300 * T(r)) * (0.5 + 0.5 * np.sin(2 * np.pi * 90 * T(r))) * ex(r, 0.06), 0.96, 0.2)
    return rv(out, 0.2, 0.1)


@sfx("popcorn")
def _():
    d = 1.7
    out = canvas(d)
    rate = lambda t: 4 + 29 * np.exp(-((t - 0.85) / 0.5) ** 2)
    t = 0.05
    while t < 1.68:
        t += RNG.exponential(1 / 33)
        if RNG.random() < rate(t) / 33:
            f = RNG.uniform(500, 1100)
            a = RNG.uniform(0.3, 1.0)
            p = modal([f, f * 2.1], [0.012, 0.007], [1, 0.4], 0.06) + 0.8 * bp(noise(0.06), 900, 3500) * ex(0.06, 0.005)
            if a > 0.7:
                p += 0.6 * sinc(150, 0.06, 0.015)
            add(out, p, t, a)
    return rv(out, 0.12, 0.1)


@sfx("dice")
def _():
    d = 0.8
    out = canvas(d)
    t = 0.0
    while t < 0.25:
        t += RNG.exponential(1 / 45)
        f = RNG.uniform(1800, 3200)
        add(out, modal([f], [0.004], [1], 0.02) + 0.5 * bp(noise(0.02), 2000, 6000) * ex(0.02, 0.003), t, RNG.uniform(0.3, 0.6))
    t, gap, a = 0.32, 0.03, 0.9
    for k in range(9):
        add(out, modal([1100 * RNG.uniform(0.9, 1.1), 2300], [0.012, 0.008], [1, 0.6], 0.06) + 0.5 * lp(noise(0.06), 900) * ex(0.06, 0.01), t, a)
        t += gap
        gap *= 1.18
        a *= 0.85
    return rv(out, 0.12, 0.1)


@sfx("dishes_wash")
def _():
    d = 1.4
    out = canvas(d)
    n = 1.1
    tap = nrm(bp(noise(n), 1500, 7000)) * gran(n, 25, 0.45) * pts(n, [(0, 0), (0.04, 1), (0.9, 1), (n, 0)])
    add(out, tap, 0, 0.5)
    t = 0.0
    while t < 1.1:
        t += RNG.exponential(1 / 14)
        add(out, bubble(RNG.uniform(500, 1800), 0.05), t, 0.25)
    for t0 in (0.4, 0.78):
        add(out, ceramic(RNG.uniform(2200, 3000), 0.35, 0.08), t0, 0.5)
    sc = stickslip(0.45, 9, 2000, 5500) * pts(0.45, [(0, 0), (0.06, 1), (0.38, 0.8), (0.45, 0)])
    add(out, sc, 0.85, 0.5)
    return rv(out, 0.15, 0.1)


@sfx("dishes_pile")
def _():
    out = canvas(0.7)
    for t0, g in zip((0, 0.09, 0.19, 0.27, 0.40, 0.50), (0.8, 0.7, 0.6, 0.5, 0.4, 0.3)):
        add(out, ceramic(RNG.uniform(1800, 3800), 0.25, 0.05), t0, g)
    add(out, modal([900], [0.03], [1], 0.1) + 0.3 * bp(noise(0.1), 600, 2500) * ex(0.1, 0.01), 0.55, 0.4)
    return rv(out, 0.15, 0.1)


@sfx("plates_wobble")
def _():
    out = canvas(0.9)
    t, gap, a = 0.0, 0.17, 0.25
    while t < 0.72:
        add(out, ceramic(RNG.uniform(2400, 3200), 0.2, 0.05), t, a)
        t += gap
        gap *= 0.82
        a = min(0.85, a * 1.15)
    add(out, ceramic(2800, 0.4, 0.22), 0.78, 0.9)
    return rv(out, 0.12, 0.1)


@sfx("dish_crash")
def _():
    d = 1.1
    out = canvas(d)
    add(out, thud(95, 0.3, 0.06, 400), 0, 0.9)
    add(out, ceramic(1900, 0.5, 0.12), 0.02, 0.7)
    add(out, ceramic(2600, 0.5, 0.1), 0.06, 0.5)
    for _i in range(70):
        t0 = min(RNG.exponential(0.12), 0.9)
        f = RNG.uniform(1500, 8000)
        add(out, modal([f, f * 1.7], [RNG.uniform(0.008, 0.05)] * 2, [1, 0.4], 0.12), t0 + 0.02, RNG.uniform(0.1, 0.4))
    for t0 in (0.42, 0.62):
        add(out, ceramic(3100, 0.25, 0.06), t0, 0.3)
    return rv(out, 0.2, 0.15)


@sfx("splash")
def _():
    d = 0.5
    out = canvas(d)
    add(out, bp(noise(d), 500, 5000) * pts(d, [(0, 0), (0.01, 1), (0.15, 0.5), (d, 0)]) * gran(d, 60, 0.4), 0, 0.7)
    for _i in range(8):
        add(out, bubble(RNG.uniform(600, 1800), 0.05), RNG.uniform(0, 0.25), 0.4)
    add(out, thud(120, 0.2, 0.04, 600), 0, 0.5)
    return out


@sfx("water_pour")
def _():
    d = 1.2
    out = canvas(d)
    n = 1.0
    st = nrm(bp(noise(n), 700, 3800)) * gran(n, 30, 0.5) * pts(n, [(0, 0), (0.05, 1), (0.8, 0.9), (n, 0)])
    st = lp(st, 3000) * 1.2
    add(out, st, 0, 0.6)
    for t0 in (0.95, 1.03, 1.12):
        add(out, bubble(RNG.uniform(700, 1200), 0.06), t0, 0.5)
    return rv(out, 0.12, 0.08)


@sfx("plant_crash")
def _():
    d = 1.0
    out = canvas(d)
    add(out, thud(80, 0.3, 0.08, 400), 0, 1.0)
    add(out, ceramic(1100, 0.5, 0.12), 0.08, 0.7)
    add(out, ceramic(1700, 0.4, 0.09), 0.12, 0.5)
    for _i in range(25):
        t0 = RNG.uniform(0.15, 0.75)
        add(out, bp(noise(0.08), 500, 3500) * ex(0.08, 0.03), t0, RNG.uniform(0.1, 0.35))
    for _i in range(25):
        f = RNG.uniform(1200, 5000)
        add(out, modal([f], [RNG.uniform(0.01, 0.04)], [1], 0.1), RNG.uniform(0.1, 0.7), RNG.uniform(0.1, 0.3))
    return rv(out, 0.2, 0.12)


@sfx("plant_repot")
def _():
    d = 1.2
    out = canvas(d)
    sc = nrm(bp(noise(0.35), 400, 2500)) * gran(0.35, 40, 0.5) * pts(0.35, [(0, 0), (0.1, 1), (0.3, 0.8), (0.35, 0)])
    add(out, sc, 0, 0.6)
    for t0 in (0.45, 0.65):
        add(out, thud(130, 0.15, 0.04, 700), t0, 0.7)
    n = 0.3
    t = T(n)
    rate = 60 + 50 * t / n
    am = 0.4 + 0.6 * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(rate) / SR)) ** 2
    rip = nrm(hp(noise(n), 2500)) * am * pts(n, [(0, 0), (0.02, 1), (0.2, 0.8), (n, 0)])
    add(out, rip, 0.75, 0.5)
    return rv(out, 0.12, 0.08)


@sfx("box_shuffle")
def _():
    d = 0.8
    out = canvas(d)
    n = 0.55
    add(out, stickslip(n, 9, 300, 2500) * pts(n, [(0, 0), (0.05, 1), (0.45, 0.8), (n, 0)]), 0, 0.8)
    add(out, thud(100, 0.25, 0.05, 900), 0.6, 0.7)
    return rv(out, 0.12, 0.08)


@sfx("bag_rustle")
def _():
    d = 0.9
    cr = crackle(d, [(0, 10), (0.1, 120), (0.5, 160), (0.85, 20)], 1200, 5000)
    hiss = nrm(bp(noise(d), 2000, 6000)) * np.clip(0.4 + 0.3 * smoothrand(d, 10), 0, 1) * 0.45
    out = cr * 0.8 + hiss
    out += 0.5 * np.pad(lp(noise(0.08), 400) * ex(0.08, 0.04), (0, len(out) - int(0.08 * SR)))
    return out * pts(d, [(0, 0), (0.02, 1), (0.8, 1), (0.9, 0)])


@sfx("paper_rustle")
def _():
    d = 0.8
    cr = crackle(d, [(0, 10), (0.15, 90), (0.4, 60), (0.55, 150), (0.8, 10)], 2500, 8000)
    sw = nrm(bp(noise(d), 1500, 5000)) * pts(d, [(0, 0), (0.1, 0), (0.2, 0.4), (0.35, 0), (0.8, 0)])
    hiss = nrm(bp(noise(d), 2500, 7000)) * np.clip(0.3 + 0.3 * smoothrand(d, 10), 0, 1) * 0.4 * pts(d, [(0, 0), (0.1, 0.6), (0.6, 1), (0.8, 0)])
    return cr * 0.7 + sw * 0.3 + hiss


@sfx("phone_buzz")
def _():
    d = 0.8
    out = canvas(d)
    b = 0.26
    t = T(b)
    for t0 in (0.0, 0.4):
        v = lp(osc(175 * np.ones(len(t)), "saw"), 900)
        rat = bp(noise(b), 600, 2500) * (0.5 + 0.5 * np.sin(2 * np.pi * 175 * t))
        x = (v * 0.7 + nrm(rat) * 0.4 + sinc(140, b) * 0.4) * pts(b, [(0, 0), (0.012, 1), (0.22, 0.9), (b, 0)])
        add(out, x, t0)
    return rv(out, 0.15, 0.15)


@sfx("fridge_open")
def _():
    d = 0.75
    out = canvas(d)
    add(out, thud(80, 0.2, 0.05, 400), 0, 0.6)
    add(out, nrm(bp(noise(0.2), 1000, 3000)) * pts(0.2, [(0, 0), (0.05, 0.6), (0.15, 1), (0.2, 0)]), 0.0, 0.5)
    add(out, nrm(lp(noise(0.5), 1500)) * pts(0.5, [(0, 0), (0.05, 1), (0.5, 0)]), 0.05, 0.35)
    hum = (sinc(100, 0.55) + 0.5 * sinc(200, 0.55)) * pts(0.55, [(0, 0), (0.1, 0.5), (0.55, 0)])
    add(out, hum, 0.2, 0.25)
    return out


@sfx("drawer")
def _():
    d = 0.65
    out = canvas(d)
    n = 0.4
    t = T(n)
    roll = bp(noise(n), 400, 1800) * (0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(14 + 14 * t / n) / SR)) * pts(n, [(0, 0), (0.05, 1), (0.35, 0.8), (n, 0)])
    add(out, nrm(roll), 0, 0.7)
    add(out, modal([200, 400, 800], [0.04, 0.03, 0.02], [1, 0.6, 0.3], 0.15) + 0.5 * bp(noise(0.15), 300, 1500) * ex(0.15, 0.01), 0.42, 0.9)
    for _i in range(5):
        f = RNG.uniform(1500, 4000)
        add(out, modal([f], [0.01], [1], 0.04), 0.45 + RNG.uniform(0, 0.15), RNG.uniform(0.15, 0.35))
    return rv(out, 0.12, 0.08)


@sfx("match_strike")
def _():
    d = 1.4
    out = canvas(d)
    n = 0.27
    sc = nrm(bp(noise(n), 3000, 9000)) * (0.6 + 0.4 * np.sin(2 * np.pi * 80 * T(n))) * pts(n, [(0, 0), (0.03, 0.4), (0.2, 1), (n, 0.8)])
    add(out, sc, 0, 0.6)
    fl = nrm(lp(noise(0.55), 1800)) * pts(0.55, [(0, 0), (0.03, 1), (0.2, 0.3), (0.55, 0)])
    add(out, fl, 0.27, 0.7)
    add(out, sinc(70, 0.3, 0.1), 0.27, 0.4)
    add(out, crackle(1.0, [(0, 60), (0.5, 30), (1.0, 8)], 2000, 8000) * 0.45, 0.35)
    return rv(out, 0.15, 0.08)


@sfx("power_down")
def _():
    d = 1.4
    out = canvas(d)
    n = 0.7
    t = T(n)
    f = 120 * (35 / 120) ** (t / n)
    hum = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(4 * np.pi * np.cumsum(f) / SR) + 0.25 * np.sin(6 * np.pi * np.cumsum(f) / SR))
    hum *= pts(n, [(0, 0.8), (0.4, 0.8), (n, 0)])
    add(out, hum, 0, 0.7)
    add(out, nrm(lp(noise(n), 300)) * pts(n, [(0, 0.4), (n, 0)]), 0, 0.3)
    add(out, modal([300, 700, 1500], [0.05, 0.04, 0.02], [1, 0.6, 0.3], 0.4) + 0.8 * bp(noise(0.4), 400, 3000) * ex(0.4, 0.02) + sinc(60, 0.4, 0.08), 0.78, 1.0)
    add(out, modal([1800, 2900], [0.15, 0.1], [1, 0.5], 0.4), 1.15, 0.15)
    return rv(out, 0.3, 0.12)


@sfx("power_up")
def _():
    d = 1.0
    out = canvas(d)
    add(out, modal([400, 900, 1700], [0.04, 0.03, 0.02], [1, 0.6, 0.3], 0.3) + 0.6 * bp(noise(0.3), 500, 3000) * ex(0.3, 0.02) + sinc(80, 0.3, 0.06), 0, 0.8)
    n = 0.55
    t = T(n)
    f = 40 * (120 / 40) ** (t / n)
    hum = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * pts(n, [(0, 0), (n, 0.8)])
    add(out, hum, 0.05, 0.5)
    for t0 in (0.5, 0.58, 0.66):
        g = RNG.uniform(0.04, 0.07)
        add(out, (bp(noise(g), 1500, 6000) + 0.6 * sinc(100, g)) * pts(g, [(0, 0), (0.005, 1), (g, 0)]), t0, 0.6)
    st = (sinc(120, 0.35) + 0.4 * sinc(240, 0.35)) * pts(0.35, [(0, 0.6), (0.35, 0)])
    add(out, st, 0.65, 0.3)
    return rv(out, 0.2, 0.08)


@sfx("memory_box")
def _():
    d = 1.6
    out = canvas(d)
    n = 0.22
    t = T(n)
    f = np.interp(t, [0, n], [300, 420]) * (1 + 0.03 * smoothrand(n, 25) * 0.4)
    cr = bp(osc(f, "saw"), 700, 1800) * pts(n, [(0, 0), (0.05, 0.6), (0.2, 0), (n, 0)])
    add(out, nrm(cr), 0, 0.3)
    add(out, modal([1700, 2900], [0.01, 0.006], [1, 0.6], 0.05) + 0.5 * bp(noise(0.05), 1000, 5000) * ex(0.05, 0.004), 0.24, 0.5)
    notes = [G5, C6, E6, C6, G6, E6]
    seq(out, notes, 0.38, 0.19, lambda f: mbox(f, 0.9, 0.35), 0.8)
    return rv(out, 0.6, 0.3)


def _call(kind):
    if kind == "trill":
        n, syl = RNG.integers(6, 9), 0.03
        base = RNG.uniform(4200, 5000)
        parts = []
        for _i in range(n):
            t = T(syl)
            f = base + 900 * np.sin(np.pi * t / syl)
            parts.append(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / syl) ** 2)
            parts.append(np.zeros(int(0.015 * SR)))
        return np.concatenate(parts)
    parts = []
    for f0, f1 in ((2500, 3200), (3100, 2400)):
        ln = 0.16
        t = T(ln)
        f = f0 + (f1 - f0) * t / ln + 80 * np.sin(2 * np.pi * 9 * t)
        parts.append((np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.15 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * t / ln) ** 1.5)
        parts.append(np.zeros(int(0.05 * SR)))
    return np.concatenate(parts)


@sfx("birds")
def _():
    d = 2.6
    out = canvas(d)
    for t0, kind, g in ((0.1, "whistle", 0.8), (0.75, "trill", 0.6), (1.3, "whistle", 0.7), (1.85, "trill", 0.55)):
        add(out, _call(kind), t0 + RNG.uniform(0, 0.05), g)
    return rv(out, 0.4, 0.2)


# ============================================================== finalisation
def finalize(name, x):
    group = CAT.GROUPS[name]
    target = next(s[2] for s in CAT.SFX if s[0] == name)
    x = np.nan_to_num(np.asarray(x, dtype=np.float64))
    x = x - np.mean(x)
    peak = np.max(np.abs(x)) + 1e-12
    idx = np.nonzero(np.abs(x) > peak * 10 ** (-45 / 20))[0]
    s0 = max(0, idx[0] - int(0.002 * SR))
    e0 = min(len(x), idx[-1] + int(0.01 * SR))
    x = x[s0:e0][:int(target * 1.25 * SR)]
    p = np.percentile(np.abs(x), 99.7) + 1e-12            # compression douce des transitoires
    x = np.tanh(x / (p * 1.1))
    x = x - np.mean(x)
    dur = len(x) / SR
    fi = int(0.003 * SR)
    fo = int((0.008 if dur < 0.2 else 0.03 if dur < 0.6 else 0.04) * SR)
    x[:fi] *= np.linspace(0, 1, fi)
    x[-fo:] *= np.linspace(1, 0, fo)
    x *= 10 ** (PEAK_DB[group] / 20) / (np.max(np.abs(x)) + 1e-12)
    return x


def write_wav(path, x):
    pcm = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main(argv):
    missing, extra = set(CAT.NAMES) - set(REG), set(REG) - set(CAT.NAMES)
    assert not missing, f"sons du catalogue sans synthese : {sorted(missing)}"
    assert not extra, f"sons synthetises absents du catalogue : {sorted(extra)}"
    names = argv or CAT.NAMES
    unknown = [n for n in names if n not in REG]
    assert not unknown, f"noms inconnus : {unknown}"
    os.makedirs(OUT, exist_ok=True)
    global RNG
    print(f"{'nom':16s} {'groupe':9s} {'duree':>6s} {'cible':>6s} {'crete':>7s} {'rms':>7s}")
    for name in names:
        RNG = np.random.default_rng(zlib.crc32(name.encode()))
        x = finalize(name, REG[name]())
        write_wav(os.path.join(OUT, name + ".wav"), x)
        target = next(s[2] for s in CAT.SFX if s[0] == name)
        dur = len(x) / SR
        pk = 20 * np.log10(np.max(np.abs(x)) + 1e-12)
        rms = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
        flag = "" if 0.75 <= dur / target <= 1.25 else "  <-- duree hors tolerance"
        print(f"{name:16s} {CAT.GROUPS[name]:9s} {dur:6.2f} {target:6.2f} {pk:7.1f} {rms:7.1f}{flag}")


if __name__ == "__main__":
    main(sys.argv[1:])
