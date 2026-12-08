# "How was your trip?" walker (sideways, beat cuts on song 24)

User, 2026-12-08: an AI version of the viral "how was your trip?" Reels on
song 24 ("MAMA MA (Instrumental Slowed)"), option 1 (one continuous walker
composited over swapping worlds), and **the walker changes clothes to match
each world**. Test images first. Reference measurements: `../../docs/style-library.md`
→ "How was your trip?" walker.

## Brief (written before generating, 2026-12-08)

- **Format:** sideways 16:9 like the reference (and our walker Reels). Hook =
  our rotate intro through the song's quiet build, first world on the drop,
  then a new world every ~0.64 s (copy the reference's cuts).
- **Walker:** one recurring traveller seen from directly behind, hips up,
  centered, head at ~40% from the top, bottom-anchored (the reference frames
  her the same way). Identity = long wavy dark-brown hair (the only thing a
  back view shows). Generated on flat #00FF00 green, keyed out.
- **Outfit per world group:** each outfit = one 3 s green-screen walk clip
  (~9 credits), so outfits change per group of worlds, not every cut.
- **Worlds:** empty plates, a straight path/bridge/corridor to a central
  vanishing point, the lower center clear for the walker, **lit from ahead**
  (the light at the end of the path) so the walker's rim light can match.
- **Light match:** each walker image gets the rim-light colour of its world
  (warm gold / icy white-blue / magenta-cyan).
- **Model:** Nano Banana 2.1 (Pro hit its usage limit on 2026-12-08), x2.

Test set: 1 golden floating-island bridge + white linen dress & straw hat;
2 ice-crystal cavern path + long cream wool coat; 3 neon rain alley + black
leather jacket.

## Test 1 (2026-12-08): images, 0 credits

Files: `../reels/04/test/` (world-bridge/ice/neon, walker-dress/coat/jacket,
comp-*.jpg). Tool: `python neverplaces/tools/walkercomp.py <walker> <world>
<out>` (key, scale/place, grade, light wrap; same code will run per video
frame). Nano Banana 2.1, 16:9, x2.

What worked:
- World prompt: "Wide cinematic photograph, 16:9, no people. A long
  straight [path] runs from the bottom center of the frame to a vanishing
  point in the exact middle, [world]. [Light] directly ahead at the far
  end, so the scene is back-lit … Camera at chest height, symmetrical,
  deep perspective, the lower middle of the frame is just the empty path."
  All 6 images usable; picks: bridge #10, ice #8, neon #7.
- Walker prompt: "A young woman with long wavy dark-brown hair, smooth and
  neat with no flyaway strands, seen from directly behind, walking away …
  framed from the hips up, centered, head at ~40% from the top … She wears
  [outfit]. Soft [colour] light from ahead gives a subtle edge on her
  shoulders … no glowing halo, no backlit frizz. Background perfectly flat
  pure green (#00FF00) … no green reflections on her." Same hair reads as
  the same person across outfits.
- Composite: head top at 42% of the frame, bottom-anchored, centered,
  colour graded half-way toward the world, 0.6 light wrap. Zero chroma-green
  pixels left.

Faults:
- "A **bright** golden rim light outlines her hair" → glowing flyaway hair
  painted yellow-green on the green screen: a lime halo no keying could
  remove (tried: un-mixing the screen colour, capping green under red for
  warm pixels, a tighter key: all kept in the tool, all only reduced it).
  Fix was the prompt: soft rim, smooth hair, "no glowing halo, no backlit
  frizz". Never ask for strong rim light on a green screen.
- The walker framing varies (the dress one came back knee-up, the others
  hip-up), so with the same head height she looks smaller in it. Ask for
  "framed tightly from the waist up" and check sizes before the clips.
