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

## bell/ "this bell gets 10% softer every hit"
A candy ball bounces 11 times on a gold bell (simulated shell, softer each hit), 3D percentage on the
wall, gold splat at 100%, the puddle stands back up as the bell: loop. 12.9 s, 60 fps, 1-2 s a frame.
Work folder S: `make_font.py S/digits.ttf` (needs fonttools + skia-pathops, else the "5" has holes) ->
`simulate.py S` -> `bash run.sh full 100 44 0:775` (skips finished frames: delete them after a new
simulation) -> `sound.py S/bell.wav` -> `overlay.py S/rule.png` -> `assemble.sh`. All hit times live in
`timeline.py`; if they change, set `SHAKE_FROM` in run.sh to the splat frame + 9.
To improve before posting: 10-50% barely looks softer; the ball covers the percentage at the top of
its bounce; the rule text starts 128 px from the top (Instagram header).

**Saved inputs** (sim.npz, wavs, font): `~/88lab/`. **Status 2026-12-15 00:52:**
- `double/`: Final 1440×2560 @ 60 fps verified (11.85 s, 711 frames, 19.9 MB, peak 23.14 Mbps, loop diff 0.22/255). Saved in `~/88lab/double/final.mp4`, Downloads ("88CHIMES FINAL 1 - doubling balls.mp4"), and staged as `88chimes/reels/06/` (`not_before` Dec 17 12:00, cover at 7.8 s showing `4,096`).
- `faster/` v2: Final 1440×2560 @ 60 fps (991 frames) currently rendering.
- `bell/`: Upgrading to v2 (1440×2560, visible 10–50% softness + progressive slump, clean ball/percentage separation, safe-zone rule text) while `faster` finishes.

Faults: a flat gold band looks black from the front (it mirrors the dark room) -> round tube + a big
front light card. Trapdoor angle sign was flipped (doors swung inwards). The crowd got quieter as it
grew -> less level cut per density, pads rising under it.
