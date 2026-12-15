"""The bell's sound, synthesised per hit from the same timeline: ding -> dong -> boing -> bwomp -> splat.

    python3 sound.py <out.wav>
Softer = lower, shorter ring, fewer high partials, a pitch that sags and then wobbles at the same
rate the picture wobbles (simulate.stiffness). Tails wrap round the end, so the loop is seamless.
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

import timeline as tl

SR = 48000
N = int(round(tl.DUR * SR))
mix = np.zeros((N, 2))
rng = np.random.default_rng(2)
BASE = 1046.5                                    # C6 at 0%
# (ratio, level, ring seconds) of a struck bell: hum, prime, tierce, quint, nominal and up
PARTIALS = [(.5, .30, 3.2), (1, 1.0, 2.6), (1.19, .42, 1.9), (1.5, .30, 1.4), (2, .62, 1.5), (2.51, .28, .9), (2.67, .22, .8),
            (3.01, .30, .7), (4.17, .20, .45), (5.43, .14, .3), (6.8, .09, .2)]


def add(sig, t, gain=1.0, pan=0.0):
    i = np.arange(len(sig)) + int(round(t * SR))
    for c, g in enumerate((np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4))):
        np.add.at(mix[:, c], i % N, sig * gain * g * 1.414)


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)


def low(x, f):
    return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)


def wobble_hz(s):
    return 17.5 * (1 - s) ** 2.1 + 2.4


def hit(s, tc):
    """One strike at softness s (0..0.9) lasting tc seconds in contact."""
    n = int(SR * 3.6)
    t = np.arange(n) / SR
    f0 = BASE * 2 ** (-1.85 * s)
    # pitch: dips while the ball presses in, springs up on release, then wobbles with the body (starts right at 10%)
    w = wobble_hz(s) if s >= .1 else 5.5
    press = np.exp(-((t - tc * .5) / max(tc * .35, .004)) ** 2)
    after = np.clip(t - tc, 0, None)
    semis = -9.5 * (s ** .88) * press + 5.8 * (s ** .95) * np.sin(2 * np.pi * w * after) * np.exp(-after * (2.0 + 1.3 * s)) * (t > tc)
    semis -= 1.6 * s * np.clip(after / .6, 0, 1)
    phase = 2 * np.pi * np.cumsum(f0 * 2 ** (semis / 12)) / SR
    out = np.zeros(n)
    for r, lv, ring in PARTIALS:
        ring_s = ring * (1 - s) ** 1.6 + .16 * s ** .5 / r ** .5
        lv_s = lv * np.exp(-1.9 * s * (r - 1)) if r > 1 else lv * (1 + .5 * s)
        # metal partials slide onto whole-number (rubbery) ratios
        rr = r * (1 - s) + max(1, round(r)) * s
        out += lv_s * np.exp(-t / max(ring_s, .04)) * np.sin(phase * rr + r)
    attack = np.clip(t / (.0008 + .022 * s), 0, 1)
    out *= attack
    # strike: a metal tick that turns into a soft thud
    tick = band(rng.normal(size=n), 3500, 9000) * np.exp(-t * 420) * (1 - s) ** 2 * .9
    thud = np.sin(2 * np.pi * np.cumsum(62 + 70 * np.exp(-t * 26)) / SR) * np.exp(-t * 13) * s ** .8 * 1.0
    # the springy part: a resonant buzz that follows the wobble (a twang, strongest mid-way)
    tw = s ** 1.2 * (1.15 - s) * 2.0
    saw = np.sign(np.sin(phase * .5)) * .5 + np.sin(phase * .5)
    cut = 260 + 1500 * (.5 + .5 * np.sin(2 * np.pi * w * after + .6)) * np.exp(-after * 3)
    y = np.zeros(n)
    a = b = 0.0
    k = 2 * np.sin(np.pi * cut / SR)
    for i in range(int(SR * 1.5)):
        hp = saw[i] - b - .32 * a
        a += k[i] * hp
        b += k[i] * a
        y[i] = b
    twang = y * np.exp(-after * 3.6) * np.clip(t / .01, 0, 1) * tw * .48
    # subtle jelly squish texture from 40% onward
    squish = 0.0
    if s >= .35:
        sq_env = np.exp(-((t - tc * .45) / max(tc * .32, .012)) ** 2) * ((s - .3) / .6) ** 1.1
        squish = band(rng.normal(size=n), 600, 2600) * sq_env * .22
    sig = out * (1 - .18 * s) + tick + thud + twang + squish
    return sig * np.clip((n - np.arange(n)) / (SR * .2), 0, 1)


for i in range(10):
    s = tl.soft(i)
    x = hit(s, tl.contact(i))
    x = x / np.abs(x).max()
    gap = np.arange(len(x)) / SR - (tl.HITS[i + 1] - tl.HITS[i])
    x = x * (1 - .85 * np.clip(gap / .05, 0, 1))      # the next touch mutes the old ring, as on a real bell
    add(x, tl.HITS[i], .62 + .10 * s, pan=(.12 if i % 2 else -.12))
    if s > .25:                                   # air as the ball is thrown off
        n = int(.35 * SR)
        e = np.sin(np.linspace(0, np.pi, n)) ** 2
        add(band(rng.normal(size=n), 500, 2200) * e, tl.REL[i] - .05, .05 * s)

# a falling whistle for the long drop before 100%
t0, t1 = tl.REL[9] + tl.PF[9] * .5, tl.HITS[10]
n = int((t1 - t0) * SR)
t = np.arange(n) / SR
f = 1500 * (520 / 1500) ** (t / t[-1])
add(np.sin(2 * np.pi * np.cumsum(f * (1 + .006 * np.sin(2 * np.pi * 7 * t))) / SR) * np.sin(np.pi * np.clip(t / t[-1], 0, 1)) ** .7, t0, .085)

# splat: thump, wet slap, then gloopy bubbles while the puddle settles
n = int(1.3 * SR)
t = np.arange(n) / SR
thump = np.sin(2 * np.pi * np.cumsum(44 + 120 * np.exp(-t * 20)) / SR) * np.exp(-t * 7)
noise = rng.normal(size=n)
wet = sum(band(noise, f * .75, f * 1.3) * np.exp(-t * d) * g for f, d, g in ((420, 13, 1.0), (900, 18, .9), (2300, 30, .55), (5200, 55, .3)))
wet *= 1 + .7 * np.sin(2 * np.pi * np.cumsum(38 * np.exp(-t * 4) + 6) / SR)
add(thump, tl.T_SPLAT + .02, .85)
add(wet / np.abs(wet).max(), tl.T_SPLAT + .03, .62)
for k in range(15):
    at = tl.T_SPLAT + .22 + .80 * (k / 15) ** 1.1 + rng.uniform(0, .03)
    m = int(rng.uniform(.035, .075) * SR)
    u = np.arange(m) / m
    f = rng.uniform(260, 700) * (1 + 1.1 * u ** 2)
    add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * u) ** .6 * np.exp(-2 * u), at, .20 * (1 - k / 22), pan=rng.uniform(-.5, .5))

# re-forming: a rising slurp that lands on a bright ping as it turns solid
n = int((tl.REFORM + .20) * SR)
t = np.arange(n) / SR
u = t / t[-1]
f = 110 * (900 / 110) ** (u ** 1.5)
ph = 2 * np.pi * np.cumsum(f) / SR
slurp = (np.sin(ph) + .5 * np.sin(2 * ph) + .25 * np.sin(3 * ph)) * np.sin(np.pi * np.clip(u, 0, 1) ** 1.6) ** .8
add(slurp, tl.T_REFORM - .16, .34)
add(band(rng.normal(size=n), 700, 3000) * u ** 2 * (1 - u) ** .3, tl.T_REFORM - .16, .12)
x = hit(0.0, .012)
add(x / np.abs(x).max(), tl.T_LAUNCH - .01, .20)

# small bright room (circular, so it loops), gentle saturation, safe peak
ir_t = np.arange(int(1.1 * SR)) / SR
wetmix = np.zeros_like(mix)
for c in range(2):
    ir = rng.normal(size=len(ir_t)) * np.exp(-ir_t * 6.5)
    ir = low(ir, 6500)
    ir /= np.sqrt((ir ** 2).sum())
    full = fftconvolve(np.r_[mix[:, c], mix[:, c]], ir)[N:2 * N]
    wetmix[:, c] = full
y = mix + .16 * wetmix
y = np.tanh(y * 1.1) / np.tanh(1.1)
y *= .62 / np.abs(y).max()                     # about -14 LUFS
wavfile.write(sys.argv[1], SR, (y * 32767).astype(np.int16))
rms = lambda a, b: 20 * np.log10(np.sqrt((y[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9)
print("dur", N / SR, "peak", np.abs(y).max().round(3), "rms per hit", [round(rms(h, h + .4), 1) for h in tl.HITS])
