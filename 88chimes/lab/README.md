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

## faster/ "every lap, it goes faster" (clicks -> a note -> Jingle Bells)
Hits per second climb 2 -> 262 (middle C) and then follow the melody (E = 330 hits/s ...): fast enough
clicks are a pitch. Checked with pYIN: E E E E E E E G C D E. The ball becomes a ring of light that
vibrates with more waves on higher notes. `motion.py m.npz faster.wav`, `run.sh frames 75 56 0-942`,
`finish.py` (adds the glow). Jingle Bells (1857) is public domain.

## bell/ "this bell gets 10% softer every hit"
See the notes in that folder.

Faults: a flat gold band looks black from the front (it mirrors the dark room) -> round tube + a big
front light card. Trapdoor angle sign was flipped (doors swung inwards). The crowd got quieter as it
grew -> less level cut per density, pads rising under it.
