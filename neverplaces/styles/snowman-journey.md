# Snowman's journey (vertical story, slowed "Snowman")

**APPROVED 2026-12-08 (v3), user: "a very good template possibility and reel, I like it, approve".
Scheduled Fri Dec 11 12:00 on Instagram/Facebook (`reels/05/reel.mp4` +
`post.json`) and TikTok (Studio, AI label on, both checks "No issues found").**

## TEMPLATE: the "sendable story" Reel (from Reel 06)
**A template = the same song + the same cut points** (user, 2026-12-09). New
Reels from it copy `reels/05/edit.json`'s `song` and `cuts` exactly
(slowed Snowman; 0, 4.76, 6.92, 9.03, 11.20, 13.33, 15.55, 17.61, 24.0) and
only drop new clips into the 8 slots: 1 alone/longing (4.76 s) · 2–5 journey
(~2.1 s each) · 6 the meeting · 7 **"you are my home"** (together) · 8 long
wide ending (6.4 s; needs an 8 s clip). Second use: **Reel 07, long-distance
otters** (`styles/otters-long-distance.md`): slot 1 was a side-by-side split
screen of the two of them apart. User on it: "a bit mid but not horrible".

A tiny journey of one cute stand-in character to meet someone, told in 8–9
shots on a love song's big kicks, ending on a lyric about home/love:
1. Hero image of the character (Nano Banana 3, 9:16, x2), then every shot
   with the hero (or the latest two-character image) attached as a
   reference: "the exact same [character] as in the reference image (…)".
2. Shots: alone & longing → fast journey (1 bar each) → arrival (2 shots)
   → meeting → close-up of them together on the key lyric → long ending.
3. **A cut on every big kick while the singing is going** (the user asked for
   both extra cuts: 11.20 and 15.55); only the ending shot may hold.
4. Clips Omni 1.2 Flash 9:16 (3 s for 1-bar shots, 5 s for 2-bar, 8 s for
   the ending), animate the characters gently; `build_cuts.py`; cutcheck.
5. Caption: the story in one line + emoji; cover = the meeting/cuddle.
Total ≈ 110 credits. Ideas for the next ones: `docs/style-library.md` →
"STRATEGY: make Reels people SEND to someone".

## Reel 06 brief (2026-12-08; user: three Reels in parallel without check-ins, "minimize cost by perfecting the images first")

Research (Instagram, 2026-12-08): on Sia "Snowman" the winners are romantic
snowy "home for all seasons" scenes (557K-like snowy London walk on that
line) and lyric edits (238K likes); our slowed @lecus_edits upload
(`sounds/snowman-slowed-lecus.m4a`, audio 29331780309779404, 1.8K Reels,
top 246K) carries "…you are my home, my home for all seasons…" (~12.8–20.5 s).
Soft Spots already uses Snowman for cozy "which one" scenes, so never.places
tells a story instead, following the lyrics ("I'm never leaving… you are my
home… let's hit the North Pole and live happily").

- **Character:** one small snowman (coal button eyes, carrot nose, red knitted
  scarf, twig arms), kept identical with Nano Banana 3 reference images (the
  hero image is attached to every later prompt).
- **Shots (9:16, one per 2 bars ≈ 4.3 s; kicks at 0.46, 4.75, 9.03, ~13.3,
  17.61, 21.56):** 1 alone in a snowy field at night, village lights far away;
  2 sledding down an aurora-lit slope through crystal ice trees; 3 riding a
  tiny steam train across a frozen ocean under the Milky Way; 4 arriving at a
  colossal glowing ice palace at the North Pole; 5 meeting Mrs. Snow (pink
  scarf), twig hands touching under the aurora; 6 both on a hill watching
  the aurora, snow falling (end ~24 s).
- **No enlarging:** 9:16 clips downloaded 4K and only scaled down.
- **Cost:** 6 clips × 5 s × 3 credits = 90 (images free).

## Reel 06 built (2026-12-08 night), waiting for the user

- Images (Nano Banana 3, 9:16, x2): hero first (`images/1-alone.jpg`, pick a),
  then every shot with the hero attached as an **ingredient** ("Add
  ingredients to the prompt box" → the asset, click twice; it drops off
  after each prompt, so re-attach every time) + "The exact same little
  snowman as in the reference image (…)". Identity held in all 10 images.
  Picks: sled a, train a, palace b (a looked like a famous theme-park
  castle), meeting a (twig hands touching), hill a. Mrs. Snow = pink scarf +
  holly sprig.
- Clips (Omni 1.2 Flash, Frames, 9:16, 720p, x1): alone 5 s, sled 3 s, train
  3 s, palace 5 s, meeting 5 s, hill 8 s = **87 credits**, all usable first
  time; the snowmen are animated (he tilts his head up; they turn and hold
  hands; she leans on his shoulder).
- Cuts on the big kicks (waveform chart): 4.76, 6.92, 9.03, 13.33, 17.61,
  end 24.0 (fade 1.6 s). The meeting covers "you are my home, my home for
  all seasons" (14.9–19.2 s in the speech check, i.e. the lyric).
- New builder **`neverplaces/build_cuts.py`** (upright, no intro): `edit.json`
  → `preview.mp4`, 1080x1920, 24 s, −16.5 LUFS (gain −3.3). Cover = the
  meeting image; caption "The snowman who found his home ☃️❄️".

## v2 (2026-12-08 night): user "almost perfect… on 'I want you to know that I'm never leaving' it stays on the crystal fortress… needs another cut on that same background beat"

The palace shot held 2 bars (9.03–13.33) over that lyric. Added a cut on the
**11.20** kick to a new closer shot: the snowman walking up the lamp-lit
path to the palace's open gates (`images/4b-gate.jpg`, ref-image prompt,
pick b of 2; clip `clips/4b-gate.mp4`, 3 s = 9 credits). Cuts now 4.76,
6.92, 9.03, **11.20**, 13.33, 17.61, end 24.0. Rule for this format: **every
big kick during singing gets a cut** unless the shot is the ending.

## v3 (2026-12-08 night): user "that cut is perfect, but … one more time when she says you are my home when the two snowmen are cuddling"

Cut on the **15.55** kick (in "you are my home") from the meeting to a
close-up of the two cuddling (`images/5b-cuddle.jpg`, made with the
meeting image as the reference so both stay identical; pick a = eyes
closed, his arm around her; clip `clips/5b-cuddle.mp4`, 3 s = 9 credits).
Cuts: 4.76, 6.92, 9.03, 11.20, 13.33, 15.55, 17.61, end 24.0; cutcheck:
all within 0.08 s of a kick. The hill ending still holds 17.61–24.0.
