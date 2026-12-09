# Otters, long distance (sendable story, "Two Different Worlds")

## Reel 07 brief (2026-12-09; user: "plan it out, do some research and start on Reel 07")

**Why this idea (research 2026-12-09, TikTok search as never.places; Chrome's
Instagram was on the user's personal account, so it wasn't used):**
- "Sendable" winners right now: **long-distance animations** get huge share
  counts: "long distance relationships…" cartoon 868K likes / **139K shares**
  (sound: "Dimensions", Arcade Fire & Owen Pallett), "Distance doesn't kill a
  relationship" 353K / **76K shares**, "Distance relationship 💔" 226K / 44K
  shares (1 share per 4–6 likes). Also big: "us?" couple clips (680K, 571K),
  cute animal couples with "send this to someone you love/miss" (otters, red
  pandas, cats), best-friend "do you have a friend like this?" (183K).
- Graph API hashtag top_media only returns years-old posts: useless for
  trends.
- "Dimensions" on Instagram: all 5 uploads checked have voice-overs
  (speeches, a religious message, vlogs): **unusable**.

**Concept:** "otters hold hands while they sleep so they don't drift apart"
(a real fact people know) → a long-distance story people send to their
partner. Caption: "otters hold hands so they don't drift apart 🦦 send this
to your otter". Theme for the set: **all ocean worlds** (different from
Snowman's winter North Pole).

**Song:** #25 "Two Different Worlds" (KoruSe & mzmff,
`sounds/25-two-different-worlds.m4a`, audio 1168642204301389, 19K Reels, top
2.9M; the user had marked it "potential future song"). **Speech check: no
speech.** Shape (beats.py): soft hit 1.9, quiet swell 3–15 s, opens up
16.5–18.7, then strong hits every **1.87 s**: 18.74, 20.6, 22.5, 24.4, 26.3,
28.1, 30.0 (clip ends 30.12).

**Shots (9:16):**
1. 0–5: both asleep holding paws on a moonlit sea (hero).
2. 5–10: the current slowly pulls their paws apart; she drifts into mist.
3. 10–16: **split screen "two different worlds"** (built in ffmpeg, free):
   her alone in a lantern-lit cove / him alone in a glowing lagoon, both
   looking up at the same moon.
4. 16.5→28: his journey back, one world per hit: riding a whale's back
   across the sea, a glowing jellyfish cave, past icebergs, under a giant
   wave full of stars…
5. 28–30: he reaches her; they hold paws again (end).
**Characters:** him slightly bigger, darker brown fur; her a little smaller,
lighter cream face, small pink flower behind one ear. Hero image attached as
a reference to every later image (Snowman method).
**Cost:** ~9 clips ≈ 100 credits (images free). Proposed slot: **Sun Dec 13
12:00** (folder 07).

## Images (2026-12-09, Ultra account, Nano Banana 3, 9:16, 2K, x2 each; all free)
- Hero "otters-ref" (C2 of 4, close-up, paws clasped; checked close up:
  faces, flower, paws fine) → `reels/07/images/1-hero.jpg`. Every later
  image had it attached (tile → More options → **Add to prompt**) with "The
  exact same two sea otters as in the reference image (him: bigger, darker
  brown fur; her: smaller, light cream face with a small pink flower behind
  one ear)" or "Only the bigger/smaller otter from the reference image…".
- Picks, renamed in Flow so animating picks the exact image: **07-1 drift,
  07-2 her (lantern stilt-house cove), 07-3 him (bioluminescent lagoon),
  07-4 whale, 07-5 jelly, 07-6 ice, 07-7 wave, 07-8 lanterns, 07-9
  reunion**. Rejected: both first whales (tall shark/orca dorsal fin:
  regenerated as "a real humpback… knobby head, long white pectoral fin…
  NO tall dorsal fin"), jelly #11 (stretched body).
- Storyboard sent to the user before any video credits (rule).
- Clip plan (~135 credits): hero 5 s, drift 6 s, her 8 s + him 8 s (split
  screen), 5 journey shots 3 s each, reunion 5 s.

## v1 built (2026-12-09), preview to the user
- Clips (Ultra, Omni 1.2 Flash, Frames, 9:16, 720p, x1, 1080p downloads):
  asleep 6 s, drift 4 s, her 8 s, him 8 s, whale/jelly/ice/wave 3 s,
  lanterns 4 s, reunion 4 s = **138 credits**, all usable first time.
  Start frames from the renamed images via Start → **Search assets** (the
  picker list is virtualised; searching the name and one click attaches it).
  Flow auto-titled her clip "Woman floating…": just the title (the prompt
  said "she"); the clip is the otter.
- Downloads: after switching to another clip on the edit page, the first
  "Download media → 1080p" click does nothing; open the menu, Escape, open it
  again, then click 1080p (check for the "Upscaling your video" notice).
- Split screen = `clips/3b-split.mp4`: side by side (not stacked) so each
  half keeps the otter AND the moon: her crop x 380, his x 340, 540 px each,
  4 px white@0.55 divider.
- Cuts (strong onsets, 1.87 s bars): 0, 5.65, 9.42, 16.90, 18.77, 20.65,
  22.53, 24.42, 26.28, end 30.10 (fade 0.9). Song is −11 LUFS → gain −5.5 dB
  → −16.7 LUFS. `python -m neverplaces.build_cuts neverplaces/reels/07`.
- Caption draft in `reels/07/caption.txt`.

## v2 (2026-12-09): on the Snowman template (user: the song is "mid"; a template = same song + same cuts)
- Song + cuts copied exactly from Snowman (`reels/05/edit.json`): slowed
  "Snowman", cuts 0, 4.76, 6.92, 9.03, 11.20, 13.33, 15.55, 17.61, 24.0.
  Slots: alone/longing = split screen; journey = whale, jellyfish, star wave,
  lanterns; meeting = her in the cove looking up (3-her from 5.5 s, a part
  the split screen didn't show); "you are my home" = reunited holding paws;
  long ending = both asleep under the moon (NEW clip `11-ending.mp4`, 8 s,
  24 credits, from the wide moon image). Drift + icebergs + asleep close-up
  unused. Lesson: don't put two near-identical close-ups back to back (the
  first v2 had reunion → asleep close-up: looked like a glitch).
- Total spend on Reel 07: 138 + 24 = 162 credits.

## Approved 2026-12-09 ("a bit mid but not horrible") and scheduled Sun Dec 13 12:00
`reels/07/reel.mp4` + `post.json`; cover = the reunion frame at 16.4 s; TikTok
scheduled in Studio (AI label on, both checks "No issues found"). The
user's verdict on the "Two Different Worlds" version: song "mid".
