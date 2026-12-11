# Runaway worlds (sideways, vibrant places to run away to)

## TEMPLATE: make the next "Runaway worlds" Reel (approved 2026-12-09)

**Status: proven template.** Reel 06 ("Runaway Edition", v5) approved by
the user ("Perfect"), scheduled Sat Dec 12 12:00 on all three. The recipe
below is exact; the dated sections further down are the history (what went
wrong and why).

**What it is:** sideways (rotate-your-phone) 1440x2560, 16.9 s, AURORA
"Runaway" (agiaayush's upload, `sounds/runaway-agiaayush.m4a`, original audio
40589343460681478). Black intro cards (rotate + headphones,
`neverplaces/intro.py`) carry the build-up; **the first world lands on the
famous line "and I was running" (the drop, 7.43)**, then a new world on each
boom: 7.43 · 9.93 · 12.40 · 14.89 → end 16.95 as the song fades. **4 worlds.**
Hyper-vibrant fantasy refuges, no people.

**Make each one look new** (the user's rule: templates fix the technique,
never the content). Pick a theme for the set and write it in the brief:
e.g. all-Japanese (the user loves it: torii paths, pagodas above clouds,
lantern canals, ryokan streets, bamboo forests, snowy shrines), winter
refuges, ocean/underwater, desert oases, sky kingdoms, autumn, night
cities, one colour per world. Vary time of day and palette.

### Steps
1. **Images (free, perfect them first even with Ultra credits; user rule):**
   Flow Ultra account (`/u/5/` on the first PC, `/u/1/` on the second),
   project never.places. Image, **Nano Banana 3, 16:9, 2K, x2** per idea.
   End every prompt with: "Wide 16:9 cinematic shot, hyper-vibrant dreamy
   fantasy, saturated orange, pink, violet and cyan glowing light, soft
   haze, highly detailed, photoreal, magical. No people, no text."
   Check close up (structures, lanterns, roofs, text-like marks), make
   contact sheets, show the user, and animate only approved images.
2. **Clips:** Video, **Frames**, 16:9, **Omni 1.2 Flash, 720p, 3 s, x1 = 9
   credits** (the Length slider: focus it and press Home for 3 s; check the
   bar says 9 credits). Start → asset list → click the image twice; verify
   the attached thumbnail is the right one (names can differ by one word).
   Motion prompt: "Slow cinematic camera push-in [toward / up …], smooth and
   steady. [living things: petals drift, lantern flames flicker, mist /
   clouds roll, water flows]. Everything else stays solid and in place:
   [main objects] keep their exact shape, no new objects appear. No people,
   no text, no cuts." Download **720p Original size** (superseded 2026-12-11: Flow's 1080p upscale adds a wormy texture; `build_tour.py` upscales the 720p original with Real-ESRGAN to 1440x2560 itself, see `docs/google-flow.md`) → `reels/NN/clips/`.
3. **Edit:** copy `reels/06/edit.json` (v5): `"song":
   "runaway-agiaayush.m4a"`, `"cuts": [7.43, 9.93, 12.4, 14.89, 16.95]`,
   `"fade_in": 7.43`, `"fade_from_db": -14`, `"gain_db": -2.1`, one section
   per world (`"start": 0.3–0.4`). Build: `python -m neverplaces.build_walker
   neverplaces/reels/NN` (needs `ffprobe`) → `preview.mp4`.
4. **Check:** `python neverplaces/tools/cutcheck.py preview.mp4 chart.png`:
   every cut within ~0.03 s of a visible peak. Look at frames from each
   world in the rotated video. Show the user the preview (one video at a
   time).
5. **Post:** `reel.mp4` = the approved preview, `post.json`
   `{"not_before": "YYYY-MM-DDT12:00"}`. **Folder numbers must follow the
   dates**: a held Reel stops everything after it in the queue (2026-12-09
   Runaway and Snowman were swapped to 06/05 for this). `caption.txt`:
   title + ❤️, a keyword line of the worlds actually in the Reel, 5 tags
   (agiaayush's pattern). `cover.jpg` = a world cropped upright. Commit +
   push (Instagram/Facebook post themselves at noon). TikTok:
   `python -m reelpost neverplaces tiktok-serve` + `python -m reelpost
   neverplaces tiktok NN YYYY-MM-DDT12` (cover, AI label, checks; the
   music check often starts **off**: click its `.Switch__thumb`).

### Limits learned
- The song is only **17.2 s** and no longer copy of this version exists on
  Instagram (2026-12-09 search: other recordings/mixes only), so **4 worlds
  after the drop is the maximum.** Don't loop the sung chorus to stretch it:
  the user heard it as the audio "resetting".
- Cut only on clearly audible hits, never on a beat tracker's soft beats.
- Never enlarge 720p AI clips more than ~1.3x (the builder shows 1080p
  clips at 2560 tall; that's fine).
- Cost: 4 clips × 9 = **36 credits**; images free.


## Reel 05 brief (2026-12-08, waiting for the user's OK + the new account's credits)

The user picked the song (AURORA "Runaway") and asked for research first
(`docs/style-library.md` → "Runaway" research). What wins on this exact
audio: agiaayush's sideways fantasy-landscape montages (1.2M / 848K / 332K).

- **Format:** sideways (rotate-your-phone) like Reel 01 and the reference,
  with our approved intro cards (`neverplaces/intro.py`, shortened to end on
  the song's first big hit). 16:9 clips rotated into 1080x1920 = **shown at
  their own size** (the Reel 05 globe lesson: never enlarge AI clips).
- **Theme (make it new):** "places you'd run away to": one hyper-vibrant
  refuge per hit, every one a *living* 3–4 s clip (not stills): a lantern
  village on cliffs above a sea of clouds at golden hour; a treehouse town in
  glowing giant trees; a cottage on a mirror lake under an aurora; floating
  meadow islands with waterfalls at sunrise; a cherry-blossom river town at
  dusk with lanterns; a moonlit glowing-flower valley… Agiaayush's palette:
  saturated orange / blue / purple / pink, glowing light, no muddy middle.
  No people (different from the walker Reels).
- **Cuts** on the song's big hits (read off the waveform, verify with
  `tools/cutcheck.py`); the drop at 7.4 s gets the most spectacular world.
- **Different from earlier Reels:** 01 walker (sideways, a man walking),
  02 Christmas worlds (upright, bells), 03 zoom loop, 04 trip walker,
  so: sideways, no figure, vibrant spring/twilight palette, Runaway.
- **Cost:** ~7 clips × 9–12 credits ≈ 70–85 (images free, Nano Banana 3).

## Worlds (prompts, 2026-12-08): Nano Banana 3, 16:9, 2K, x2 each, Ultra account

Shared look line appended to every prompt: "Wide 16:9 cinematic shot,
hyper-vibrant dreamy fantasy, saturated orange, pink, violet and cyan
glowing light, soft haze, highly detailed, photoreal, magical. No people, no
text." Worlds: 1 lantern cliff village above a sea of clouds; 2 treehouse
town in colossal glowing trees; 3 cottage island on a mirror lake under the
Milky Way with lavender shores; 4 floating flower-meadow islands with
waterfalls at sunrise; 5 cherry-blossom lantern canal town at dusk; 6
bioluminescent flower valley under a giant moon; 7 pastel cliff village by a
glowing sunset sea with hot-air balloons; 8 (the drop) a colossal glowing
tree of life full of lanterns and tiny houses under swirling galaxies.

## Reel 05 built (2026-12-08 night), waiting for the user with 06 and 07

- Images: 2 per world (x2), picks a/b noted in `reels/06/worlds/` (rejects in
  `worlds/cand/`, untracked); 9th world "home" (cottage at the end of a
  lantern path) added so no beat goes uncut. All 18 images passed close-up.
- Clips (Ultra account): Omni 1.2 Flash · Frames · 16:9 · 720p · 3 s · x1 =
  9 credits each, 9 clips = **81 credits**, every one usable first time.
  Start frames picked from the project's own images (Start → asset list →
  click twice; the list is virtualised: scroll it to the bottom first).
  Motion prompt pattern: "Slow cinematic camera push-in …, smooth and
  steady. [living things: lanterns drift up / waterfalls flow / petals fall
  / balloons rise / aurora ripples / fireflies]. Everything else stays solid
  and in place: [main objects] keep their exact shape, no new objects
  appear. No people, no text, no cuts."
- **Uploading files** to this new account first shows a "Rights to use this
  image" agreement; accepting it is the user's call (Claude may not click
  "I agree"). Starting from project images avoids it.
- **4K Upscaled video costs 50 credits a clip** on Ultra (1080p upscale is
  free): 1080p used; the sideways builder scales 1920x1080 to 2560x1440.
- Timing (waveform chart, not the beat tracker alone): the song has a lull
  5–7.3 s, the **drop at 7.43**, big hits every ~2.47 s (9.95, 12.41,
  14.89) with soft beats between (8.71, 11.19, 13.68). Approved intro cards
  to 5.09 (≈ their 5.06 design length); worlds: cliffs, islands, **tree of
  life on the drop**, lake, sakura, treehouses, moon valley, seaside, home
  (holds to 16.95 as the song fades). `reels/06/edit.json`,
  `python -m neverplaces.build_walker neverplaces/reels/06` → `preview.mp4`
  (1440x2560, 16.9 s, gain −2.1 dB → −16.5 LUFS, song swells in under the
  intro from −20 dB). `tools/cutcheck.py`: every cut on its hit (drop 7.43
  exact). Cover = the tree of life cropped upright; caption agiaayush-style
  title + keyword list.

## v2 (2026-12-08 night): user "the timing of when the images start is not right and when they swap is also not right"

- v1's faults: the worlds started at 5.09, **inside the song's quiet lull**
  (nothing in the music says "go"), and the soft-beat cuts (5.10, 6.27, 8.70,
  11.19, 13.68) came from the beat tracker, **~0.14 s before** the audible
  peaks (cutcheck: 5.10 vs 5.25, 6.27 vs 6.42, 8.70 vs 8.84).
- v2: cut **only on the clearly audible hits**: the 4 strongest onsets of
  the clip (2.72, 3.88, 7.43 drop) then the booms every ~2.47 s (9.93,
  12.40, 14.89); end 16.95. Six worlds: islands (2.72), lantern cliffs held
  through the lull at 0.84x (3.88–7.43), tree of life on the drop, lake,
  sakura, home. Intro = the rotate card only, ending on 2.72. cutcheck:
  every cut within 0.02 s of its hit. v1 kept as `edit-v1.json`.
- Lesson: **a beat tracker's soft beats are not cut points.** Cut where a
  listener hears a hit (strongest onsets + the kick-band booms) and verify
  with `cutcheck.py` that each cut is within ~0.03 s *of a peak you can
  see on the chart*.

## v3 (2026-12-08 night): user "the images should appear on the beat drop when she says and I was running…"

The worlds now start **on the drop (7.43)**, the line "and I was running";
the rotate + headphones cards cover the build-up (intro 7.43 s; song
swells in from −14 dB). Then a world on each boom: tree of life (drop),
lake 9.93, sakura 12.40, home 14.89, end 16.95 (4 worlds). cutcheck: each
cut within 0.02 s. v1/v2 kept as `edit-v1.json` / `edit-v2.json`.
Lesson: on a song with a famous line, **the first world goes on that
line** (the hook the audience waits for), not on the first loud hit.


## User verdict on v3 (2026-12-08 late): not approved yet, "not horrible"

"Tell the other session to add maybe 1–2 clips at the end of it and that
template is also pretty good, it does take a bit to start but maybe that's
fine, I also really like that Japanese aesthetic."
To do next session:
- **Add 1–2 worlds at the end** (after the home cottage, on the next booms
  ~17.4 / ~19.8). Our Runaway upload is only 17.2 s (it fades out at 16.5),
  so first find a **longer upload of the same version** (same speed/key:
  chroma-match it against `sounds/runaway-agiaayush.m4a`, method in
  `sounds/README.md`), speech-check it, then extend the cut list. Unused
  clips ready: `clips/01-cliffs`, `02-treehouse`, `04-islands`,
  `06-moonvalley`, `07-seaside` (and the Japanese sakura canal is the
  user's favourite look: consider making the ending world Japanese too,
  e.g. a torii gate path or a lantern-lit ryokan street).
- The slow start (intro cards until the drop at 7.43) is acceptable to the
  user for now.

## v4 in progress (2026-12-09): 2 more worlds at the end (user, after rewatching v3)

- **Song extended in our own recording** (no other upload matched: the 7
  longest "Runaway" uploads on Instagram are other speeds/keys, best 0.57 with
  a tempo + key change, so a splice would be audible). At the boom **14.907**
  the audio jumps back to the boom **9.938** (40 ms crossfade under the boom;
  spectrum/harmony similarity 0.77/0.65 on the 1.6 s after each). Result
  `sounds/runaway-agiaayush-extended.m4a`, 22.17 s: new booms at **17.40**
  and **19.88**, then the song's own fade. Everything before 14.9 s is
  unchanged.
- Worlds: tree (7.43), lake, sakura, **NEW Japanese world (14.89)**, lantern
  cliff village (17.40, existing clip, free), home (19.88 → 22.1, still the
  ending). Draft `reels/06/edit-v4.json`; v3 kept as `edit-v3.json`.
- **Built 2026-12-09 (v4 preview, waiting for the user):** the user wanted two
  *new* clips (not the unused cliff village), so both Japanese images went in:
  **torii-gate tunnel up a sakura mountain at dusk with Fuji** (14.89,
  `clips/10-japan.mp4`) and **five-story pagoda above a sea of clouds at
  sunrise with Fuji** (17.40, `clips/11-pagoda.mp4`). Images: Nano Banana 3,
  16:9, 2K, x2 per idea, checked close up (beams, roofs, lanterns clean).
  Clips: Omni 1.2 Flash, Frames, 16:9, 720p, 3 s, x1 = 9 credits each (18
  total), 1080p upscale download (free). Motion prompts: "Slow cinematic
  camera push-in up the path of torii gates / toward the pagoda, smooth and
  steady. [petals drift, lantern flames flicker, mist / the sea of clouds
  rolls, sunrise rays shift, lanterns sway]. Everything else stays solid and
  in place: [the gates, steps, lanterns, pagoda, mountain] keep their exact
  shape, no new objects appear. No people, no text, no cuts." Both usable
  first try. Preview 22.1 s; cutcheck: every cut within 0.02 s (7.43, 9.93,
  12.40, 14.90, 17.40, 19.87).
- After approval: `reel.mp4` + `post.json` with a `not_before` **after 06
  (Fri Dec 11)**, e.g. Sat Dec 12 12:00, or it jumps ahead of 06; TikTok in
  Studio (AI label on); cover + caption already in the folder.
- On the second PC the Ultra account is Chrome's **/u/1/** (it's /u/5/ on the
  first PC); the project URL ends `0f2b8c28-…`.

## v5 (2026-12-09): user "the audio just resets midway … no home cottage, just the 2 new ones"

- The v4 song extension (jump back to an earlier boom) is **audible as a
  reset**: the lyric repeats. Don't loop a sung chorus to lengthen it.
- No longer copy of this version exists: the 7 longest "Runaway" uploads are
  other recordings/mixes (best match ~0.5 even after testing speed-ups
  0.84–1.24 with a 36-bin chroma), so a splice can't be seamless.
- v5 = the original 17.2 s song, uncut: tree of life (drop 7.43), sakura
  (9.93), **torii tunnel (12.40)**, **pagoda above the clouds (14.89 → 16.95)**;
  lake and home dropped. cutcheck: all within 0.02 s. `edit-v5.json`.
