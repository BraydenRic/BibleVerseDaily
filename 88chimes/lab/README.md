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

## gravity/ "gravity doubles every second" (1x -> 1,024x anvil shatter)
A gleaming jewel sphere bounces on a brushed-gold & frosted-glass pedestal inside a midnight-violet
studio (`780 f`, `13.0 s`, 64 bounces). Gravity literally doubles every integer second (`1x -> 2x -> 4x
-> ... -> 512x -> 1,024x`) until crushing high-frequency hammer impacts shatter the pedestal into 1,885
shards before re-forging seamlessly.

## sides/ "every bounce, it loses a side" (24 -> 3 polygon -> triangle shatter)
A luminous jewel orb bounces inside a rotating brushed-gold N-gon (`N=24 -> 23 -> ... -> 4 -> 3`,
`663 f`, `11.05 s`, max hit gap `0.70 s`) in a deep emerald-midnight studio. Every bounce slices one side
off and morphs the polygon smaller until 3 rapid final hits shatter the triangle into 420 shards before
re-forging back into the 24-gon (`loop_err=0.0000`).

## race/ "pick your color before it starts" (4-orb jewel duel + comment bait)
4 vivid jewel orbs (`GOLD`, `ROSE`, `CYAN`, `MINT`) drop inside 6 concentric spinning brushed-gold
C-rings (`696 f`, `11.60 s`). Real 2D gravity, elastic orb-orb jostling, 2 lead changes, and a photo-finish
upset (`ROSE WINS!` at `8.77 s` with runner-up on Ring 5) triggering a 480-spark celebratory burst +
`"send this to whoever lost"` banner before looping cleanly back to the starting diamond.

## shatter/ "1 ball vs 240 crystal tiles" (multi-ball clearance perfection)
A brushed-gold rounded-square showcase frame packed with 240 beveled rainbow jewel-glass tiles (`16x15`,
instanced via Geometry Nodes, `807 f`, `13.45 s`). Starts with 1 pearl-gold orb and escalates through
`2x -> 4x -> 8x -> 12x` multi-ball harp cascades down to `0 — CLEARED!` at `11.47 s`, followed by a
radial wave crystal re-assembly for an exact `0.0000` seamless loop.

## magnet/ "the magnet doubles every second" (1x -> 512x galaxy vortex -> supernova)
480 shimmering rainbow crystal spheres orbit a gleaming brushed-gold magnetic core inside a midnight
indigo studio (`720 f`, `12.00 s`). Every integer second the pull doubles (`1x -> 2x -> ... -> 512x`),
whipping the Fibonacci nebula into a hypnotic pinwheel galaxy vortex that locks into a trembling
crystalline planet (`CRITICAL MASS`) before erupting in a radial starburst supernova loop.

## song/ "can you guess the song?" (Beethoven's Für Elise crystal piano waterfall)
35 floating beveled crystal piano bars positioned by musical pitch (`X`) along an infinite descending
vertical staircase (`Z`, `634 f`, `10.57 s`, exact unbroken 3/8 meter loop). A luminous pearl-gold
marble leaps in real parabolic gravity arcs from key to key, depressing and lighting each glass bar
on the exact millisecond of every note in *Für Elise* (1810, public domain) with VSCO glockenspiel,
celesta, and rolling marimba left-hand bass chords.

## infect/ "every touch turns it to gold" (1 gold vs 199 obsidian contagion)
200 glossy jet-obsidian spheres drift inside a brushed-gold ring (`604 f`, `10.07 s`, `loop_err=0.0000`).
One blazing gold orb launches in and converts every sphere it touches into liquid gold (`0.88 s`
charging glow per sphere so the wave spreads exponentially from `1 -> 200 PURE GOLD!`), peaking in
a G-major-9th golden chime chord before washing cleanly back to obsidian.

## domino/ "500 crystal dominoes · wait for it" (3D museum spiral topple)
Elevated 54° 3D studio view over a reflective satin-obsidian floor holding 500 beveled rainbow crystal
dominoes along a 5.4-turn Archimedean spiral (`708 f`, `11.80 s`). An accelerating crystal-clack wave
(`25.4 ms -> 1.7 ms`) sweeps inward to strike the floating gold core at `9.20 s`, detonating 420 sparks
before an outward shockwave stands all 500 dominoes back up seamlessly.

## survive/ "100 balls enter. only 1 survives" (battle-royale elimination loop)
100 vivid rainbow jewel spheres bounce inside a brushed-gold ring with a spinning crimson-lipped exit
gate (`805 f`, `13.42 s`, `loop_err=0.0000`). Eliminations cascade downward (`100 -> 50 -> 10 -> 3`),
building a 3.03 s nail-biting final-3 showdown before the lone survivor claims center stage in a
380-spark crown burst and 99 orbs bloom back seamlessly.

## laser/ "every bounce splits the laser" (1 -> 128 Sacred Geometry Mandala)
A luminous photon launches inside a brushed-gold mirror ring; every reflection doubles the ray count
(`1 -> 2 -> 4 -> 8 -> 16 -> 32 -> 64 -> 128`, `638 f`, `10.63 s`) into razor-sharp neon CurveToMesh
chords weaving a rainbow Sacred Star paired with doubling C-Lydian harp chords before smoothly unwinding.

## chaos/ "120 pendulums · 0.0001° apart" (Butterfly Effect double-pendulum loop)
Exact RK4 Lagrangian double-pendulum physics for 120 glowing rainbow pendulums differing by microscopic
angles (`696 f`, `11.60 s`, `loop_err=0.0000`). Swings in razor-sharp unison for 3.15 s, explodes into
100% rainbow butterfly chaos, then cleanly rewinds time with a reverse crystal harp sweep back to frame 0.

## canon/ "can you guess the song?" (Pachelbel's Canon in D golden chime star)
32 luminous crystal pegs around a brushed-gold ring (`730 f`, `12.17 s`). A pearl-gold marble traces a
32-point musical star web kissing every peg on the exact beat of *Canon in D* (1680, public domain) with
VSCO glockenspiel, warm harp, rolling marimba bass, and circular cathedral reverb for an infinite loop.

## rose/ "wait until it finishes drawing" (3D iridescent crystal rose spirograph)
A pearl-gold stylus orb draws a continuous 3D glowing neon guilloché crystal flower inside a brushed-gold
ring over deep emerald velvet (`708 f`, `11.80 s`, 88 synced crystal harp notes = `@88chimes`!), blooming
at 100% `COMPLETE!` before gracefully unraveling cleanly back to frame 0.

## orbit/ "8 planets · wait for alignment" (harmonic solar chime orrery)
8 glossy jewel planets (including ringed Saturn!) orbit a glowing golden Sun on hairline gold rings with
exact resonant periods (`10..3` orbits over `12.80 s`, `768 f`). Every 12-o'clock meridian crossing rings
its cosmic Eb-maj9#11 chime until all 8 snap into a blazing vertical `100% GRAND ALIGNMENT!` syzygy beam.

## moonlight/ "can you guess the song?" (Beethoven's Moonlight Sonata vibrating 3D harp)
13 vertical shimmering harp strings stretched between curved brushed-gold bridges (`778 f`, `12.97 s`).
A moonlight pearl glides across the strings on the exact triplet pulse of *Moonlight Sonata* (1801,
public domain), setting each plucked 3D string visibly vibrating in a real standing sinusoidal wave
over deep C#m-B-A-F#-G# octave bass and seamless circular cathedral reverb.

## duel/ "Gold vs Cyan · every hit speeds up" (3D curved-paddle accelerating rally)
Two curved neon paddles (Gold vs Cyan) rally a blazing plasma pearl inside a brushed-gold ring (`783 f`,
`13.05 s`, `loop_err=0.0000`). Every hit speeds up +5.4% with climbing stereo left-right chimes until
Gold rips a rally-38 match-point laser shattering Cyan's paddle into 360 crystal sparks.

## wave/ "256 crystal pillars · wait for harmony" (3D kinetic museum wave sculpture)
Elevated 3D isometric view of a 16×16 grid of 256 beveled rainbow crystal pillars on a reflective dark
obsidian stage (`720 f`, `12.00 s`). Morphs from disorganized phase jitter (`1%`) into a mesmerizing
synchronized double-arm 3D spiral ocean wave (`100% PURE HARMONY!`) with quantized ocean chimes.

## sugarplum/ "can you guess the song?" (Tchaikovsky's Dance of the Sugar Plum Fairy, 1892)
Elevated 36° winter Fabergé crystal music-box carousel: 8 faceted sapphire/amethyst/ice crystal spires
and 4 inner champagne-gold bass pillars around a levitating diamond core over a midnight mirror floor
(`768 f`, `12.80 s`, `75 BPM` authentic E-minor celesta theme, public domain). Pass 1 delicate solo
gold orb + pizzicato bass -> Pass 2 twin frost-cyan harmony orb + upper-octave winter bell halo!

## plinko/ "128 balls vs the golden pyramid" (3D Galton Bell-Curve Chime Board)
Real 2D elastic peg-bounce physics dropping 128 saturated jewel spheres through 10 rows (55 brushed-gold
pins) into 11 collector bins (`720 f`, `12.00 s`, `vis0=0, vis_end=0`). Builds an exact symmetric Gaussian
Bell Curve (`[1,3,7,14,23,32,23,14,7,3,1]`) crowned by a sweeping glowing golden Gaussian arch + D-maj9
chime cascade before a hinged golden trapdoor releases all 128 balls for a seamless loop.

## heart/ "send this to your favorite person" (ultra-sendable 3D crystal heart duet)
Two glowing crystal orbs (deep Ruby-Rose & Molten Gold) begin on separate leaning orbits inside a
brushed-gold celestial halo (`720 f`, `12.00 s`, `loop_err=0.0004`), then dive together to weave a twin
3D parametric crystal heart ribbon meeting at the top cusp in a romantic F-Major-9th chord + diamond
spark aurora (`"some orbits were meant to meet"`) before unfurling cleanly back to frame 0.

## maze/ "watch light solve a crystal maze" (17×17 3D BFS flood-fill + golden solution surge)
Elevated architectural view of a 17×17 raised brushed-gold crystal labyrinth (`720 f`, `12.00 s`,
`seam_err=0.0000`). Electric cyan light floods every corridor via true Breadth-First Search (cooling dead
ends to deep sapphire) until reaching the Golden Exit Diamond, dimming dead ends and rocketing a blazing
65-step molten-gold ribbon + runner orb along the exact shortest path (`SOLVED!`).

## golden/ "changing the angle by 0.1°" (260-crystal 137.508° Golden Angle phyllotaxis)
260 beveled rainbow-gold crystal seeds on a sculpted 3D domed astrolabe medallion with 36 gold compass
notches (`720 f`, `12.00 s`). Divergence angle sweeps `136.70° -> 137.508°`, snapping through wild
rational spoke-pinwheels into nature's exact 13/21/34 Fibonacci sunflower (`137.508° THE GOLDEN ANGLE!`)
as micro-detuned pulses resolve into a pure G-Major-9th cathedral chord.

**Saved inputs** (sim.npz, wavs, font): `~/88lab/`. **Status 2026-12-15 03:13 (29-video vault!):**
- `double/` (FINAL 1): 1440×2560 verified (11.85 s, 19.93 MB, peak 23.14 Mbps, loop 0.41/255). Staged as `88chimes/reels/06/` (`not_before` Dec 17 12:00).
- `bell/` v2 (FINAL 2): 1440×2560 verified (11.40 s, 11.21 MB, peak 11.02 Mbps, loop 1.56/255). Saved in `~/88lab/bell/final.mp4` and Downloads.
- `faster/` v2 (FINAL 3): 1440×2560 verified (16.50 s, 31.18 MB, peak 20.22 Mbps, 0/24 wrong on pYIN). Saved in `~/88lab/faster/final.mp4` and Downloads.
- `bestie/` (FINAL 4): 1440×2560 verified (14.80 s, 14.96 MB, peak 15.38 Mbps, loop 2.06/255, watched 10/10). Saved in `~/88lab/bestie/final.mp4` and Downloads.
- `shatter/` (FINAL 5): 1440×2560 verified (13.45 s, 14.56 MB, peak 13.10 Mbps, loop 1.01/255, watched 10/10). Saved in `~/88lab/shatter/final.mp4` and Downloads.
- `race/` (FINAL 6): 1440×2560 verified (11.60 s, 22.76 MB, peak 21.39 Mbps, loop 2.02/255, watched 10/10). Saved in `~/88lab/race/final.mp4` and Downloads.
- `escape/` (FINAL 7): 1440×2560 verified (12.78 s, 24.12 MB, peak 20.19 Mbps, loop 2.05/255, watched 10/10). Saved in `~/88lab/escape/final.mp4` and Downloads.
- `grow/`, `sync/`, `gravity/`, `sides/`, `magnet/` (FINAL 8–12): All 5 QA-verified; rendering sequentially at 1440×2560 @ 56 spp via detached `~/88lab/overnight_queue.sh` (`grow` active now!).
- `song/`, `infect/`, `domino/`, `survive/`, `laser/`, `chaos/`, `canon/`, `rose/`, `orbit/`, `moonlight/`, `duel/`, `wave/`, `sugarplum/`, `plinko/`, `heart/`, `maze/`, `golden/` (FINAL 13–29): All 17 audio + 4-panel GPU stills QA-verified (10/10); armed in detached `~/88lab/overnight_queue_part2.sh` via `~/88lab/part2_jobs.txt`.

Faults: a flat gold band looks black from the front (it mirrors the dark room) -> round tube + a big
front light card. Trapdoor angle sign was flipped (doors swung inwards). The crowd got quieter as it
grew -> less level cut per density, pads rising under it.
