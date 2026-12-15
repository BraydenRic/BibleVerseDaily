# 88chimes lab: short rule-based satisfying videos (started 2026-12-14)

Why: `docs/satisfying-research.md` (one rule, a counter, speeding up, a payoff, a loop). Renders take
minutes, not hours: ~0.5-1.5 s a frame at 1080x1920 on the RTX 4070 Ti SUPER.

Trick that makes it fast: thousands of balls are ONE point cloud (mesh vertices -> Mesh to Points,
which Cycles draws as perfect spheres), refilled from Python on every frame; 56 samples + OptiX
denoise; view transform "Khronos PBR Neutral" (AgX washes the candy colours out to white).

## double/ "every bounce, it doubles" (1 -> 4,096)
1. `python3 -c` the seed search, then `sim.run(5, cooldown=0.5, x0=-0.3)` saved as sim.npz (numba, ~3 s):
   every hit over 0.12 splits a ball, each half rests 0.5 s before it can split again, so it goes
   1, 2, 4 slowly and then explodes (4,096 at 7.6 s). Every split also splits the colour range.
   Full -> 0.9 s held breath -> the trapdoors open -> pour -> doors shut, the first gold ball grows back.
2. `bash run.sh frames 75 56 0-710` (75 = 1080x1920, 100 = 1440x2560; frames in Windows Temp\double).
3. `~/rifeenv/bin/python sound.py sim.npz double.wav 711`: one real glockenspiel note per hit, chords
   that move with the count, home chord on the trapdoor; the tail wraps onto the start.
4. `python3 finish.py sim.npz <frames> double.wav double.mp4` (rule, live counter, encode).

## faster/ "every lap, it goes faster" -> "so fast, it sings" (version 2, 2026-12-15)
Hits per second climb 3 -> 262 (middle C), then follow the whole Jingle Bells chorus (E = 330 hits/s ...):
fast enough clicks are a pitch. v2 after the owner's "could be improved": quicker climb, full chorus, warm
phase-locked tone + bass + sleigh bells, one colour per note on the whole screen, sparks, second text line.
1. `~/rifeenv/bin/python motion.py m2.npz faster2.wav`, then `check_notes.py m2.npz faster2.wav` (must say
   "wrong: 0 of 24"); copy m2.npz to Windows Temp\faster\m.npz.
2. `bash run.sh final 100 56 0-990` (about 1 s a frame), 3. `python3 finish.py m2.npz <frames> faster2.wav out.mp4`.
Jingle Bells (1857) is public domain.

## bell/ "this bell gets 10% softer every hit" (v2, 2026-12-15)
A candy ball bounces 11 times on a gold bell (simulated shell, softer each hit), 3D percentage on the
wall, gold splat at 100%, the puddle stands back up as the bell: loop. v2 upgrades: native 1440×2560,
unmistakable squash/wobble + progressive resting slump starting at 10%, camera & bounce height tuned so
the ball never overlaps the 3D percentage, rule text below Instagram's top bar, local Windows Temp mmap,
and punchier audio wobble + jelly squelch. 11.4 s, 684 frames @ 60 fps.

## escape/ "every ring it breaks, it gets faster" (10 -> 0 rings)
10 concentric spinning brushed-gold & jewel-crystal C-rings with rounded end caps (`sim.py` deterministic
seed search -> `sound.py` VSCO glockenspiel/marimba + crystalline shatter chords -> `scene.py` Cycles
OptiX `Mesh to Points` silky comet ribbon + shattering ring shards -> `finish.py` selective bloom +
live countdown `10 -> 0 escaped!`). Seamless Hermite return + staggered ring re-bloom. 12.78 s (767 f).

## grow/ "every bounce, it grows" (1% -> 100% -> prism shatter)
A glossy jewel marble bounces inside a brushed-gold ring; every bounce grows it toward the inner wall so
free space shrinks to millimeters and bounce frequency accelerates naturally into high-speed vibration,
holds 0.45 s at 100% pressure, then shatters into 2,200 swirling rainbow prism spheres that coalesce right
back into the 1% marble. 12.03 s (722 f).

## bestie/ "you and your best friend" (sendable 3D story loop)
Two glowing jewel marbles (rose + sky) weaving silky neon ribbons through an emotional 14.8 s (888 f)
story arc: `always in sync` -> `one gets trapped...` (gold cage) -> `the other breaks you out` (3 rams
+ 360 gold shards) -> `catches you every time` (mid-air dive catch) -> `never leaving you behind` (double
helix + glowing heart-spark halo -> seamless loop). Designed specifically for sends/shares.

## sync/ "16 chimes. wait for 100% sync" (polyrhythm wave loop)
16 glowing jewel spheres on hairline concentric brushed-gold semicircles with harmonic periods
`5..20` cycles over 14.0 s (840 f). Starts fanning out from 1%, hits a perfect alternating `50%`
half-way split, and snaps back into a blazing `100% synced!` unison beam + 16-voice D-major-9th
VSCO marimba/glockenspiel chord right at 13.6 s before looping seamlessly.

**Saved inputs** (sim.npz, wavs, font): `~/88lab/`. **Status 2026-12-15 01:15:**
- `double/` (FINAL 1): 1440×2560 verified (11.85 s, 19.9 MB, peak 23.14 Mbps, loop 0.22/255). Staged as `88chimes/reels/06/` (`not_before` Dec 17 12:00).
- `faster/` v2 (FINAL 3): 1440×2560 verified (16.5 s, 31.2 MB, peak 20.22 Mbps, full 24-note Jingle Bells chorus, 0/24 wrong on pYIN). Saved in `~/88lab/faster/final.mp4` and Downloads for morning review.
- `bell/` v2 (FINAL 2): Full 1440×2560 render actively running on GPU now (stills passed 10/10).
- `escape/`, `grow/`, `bestie/`, `sync/`: All 4 built, audio-verified, sanity-stills checked & polished; queued sequentially on GPU right after `bell` v2.

Faults: a flat gold band looks black from the front (it mirrors the dark room) -> round tube + a big
front light card. Trapdoor angle sign was flipped (doors swung inwards). The crowd got quieter as it
grew -> less level cut per density, pads rising under it.
