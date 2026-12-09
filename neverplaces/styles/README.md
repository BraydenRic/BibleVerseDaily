# never.places style recipes

One file per style that has been tried. Each records exactly how the Reel
was made so the next one in that style costs no guesswork: the image prompt
template and what made images pass, the video settings and motion prompt,
the song and its cut timing, assembly, cover, the result (user verdict,
views), and every fault hit on the way. Don't copy a Reel 1:1: reuse the
recipe with new worlds. **Templates fix the technique, not the content**
(user, 2026-12-08): each repeat of a style needs its own theme, look,
subject, intro idea, finale and hook, so it looks new next to the last one
(see "Make each one look new" in `trip-walker.md`; the same rule holds for
every style). **Update the style's file the moment something
works, gets approved or fails** (standing rule in the root CLAUDE.md).

| Style | Recipe | Reels | Status |
|---|---|---|---|
| Walker beat switch (sideways, tiny man, worlds switch on the beat) | `../WALKER.md` | 01 | approved, posted 2026-12-07 |
| Winter worlds (hyperreal Christmas worlds, push-ins, bells sound) | `winter-worlds.md` | 02 | posted Dec 8 |
| Infinite zoom (upright perfect loop, worlds inside worlds) | `infinite-zoom.md` | 03 | scheduled Dec 9 12:00 |
| "How was your trip?" trip walker (vertical, portal intro, new world + outfit on every beat, song 24) | `trip-walker.md` (**template at the top**) | 04 | **approved 2026-12-08, proven template**; scheduled Dec 10 12:00 |

## Before generating any images: write the brief, critique it, then prompt

(User, 2026-12-07, after Reel 02 took 3 rounds to reach this: "don't know
why it took 3 tries".) Every new Reel starts with a short brief in its
style file, then a self-critique against this checklist, then prompts:

1. **References:** what do the song's / format's top Reels actually look
   like (palette, subjects, light)? Open them; don't guess.
2. **Hook:** what makes it never.places, i.e. impossible, not just pretty?
   Realism kills scale unless you add small real objects for size (toy-
   sized cars, sleighs, church spires at the subject's knee).
3. **Story:** an order that goes somewhere (arrival → journey → reveal),
   not unrelated postcards.
4. **Composition** (16:9 sideways or 9:16): vary it per scene; low angles,
   a near-foreground element (branch, lantern, garland), leading lines,
   subject off-center, foreground/mid/background depth.
5. **Light:** contrast (warm vs cold), rays, mist; not flat even light.
6. **Color:** the palette the references use, pushed; finish with one color
   grade over all clips in the edit so they match.
7. **Model:** Nano Banana Pro for realism (0 credits like 2.1); queue at
   most 6 prompts at once.

Per-Reel facts (exact prompts, picks, edit file) live in `../reels/NN/`
(`prompts.json`, `edit*.json`, `caption.txt`, `cover.jpg`).
