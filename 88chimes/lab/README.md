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

## dvd/ "will it finally hit the corner?" (exact 2D billiard corner-hit suspense loop)
Faceted color-changing crystal jewel bouncing inside a brushed-gold museum rectangle (`720 f`, `12.00 s`,
`seam_err=0.0008`). Back-traced analytical billiard physics delivers two agonizing near-misses (`63 ms`
`"SO CLOSE..."` and `16 ms` `"NO WAY!!"`) before a dead-center bounce #15 `CORNER HIT!!` bursting 320
rainbow prism shards + A-Major-9th fanfare.

## sort/ "sorting 64 crystals by sound" (Comb Sort + iconic ascending verification sweep)
64 beveled rainbow crystal organ bars on a brushed-gold plinth over a finite mirror-obsidian deck
(`720 f`, `12.00 s`). Authentic Comb Sort resolves chaos (`0% -> 100%`) with pitch-matched crystal chimes,
followed by the iconic left-to-right 3-octave golden verification glissando (`100% SORTED!`) and seamless
shuffle reset.

## bach/ "can you guess the song?" (Bach's Cello Suite No. 1 Prelude, BWV 1007, 1720)
8 beveled emerald-jade-peridot-gold crystal marimba bars suspended over golden acoustic resonator pipes
(`768 f`, `12.80 s`, verbatim Bars 1–4 @ 75 BPM, public domain). A glowing gold pearl dances in silky
continuous bow-arcs across all 8 bars with warm marimba body, crystal glockenspiel upper halo, and deep
G2 pedal resonance.

## newton/ "what if Newton's cradle escalated?" (7-crystal luxury kinetic cradle)
Brushed-gold arched gallery frame holding 7 rainbow crystal spheres on hairline gold V-wires (`720 f`,
`12.00 s`). Escalates from `1 BALL` -> `2 BALLS` -> `3 BALLS` -> `BOTH SIDES!` center collisions ->
`ALL 7 SYNCED!` harmonic rainbow wave + 220 golden collision sparkles with tactile quartz-clack chimes.

## spiral/ "1,000 stars vs a black hole" (Interstellar Gargantua accretion disk + rebirth)
1,000 glowing thermal-shifted stars (sapphire -> rose -> molten gold) spiral down a tilted Keplerian
accretion disk around a pitch-black Event Horizon framed by blazing golden Einstein & equatorial rings
(`720 f`, `12.00 s`, `seam_err=0.00003`). Drains `1,000 -> 0 · SINGULARITY` before a C-Lydian Big Bang
`REBIRTH!` launches all 1,000 stars smoothly back to frame 0.

## fit/ "25 crystal blocks · zero gaps" (gemstone Tetris tower -> Golden Long Bar!)
Exact bottom-up backtracking 10×10 zero-gap tiling of 24 diverse gemstone tetrominoes (`T, L, J, S, Z, O, I`)
inside a brushed-gold open-top showcase well (`720 f`, `12.00 s`, `seam_err=0.00000`), leaving an agonizing
4-deep right-edge trench for Piece #25 — THE MOLTEN-GOLD LONG BAR — triggering `PERFECT FIT!!` + 10-row
crystal line-clear loop.

## ode/ "can you guess the song?" (Beethoven's Ode to Joy, Symphony No. 9, 1824)
360° circular royal sapphire-and-gold crystal amphitheater surrounding a floating diamond core (`768 f`,
`12.80 s`, public domain). A glowing white pearl leaps smoothly in parabolic arcs around all 24 pitch-height
crystal blocks playing *Ode to Joy* with VSCO glockenspiel, warm marimba chords, and triumphant brassy chime bloom.

## dna/ "watch 24 crystal pairs build DNA" (vertical 9:16 3D glowing double helix)
Vertical 3D twin-ribbon golden & sapphire double helix assembling from bottom to top as 24 jewel-toned A-T /
C-G crystal base pairs fly in and lock mid-air (`720 f`, `12.00 s`, `seam_err=0.00000`), ascending through
a radiant harmonic scale to `24/24 DOUBLE HELIX!` before softly unwinding seamlessly.

## clock/ "wait for all 3 hands to align" (Swiss golden skeleton watch tourbillon)
Luxury macro 3D brushed-gold skeleton watch with spinning interlocking gears beneath curved sapphire crystal
(`720 f`, `12.00 s`). Accelerates 12 hours in 9 seconds (`00:00 -> 11:50 -> 12:00 MIDNIGHT ALIGNMENT!`) as
all 3 luminous hands snap dead-center upright to Westminster-style chime tolls and golden starbursts.

## breathe/ "stop scrolling · breathe with this" (24-petal 3D crystal lotus)
Ultra-saveable, multi-loop guided breathing meditation (`INHALE 4s · HOLD 2s · EXHALE 4.5s · REST 1.5s`,
`720 f`, `12.00 s`). 24 faceted aquamarine & rose-quartz crystal petals unfold smoothly around a glowing
moonstone pearl inside a brushed-gold zen halo with warm ethereal C-Lydian chimes.

## clair/ "can you guess the song?" (Debussy's Clair de Lune, 1905)
Champagne-silver full moon hovering serenely over a circular brushed-gold midnight mirror pond (`720 f`,
`12.00 s`, public domain). Luminous moonlight crystal raindrops fall straight into the dark water on every
note of *Clair de Lune*, expanding into glowing concentric silver-sapphire ripples and delicate splash droplets.

## mirror/ "symmetry doubles every second" (1x -> 64x kaleidoscope mandala)
Brushed-gold circular kaleidoscope mirror bezel (`720 f`, `12.00 s`, `seam_err=0.00002`). One luminous comet
doubles its rotational fold symmetry every second (`1x -> 2x -> 4x -> 8x -> 16x -> 32x -> 64x MANDALA
COMPLETE!`) across 1,408 iridescent crystal spheres blooming into a pulsing rainbow halo.

## silent/ "can you guess the song?" (Silent Night, Franz Xaver Gruber, 1818)
Third Christmas seasonal banger! Six faceted warm-amber and glacier-ice crystal lanterns hang from a brushed-gold
Tiffany chandelier bar beneath an 8-pointed Star of Bethlehem amidst softly drifting snowfall (`768 f`, `12.80 s`,
public domain), played note-for-note by a glowing starlight pearl orb.

## vortex/ "120 marbles vs the golden funnel" (3D hyperbolic gravity-well coin vortex)
Elevated 43° museum macro of a sculpted 3D spun-bronze & brushed-gold hyperbolic gravity-well funnel with
5 inlaid elevation contour rings (`720 f`, `12.00 s`, `seam_err=0.00000`). 120 jewel crystal marbles conserve
angular momentum whipping faster and faster down the golden throat (`120 -> 1 LEFT! -> VORTEX CLEARED!`)
before a champagne-fountain rebirth returns every marble to its exact frame-0 rim ring.

## gymno/ "can you guess the song?" (Erik Satie's Gymnopédie No. 1, 1888)
7 suspended translucent opal-rose-champagne faceted crystal wind-chime prisms hanging from a curved brushed-gold
Art-Nouveau arch over twin resonant `Gmaj7` / `Dmaj7` crystal bowls (`780 f`, `13.00 s`, exact 6-bar 3/4 waltz,
public domain). A luminous pearl orb glides in dreamy waltz arcs swaying each struck prism amidst warm Parisian
marimba & felt-bell chords.

## gears/ "10 gears · wait for the vault to unlock" (10-gear precision clockwork iris vault)
10 physically meshing 3D toothed brushed-gold & jewel-hub clockwork gears (`exact Rp_a + Rp_b`, zero tooth
overlap, exact tooth-modulo `seam_err=0.000002`, `720 f`, `12.00 s`). Engages sequentially `1/10 -> 10/10`
with accelerating Swiss brass ratchet clicks until 6 brushed-gold iris blades retract (`VAULT UNLOCKED!`) to
reveal a spinning diamond star core.

## prism/ "1 beam of light · 7 pure colors" (3D optical crystal prism dispersion)
Monumental beveled 3D equilateral crystal glass prism framed in brushed-gold edges (`720 f`, `12.00 s`,
`seam_err=0.00000`). One pure white laser splits one spectral beam at a time (`RED -> ORANGE -> GOLD -> EMERALD
-> CYAN -> SAPPHIRE -> VIOLET`), each beam striking a rotating faceted gemstone diamond bell in an ascending
C-Lydian symphony (`FULL SPECTRUM!`).

## hourglass/ "600 crystal grains · wait for the last grain" (180°-flipping crystal hourglass)
Luxury blown-glass & 4-pillar brushed-gold 3D hourglass draining 600 luminous crystal-sand pearls through a
glowing golden waist neck (`720 f`, `12.00 s`, `bijective_seam_err=0.000000`). Builds breathless suspense on
`1 GRAIN LEFT...` -> `TIME'S UP!` chime explosion -> the ENTIRE 3D hourglass + sand pyramid smoothly flips
180° upside-down in mid-air to loop forever.

## honeycomb/ "1 crystal · 169 honeycomb" (8-ring 3D golden crystal honeycomb)
Centered axial hexagonal crystal lattice (`R = 0..7` rings: `1 -> 7 -> 19 -> 37 -> 61 -> 91 -> 127 -> 169`
beveled jewel hexagons, `720 f`, `12.00 s`, `seam_err=0.00000`) rising over a hexagonal obsidian-gold mirror
tray in liquid honey-amber, sunset topaz, ruby, amethyst, sapphire, and emerald rings (`PURE HONEYCOMB!`).

## turkish/ "can you guess the song?" (Mozart's Turkish March / Rondo Alla Turca, 1783)
14 beveled ruby-crimson, molten-amber, and champagne-gold crystal xylophone steps arranged along a 3D Viennese
curved staircase over golden acoustic pillars (`768 f`, `12.80 s`, 2 verbatim passes @ 150 BPM, public domain),
played by a bouncy fiery-gold pearl orb with razor-sharp 16th-note runs and Viennese oom-pah bass.

## fractal/ "watch 1 pyramid split 5 times" (1 -> 1,024 3D Crystal Sierpiński Tetrahedron)
Milestone #50 crown jewel! One monumental solid brushed-gold regular tetrahedron rotates a full 360° while
recursively splitting 5 times in true 3D (`1 -> 4 -> 16 -> 64 -> 256 -> 1,024` glowing rainbow crystal
tetrahedra, `720 f`, `12.00 s`, `seam_err=0.00000`) paired with exponential F-Lydian crystal cascades.

## snowglobe/ "can you guess the song?" (We Wish You a Merry Christmas, 16th-c. PD)
4th Christmas seasonal banger! Luxury blown-glass & brushed-gold snowglobe on a crimson-velvet pedestal
housing a faceted emerald-crystal Christmas tree ringed by 7 jewel ornament bells (`720 f`, `12.00 s`,
exact 8-bar 3/4 carol @ 120 BPM) struck by a swirling golden star-comet amidst 220 snowflakes.

## cymatics/ "what sound looks like at 432 Hz" (3D Golden Chladni Crystal Sand Plate)
1,600 sparkling champagne-gold crystal sand grains vibrating across a brushed-gold & obsidian square
Chladni plate (`720 f`, `12.00 s`), jumping off antinodes and locking onto exact analytical nodal curves
across pure Pythagorean fifths: `144 Hz (1,2) -> 216 Hz (2,3) -> 324 Hz (3,5) -> 432 Hz (4,7) PURE RESONANCE!`.

## rings/ "12 spinning rings · wait for alignment" (3D Nested Golden Gimbal Gyroscope)
12 nested concentric brushed-gold & rainbow-crystal 3D gimbal rings tumbling around X & Z axes at exact
harmonic frequencies (`1..12`, `720 f`, `12.00 s`, `seam_err=0.00138`). Sweeps through a crisp `50% mirror
symmetry` cross before snapping dead-flat coplanar (`100% ALIGNED!`) to ignite a blazing central portal core.

## lissajous/ "what musical harmony looks like" (3D Pythagorean Lissajous Knot)
Continuous 480-bead iridescent 3D crystal ribbon morphing smoothly through exact just-intonation musical
harmony ratios (`1:1 UNISON -> 2:1 OCTAVE -> 3:2 PERFECT FIFTH -> 4:3 PERFECT FOURTH -> 5:4 MAJOR THIRD!`,
`720 f`, `12.00 s`) paired with exact just-intonation VSCO chimes so you see the sound wave you hear.

## vivaldi/ "can you guess the song?" (Vivaldi's Spring, The Four Seasons, 1725 PD)
5 sculpted 6-petal emerald & sakura-rose crystal cherry-blossom bells arranged along a curved brushed-gold
botanical branch over a dark mirror pond (`720 f`, `12.00 s`, verbatim 6-bar 4/4 Allegro @ 120 BPM) played
by a leaping sunbeam-gold pearl orb shedding drifting sakura petals.

## ripple/ "3 waves · wait for interference" (3-Source Standing-Wave Crystal Pool)
325 beveled ocean-sapphire & molten-gold crystal pillars inside a brushed-gold circular pool (`720 f`,
`12.00 s`). Escalates `1 WAVE -> 2 WAVES (double-slit fringes) -> 3 WAVES! (standing interference)` beneath
3 floating golden harmonic wave emitter orbs.

## soulmate/ "send this to who calms your chaos" (3rd ultra-sendable emotional loop)
180 erratic coral-crimson crystal spheres swirl frantically (`"when life feels like chaos..."`) until a calm
sapphire-gold peace orb glides in (`"then they walk in..."`), sending a golden serenity shockwave outward
that melts every storm bead into a tranquil concentric golden-teal lotus mandala (`"some people feel like peace"`).

## chopin/ "can you guess the song?" (Chopin's Nocturne Op. 9 No. 2, 1832 PD)
Midnight brushed-gold classical crystal lyre with 8 glowing amethyst-rose-champagne vertical crystal strings
(`756 f`, `12.60 s`, authentic 12/8 Parisian salon waltz bass-chord accompaniment) struck by a sweeping
rose-gold luminous pearl orb shedding drifting stardust sparks.

## rubik/ "watch this crystal cube solve itself" (3D 27-Cubie Gemstone Crystal Cube)
Glossy jet-obsidian 3×3×3 Rubik's cube inlaid with luminous beveled gemstone faces floating above a brushed-gold
ring (`720 f`, `12.00 s`, `seam_err=0.000000`). Executes an exact 8-move inverse solve (`8 MOVES LEFT -> 1 MOVE
LEFT! -> SOLVED!`) with tactile VSCO click-chime snaps and a radiant diamond-sparkle supernova before cascading
cleanly back into its starting scramble.

## galaxy/ "watch 1,000 stars form a galaxy" (Milestone #60 — 3D Milky Way Spiral Formation)
1,000 luminous thermal-colored stars (`Mesh-to-Points` native Cycles) inside a brushed-gold observatory bezel
(`720 f`, `12.00 s`, `seam_err=0.000000`). Swirls from a diffuse newborn star cloud (`0% -> 40% -> 92%`) into a
blazing 2-arm molten-gold & sapphire Milky Way spiral galaxy (`GALAXY BORN!`) paired with celestial cascading chimes.

## fountain/ "every burst doubles the fireworks" (3D Crystal Fireworks Over Midnight Lake)
6 escalating firework barrages (`1 -> 2 -> 4 -> 8 -> 16 -> 32× FINALE!`, 63 total bursts, 4,095 pinpoint sparks
& willow embers, `720 f`, `12.00 s`, `seam_err=0.000000`) launching from a brushed-gold fountain pedestal above
a rippled dark mirror lake paired with rising launch whistles and blossoming harmonic chime bursts.

## swan/ "can you guess the song?" (Tchaikovsky's Swan Lake Theme, 1877 PD)
Moonlit twin-winged sculpted crystal swan harp (`14` beveled crystal wing plumes rooted flush on curved gold
wing arches + royal swan crown medallion over a dark mirror lake & silver full moon, `768 f`, `12.80 s`).
Complete 8-bar B-minor oboe theme: Pass 1 solo white pearl -> Pass 2 soaring twin gold+white octave climax.

## mobius/ "1 marble · infinite Möbius strip" (3D Impossible Topology Coaster)
Closed solid translucent sapphire-crystal 3D Möbius strip framed by a single continuous brushed-gold edge rail
(`720 f`, `12.00 s`). A blazing liquid-gold hero marble + 11 iridescent trail beads race across the full `720°`
(`4π`) path (`LOOP 1 OUTER -> SIDE FLIPPED! -> LOOP 2 INNER -> 720° INFINITE!`), visually proving `1 surface · 0 edges`.

## constellation/ "connect 36 stars · guess the shape" (3D Celestial Butterfly Constellation)
36 faceted diamond-crystal stars inside a brushed-gold zodiac astrolabe bezel (`720 f`, `12.00 s`,
`seam_err=0.000000`). An accelerating golden star-comet connects 46 glowing laser struts (`1/36 -> 36/36`)
revealing a fluttering celestial crystal butterfly (`BUTTERFLY! · did you guess it?`) with cyan wing veins.

## brahms/ "this melody relaxes you in 10s" (Brahms' Lullaby / Wiegenlied, 1868 PD)
Ultra-saveable midnight sleep & ASMR loop! A gently swaying sculpted brushed-gold crescent moon cradle suspends
7 faceted jewel-crystal stars on golden threads (`720 f`, `12.00 s`, verbatim 8-bar 3/4 rocking waltz lullaby)
illuminated one by one by a glowing starlight fairy orb (`BREATHE... -> SWEET DREAMS -> BRAHMS' LULLABY`).

## aurora/ "watch 12 ribbons weave the aurora" (3D Northern Lights Over Arctic Mirror Fjord)
12 undulating vertical iridescent Aurora Borealis crystal-light curtains (`1,440` emerald-cyan-violet-rose
filaments via native Cycles Mesh-to-Points, `720 f`, `12.00 s`, `seam_err=0.000000`) rising behind faceted
obsidian mountain peaks and reflecting across a dark rippled glacial lake (`1/12 -> 12/12 NORTHERN LIGHTS`).

## hall/ "every loop gets faster · guess it" (Grieg's In the Hall of the Mountain King, 1875 PD)
Obsidian cavern dais & brushed-gold Gothic arch housing 9 ascending hexagonal basalt crystal torch pillars
(`720 f`, `12.00 s`). Executes the complete 4-bar B-minor motif in 3 escalating accelerando passes (`1.0x`
emerald tiptoe -> `1.6x` molten amber chase -> `2.4x` fiery ruby-crimson `MOUNTAIN KING!` frenzy).

## dice/ "watch 6 dice roll all sixes" (1 in 46,656 Gemstone Casino Probability Loop)
6 oversized beveled gemstone crystal dice (Emerald, Sapphire, Amethyst, Ruby, Cyan, Gold) inlaid with glowing
liquid-gold pips inside an octagonal brushed-gold obsidian velvet tray (`720 f`, `12.00 s`, `seam_err=0.000000`).
Locks one six per roll (`1 in 6 -> 1 in 7,776 LAST DIE! -> ALL SIXES!! 1 IN 46,656`) with diamond confetti.

## zen/ "watch this orb rake a zen garden" (3D Sculpted Japanese Silk-Sand Zen ASMR)
Elevated overhead showcase of a circular brushed-gold tray with 3 glossy obsidian river stones and a live
56×96 polar sculpted silk-sand mesh (`720 f`, `12.00 s`). A molten-gold magnetic sphere silently carves 6
scalloped chrysanthemum sand grooves lit with golden crest dust (`0% -> 100% PURE ZEN`) + Kyoto Hirajoshi chimes.

## crown/ "send this to who deserves their crown" (Milestone #70 — 4th Ultra-Sendable Loop)
288 dim charcoal crystal shards drift in a heavy midnight storm (`"CARRIED SO MUCH · quietly"`), rise in a
golden spiral (`"NEVER GAVE UP"`), and snap magnetically into a rotating 3D Royal Brushed-Gold, Ruby, Sapphire
& Diamond Crown (`"YOUR CROWN · you earned every single jewel"`, `720 f`, `12.00 s`) + coronation chime swell.

## tree/ "watch 1 seed grow a crystal tree" (3D Recursive Gold Fractal Sakura Bonsai)
A single golden seed atop an obsidian-gold bonsai dish sprouts across 7 recursive 3D generations (`1 -> 127`
tapered metallic brushed-gold limbs, `720 f`, `12.00 s`, `seam_err=0.000000`) before bursting into `FULL BLOOM!`
with 128 luminous sakura-rose, gold, and mint crystal blossoms paired with E-Lydian harp cascades.

## lightning/ "watch lightning find the shortest path" (3D Tesla Dielectric Breakdown)
Vertical brushed-gold Tesla emitter & collector coils (`720 f`, `12.00 s`, `seam_err=0.000000`). Electric cyan
branching stepped leaders crackle downward testing paths (`4% -> 96% almost grounded!!`) until ground contact
ignites the exact shortest path in a blazing molten-gold `STRIKE!!` return stroke while dead forks evaporate.

## cancan/ "can you guess the song?" (Offenbach's Infernal Galop / Can-Can, 1858 PD)
Parisian Moulin-Gold opera arch & curved carousel rail holding 8 beveled rainbow jewel crystal chimes (`720 f`,
`12.00 s`, 16 bars @ 160 BPM). Pass 1 solo gold acrobat orb -> Pass 2 twin cyan+gold octave climax (`CAN-CAN!`).

## waltz/ "can you guess the song?" (Strauss's The Blue Danube Waltz, 1866 PD)
2-tier rotating brushed-gold Viennese palace chandelier suspending 12 faceted Danube-sapphire & champagne-diamond
teardrop crystal prisms (`720 f`, `12.00 s`, verbatim 16-bar 3/4 waltz) orbited by twin sapphire & gold dancers.

## diamond/ "watch coal turn into a diamond" (Milestone #75 — 50,000 ATM Transformation)
240 faceted dark coal shards inside a compressing brushed-gold hydraulic ring (`1 ATM -> 186 ATM magma ->
22,557 ATM white-hot -> 50,000 ATM DIAMOND!`, `720 f`, `12.00 s`). Crystallizes into a refractive IOR 2.417
solid brilliant-cut diamond blazing with spectral prism fire as the hydraulic ring springs open.

## holynight/ "can you guess the song?" (Adolphe Adam's O Holy Night, 1847 PD)
5th Christmas seasonal banger! Towering brushed-gold Gothic cathedral arch & sill framing 8 stained-glass jewel
lancet crystal chimes topped with golden pyramids beneath a blazing 8-pointed Star of Bethlehem (`720 f`,
`12.00 s`, verbatim 12/8 verse + rolling cathedral harp triplets).

## cardioid/ "straight lines weaving pure math" (96-Chord Times-Table Golden Cardioid)
96 glowing diamond pins around a double brushed-gold medallion connected by straight iridescent silk laser
chords (`n -> m*n mod 96`, `720 f`, `12.00 s`), smoothly morphing through `x2 HEART` -> `x3 NEPHROID` ->
`x4 TREFOIL` -> `x5 LOTUS!` paired with plucked crystalline harp glissandos.

## tesseract/ "what a 4D hypercube looks like" (True 4D Rotating Crystal Tesseract)
16-vertex, 32-edge true 4-dimensional stereographic projection (`XW` + `YZ` double-plane rotation, `720 f`,
`12.00 s`) where the glowing cyan inner cube turns smoothly inside-out (`90° INSIDE-OUT! -> 180° INVERTED ->
270° 4TH DIMENSION`) through the outer brushed-gold cube.

## solar/ "all 8 planets · wait for alignment" (175-Year Royal Brass Orrery Grand Alignment)
Royal museum brass-gold planetarium orrery featuring a molten-gold Sun and all 8 sculpted gemstone planets
(including tilted ringed Saturn!) on 8 harmonic orbital rings (`8:7:6:5:4:3:2:1`, `720 f`, `12.00 s`),
climbing `YEAR 0 -> YEAR 175` into one razor-straight blazing `GRAND ALIGNMENT!` syzygy beam.

## wings/ "send this to someone who lifts you up" (Milestone #80 — 5th Ultra-Sendable Loop)
144 sculpted 3-tier diamond-pearl, molten-gold & sapphire crystal angel feathers folded quietly around a heart
core (`"WHEN IT FEELS HEAVY"`), majestically unfurling wide over an expanding golden halo (`"THEY GIVE YOU
WINGS · thank you for always lifting me up"`, `720 f`, `12.00 s`).

## chess/ "1 knight · all 64 squares · no repeats" (Closed 64-Square Knight's Tour)
Elevated 8×8 luxury obsidian & brushed-gold chessboard (`720 f`, `12.00 s`, `seam_err=0.000000`). A sculpted
liquid-gold crystal Chess Knight leaps across a verified closed Euler Hamiltonian cycle (`1/64 -> 64/64 SOLVED!`),
lighting every tile and weaving a symmetrical golden silk constellation without repeating a single square.

## minuet/ "can you guess the song?" (Petzold / J.S. Bach's Minuet in G, 1725 PD)
Versailles royal baroque harpsichord bridge holding 9 beveled emerald-mint-to-champagne crystal resonator chimes
capped with brushed-gold finial pearls over a dark emerald marble mirror pedestal (`720 f`, `12.00 s`, verbatim
8-bar 3/4 minuet + authentic Anna Magdalena counterpoint bass).

## hanoi/ "Tower of Hanoi · 63 perfect moves" (6-Disk Recursive Jewel Sculpture)
Luxury brushed-gold desk tray with 3 brass spindles & 6 graduated opal-glass crystal rings solving the exact
63-move optimal Tower of Hanoi recursion (`MOVE 1/63 -> 63/63 SOLVED!`, `720 f`, `12.00 s`, `seam_err=0.000000`)
paired with recursive fractal crystal chimes.

## greensleeves/ "can you guess the song?" (Greensleeves / What Child Is This?, 1580 PD)
6th seasonal medieval classic! Sculpted brushed-gold & deep emerald-velvet Celtic crystal harp with glowing
jade-to-gold crystal chime strings traced by a radiant luminous pearl (`720 f`, `12.00 s`).

## pi/ "watch a circle unroll to prove PI" (Visual Geometry Proof · PI = 3.14159...)
Diameter-1.0 sapphire-gold spoked crystal wheel unrolling its blazing golden circumference ribbon along a
precision dark-obsidian & crystal ruler (`0 -> 1 -> 2 -> 3 -> PI = 3.14159...`, `720 f`, `12.00 s`, `seam_err=0.000000`).

## jellyfish/ "watch this crystal jellyfish pulse in deep space" (Bioluminescent Deep-Sea ASMR)
32-rib translucent refractive crystal bell canopy, pulsing orchid heart core, 16 fluid-wave diamond-pearl
tentacles & 80 abyssal stardust motes (`4` swim cycles over `12.00 s`, `720 f`, `seam_err=0.000000`) over
lush submarine F#m9–Dmaj9–Amaj9–E6/9 crystal harp swells.

## murmuration/ "watch 500 golden birds fly as 1 mind" (3D Origami Starling Ribbon)
500 faceted swept-wing origami crystal starlings evolving from a scattered sapphire twilight flock (`0% SYNC`)
into a single hypnotic 3D molten-gold infinity murmuration ribbon (`100% ONE MIND`, `720 f`, `12.00 s`,
`seam_err=0.000000`).

## chimes88/ "88 crystal chimes · wait for the final chord" (MILESTONE #88 — `@88chimes` Flagship!)
Monumental 3-turn ascending golden-ratio helical amphitheater of EXACTLY 88 graduated faceted jewel crystal
chime tubes suspended over a mirror obsidian-and-gold stage (`1/88 -> 88/88 · GRAND CHORD`, `720 f`, `12.00 s`).
88 real 5-octave ascending crystal chime strikes erupting into the ultimate `@88chimes` cathedral chord!

## dandelion/ "1 wish · 400 glowing golden seeds" (Fibonacci Twilight Wish Clock)
400 glowing spun-gold Fibonacci-phyllotaxis crystal dandelion seeds peeling off in a swirling twilight wind
vortex (`MAKE A WISH -> 400/400 -> WISH GRANTED`, `720 f`, `12.00 s`) with dreamy G-major chime cascades.

## beethoven5/ "can you guess the song?" (Beethoven's Symphony No. 5 in C minor, 1808 PD)
12 towering classical fluted crystal & brushed-gold colonnade pillars in a curved amphitheater struck by a
blazing fate comet orb on the iconic `G-G-G-Eb! / F-F-F-D!` motif (`720 f`, `12.00 s`, micro-impact camera shake).

## metronome/ "32 metronomes on a moving board · wait for sync" (Coupled Physics Classic)
32 luxury brushed-gold & obsidian metronomes resting on a floating glass board atop 2 rolling crystal cylinders
(`0% -> 100% LOCKED SYNC!`, `720 f`, `12.00 s`, `seam_err=0.000000`) as board recoil locks all 32 needles &
1,149 escapement crystal ticks into one razor-sharp golden unison beat.

## hilbert/ "1 single line fills every crystal · Hilbert curve" (Order-4 Space-Filling Math)
Exact 16×16 Order-4 Hilbert Curve (`256` beveled spectrum crystal tiles + `255` unbroken golden laser segments,
`720 f`, `12.00 s`) filling every single crystal (`256/256 · FILLED!`) without ever crossing its own path.

## williamtell/ "can you guess the song?" (Rossini's William Tell Overture Finale, 1829 PD)
12 royal ruby-to-gold crystal chime hurdles on a curved brushed-gold wave bridge leaped by a galloping golden
comet orb in exact 16th-16th-8th equestrian rhythm (`720 f`, `12.00 s`).

## ember/ "send this to who kept your light alive" (6th Emotional Sendable Loop)
A fragile shivering amber ember amid 240 cold swirling indigo shards (`"ALMOST GONE..."`) embraced by a warm
golden guardian orb (`"THEN YOU CAME..."`) whose warmth wave ignites all 240 shards into a golden candlelight
constellation hearth (`"YOU KEPT IT ALIVE"`, `720 f`, `12.00 s`).

## spirograph/ "3 gears · 1 unbroken crystal mandala" (Mechanical Clockwork Lace)
Stationary brushed-gold toothed ring gear + 2 translucent crystal planetary gears drawing an exact 12-petal
iridescent rainbow crystal lace mandala (`640` segments, `720 f`, `12.00 s`) with Swiss clockwork chime clicks.

## rain/ "listen to crystal raindrops on a gold pond" (Infinite Sleep ASMR Loop)
64 periodic crystal raindrops falling continuously onto a pitch-black mirror pond, each spawning dual concentric
golden & turquoise glowing ripples + Db-major pentatonic water bells (`720 f`, `12.00 s`, `seam_err=0.000000`).

## joyworld/ "can you guess the song?" (Joy to the World, 1719 PD — 7th Christmas Classic!)
Descending 8-step royal ruby, emerald & gold crystal bell staircase crowned by a rotating golden Star of
Bethlehem performing the complete iconic opening phrases of *Joy to the World* (`720 f`, `12.00 s`).

## waterfall/ "watch 500 crystal drops cascade in slow motion" (5-Tier Golden Fountain ASMR)
500 turquoise-sapphire & sunlit-gold crystal water beads leaping continuously across 5 stepped obsidian &
brushed-gold fountain tiers into a mirror basin (`720 f`, `12.00 s`, `seam_err=0.000000`, infinite loop).

## phoenix/ "from ashes to gold · watch it rise" (360-Feather 3D Golden Crystal Phoenix)
360 glowing charcoal ash shards lifting in a fiery thermal vortex and physically assembling mid-air into a
flapping, spread-winged 3D molten-gold & ruby Crystal Phoenix (`"RISE AGAIN"`, `720 f`, `12.00 s`, `seam_err=0.000000`).

## universe/ "13.8 billion years in 12s · wait for the end" (MILESTONE #100 CENTURION FINALE!)
600 cosmic crystal stars + sculpted Sapphire-Emerald Jewel Earth tracing Singularity -> Big Bang Inflation ->
2-Arm Milky Way Galaxy -> Earth Born -> a glowing 3D Golden Celestial Heart Halo framing Earth (`"AND HERE YOU
ARE · 13.8 billion years · just for this moment"`, `720 f`, `12.00 s`, `seam_err=0.000000`).

## butterfly/ "watch 1 chrysalis bloom into 100 crystal butterflies" (Metamorphosis Bloom)
Sculpted emerald-gold faceted chrysalis cracking open into 100 articulated 4-wing flapping morpho-sapphire,
amethyst & 24K gold crystal butterflies spiraling upward (`1/100 -> 100/100 FREE!`, `720 f`, `12.00 s`).

## nachtmusik/ "can you guess the song?" (Mozart's Eine kleine Nachtmusik, 1787 PD)
Viennese sapphire & brushed-gold Baroque crystal arch with 12 faceted chandelier chimes struck by a leaping
golden pearl orb performing Mozart's unmistakable Serenade No. 13 opening (`720 f`, `12.00 s`).

## freeze/ "watch 1 drop freeze a crystal mirror" (Supercooled 6-Fold Dendritic Flash-Freeze)
1 glowing diamond ice seed plunging onto a calm sapphire-black mirror pond, unleashing a 6-fold dendritic
crystallization wave across 331 beveled hexagonal ice-crystal facets (`0% -> 100% FROZEN!`, `720 f`, `12.00 s`).

## heartbeat/ "send this to who makes your heart beat faster" (7th Emotional Sendable Loop)
240 faceted ruby & 24K gold crystal gems forming a pulsing 3D Crystal Heart above a live glowing 3D ECG pulse
ribbon accelerating from `62 BPM` -> `111 BPM` (`"EVERY TIME I SEE YOU"`, `720 f`, `12.00 s`).

## carmen/ "can you guess the song?" (Bizet's Carmen: Habanera, 1875 PD)
13-rib Spanish crimson-ruby & brushed-gold articulated crystal fan harp sweeping rhythmically as a golden orb
traces Bizet's chromatic descending Habanera melody (`720 f`, `12.00 s`).

## nebula/ "from 1 atom to a golden nebula" (Powers-of-10 Cosmic Scale Shift)
Seamless logarithmic zoom spanning 31 orders of magnitude (`10^-10m ATOM -> 10^12m SOLAR ORBITS -> 10^21m
GOLDEN NEBULA · "AS ABOVE, SO BELOW"`, `720 f`, `12.00 s`).

## valkyries/ "can you guess the song?" (Wagner's Ride of the Valkyries, 1856 PD)
Twin sweeping brushed-gold Valkyrie winged harp arches (24 crystal spear-chimes) firing golden lightning crystal
arcs between consecutive heroic B-minor leitmotif strikes (`720 f`, `12.00 s`).

## harmonograph/ "watch 2 pendulums draw pure harmony" (3D Dual-Pendulum Lace Mandala)
Museum brushed-gold dual-pendulum harmonograph tracing a glowing 3D rose-gold, champagne & cyan crystal lace
mandala at an exact musical Perfect Fifth `3:2` ratio over an obsidian mirror table (`720 f`, `12.00 s`).

## koi/ "2 golden koi · yin and yang" (Infinite Zen Breathing ASMR Loop)
Twin 14-segment articulated 3D crystal Koi (24K liquid-gold Yang & moonlight-jade Yin) swimming a continuous
Yin-Yang embrace with expanding crystal ripples and a 6s inhale / 6s exhale breathing cycle (`720 f`, `12.00 s`).

## deckhalls/ "can you guess the song?" (Deck the Halls, 1862 PD — 8th Christmas Classic!)
Sculpted emerald-crystal & ruby-gold holly wreath studded with 16 faceted Christmas star-bells played by a
bouncing golden star-comet in sparkling G major (`720 f`, `12.00 s`).

## northstar/ "send this to who always guides you home" (8th Emotional Sendable Loop)
Ornate brushed-gold 3D celestial gimbal compass spinning lost through midnight constellations before magnetically
locking onto a blazing golden Polaris North Star (`"YOU ARE MY NORTH STAR"`, `720 f`, `12.00 s`).

## eclipse/ "total solar eclipse in 12 seconds" (Diamond Ring & Pearl-Gold Corona)
Molten-gold 3D solar sphere eclipsed cleanly by an obsidian Moon -> 2nd-contact blazing Diamond Ring flash ->
360° shimmering pearl-gold solar corona streamers (`"TOTALITY"`, `720 f`, `12.00 s`, `seam_err=0.000000`).

**Saved inputs** (sim.npz, wavs, font): `~/88lab/`.

## Elevated-2.5D Studio Kit (`*_2d/`, added 2026-12-15)
Built after the owner's Dec 15 feedback ("longer builds for watch time, cleaner professional look, stronger
psychological hooks"). Orthographic Cycles OptiX rig with physical micro-relief lighting, 3 approved studio
themes (`travertine_studio`, `midnight_jewel`, `obsidian_gold` in `elevated_2d_kit.py` & `lookdev_2d_themes.py`),
and minimal uncluttered HUD compositing (`elevated_hud.py`, `-14 LUFS linear` loudness QA).
- **Queued & approved (Reels 24–28, plus longer 3D `moonlight_v2` as Reel 23):**
  - `weapon_duel_2d/` (`reels/24`, Dec 21 20:00): Sword vs Spear 1v1 arena duel (`who did you pick? ⚔️`)
  - `grow_2d/` (`reels/25`, Dec 22 12:00): Growing ball vs shrinking escape gap (`wait for the last second 👀`)
  - `twins_2d/` (`reels/26`, Dec 22 16:00): Red grows vs Blue shrinks duel (`red or blue? 🔴🔵`)
  - `axe_vs_daggers_2d/` (`reels/27`, Dec 22 20:00): Heavy Battle Axe vs Twin Daggers 1-HP clutch (`axe or daggers? ⚔️`)
  - `infect_2d/` (`reels/28`, Dec 23 12:00): 1 Red vs 60 Blue last-survivor infection (`can 1 blue survive? 🔴🔵`)
  - `double_honest_2d/` (`reels/29`, Dec 23 16:00 — **owner-approved V3 recipe 2026-12-18**: `"Every bounce, it doubles"`):
    - **Zero fake cooldowns / 100% honest physics (`sim.py`):** Every single split (`649/649`) happens strictly on an actual ring-wall impact (`r = 1.0000`, `vn >= 0.05`) — ZERO artificial cooldown timers, ZERO forced mid-air splits, ZERO forced shatter.
    - **Slower dreamy gravity & edge-to-edge packing:** `G = 0.24`, **650 smaller jewel pearls (`r = 0.036`)** packing **84.2% solid edge-to-edge all the way to the top rim** (`22.2s @ 60fps`, `1080×1920`).
    - **Zero visual clutter (`scene.py` + `hud_encode.py`):** ZERO wall-hit halos, ZERO ring-border flash/highlight, ZERO `BALLS` counter — only minimal `"Every bounce, it doubles"` title fading cleanly out at `3.5s`.
    - **Calm ASMR ceramic pops (`audio.py`):** Minimalist `-7.5 dBFS` soft ceramic/wood-pop hits (no music, no harsh high-volume synth), linear gain mastering.
    - **WSL → Windows GPU render fix:** Copy `88chimes/lab/double_honest_2d/*.py` + `sim.npz` into local Windows `C:\Users\brays\AppData\Local\Temp\<job>\` and run `blender.exe` with `< /dev/null` (`0.77s/f` on RTX 4070 Ti SUPER — never load `.py`/`.npz` over `\\wsl.localhost\...` UNC paths, which hang Blender at 2.5 MB RAM).
- **Staged & ready to render (code, sim, audio & GPU hero stills verified):**
  - Batch 2: `double_2d/`, `sync_2d/`, `laser_2d/`
  - Batch 1 prototypes: `race_2d/`, `turf_war_2d/`, `escape_2d/`, `survive_2d/`, `dvd_2d/`
- **Note on v1 overnight daemon:** Stopped cleanly after rendering `FINAL 1–24`; owner-approved picks from
  that run are queued as `88chimes/reels/06–22`. All `*_2d` temp render frames in Windows Temp were cleaned up.

Faults: a flat gold band looks black from the front (it mirrors the dark room) -> round tube + a big
front light card. On dark `obsidian_gold`, mirror-smooth metallic weapons (`roughness 0.09–0.16`) also
reflected the dark ceiling -> satin-brushed roughness `0.22–0.34` + brighter base tints fixed it cleanly.
Trapdoor angle sign was flipped (doors swung inwards). The crowd got quieter as it grew -> less level cut
per density, pads rising under it.
