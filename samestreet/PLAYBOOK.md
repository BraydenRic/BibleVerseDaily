# The Same Street playbook (@the.same.street)

The uniform-dreamcore account (idea 15 in `docs/growth-plan.md`). **Update
this file whenever something is learned or decided**, with dates.

## Status (update every session)

- **2026-12-11 night: the.same.street is queued through Dec 24, both slots.**
  01 posted; 02-27 queued on Instagram/Facebook (post.json) and TikTok
  (Studio). Folder 13 (christmas lights, Dec 24 18:00) was renamed to **27**
  because the queue posts in folder order and stops at the first held Reel.
  New tonight (all checked frame by frame before scheduling):

  | # | when | type | theme | caption |
  |---|---|---|---|---|
  | 13 | Dec 17 18:00 | beat-cut | after the rain | the street right after it rains 🌧️✨ |
  | 14 | Dec 18 12:00 | animated | balloon day | every house got the same balloon 🎈 |
  | 15 | Dec 18 18:00 | beat-cut | sakura | spring never leaves this street 🌸 |
  | 16 | Dec 19 12:00 | animated | first snow | the first snow, every year, exactly the same ❄️ |
  | 17 | Dec 19 18:00 | beat-cut | nightmare | don't stay here after dark 🌑 |
  | 18 | Dec 20 12:00 | animated | lantern night | one lantern for every house 🏮 |
  | 19 | Dec 20 18:00 | beat-cut | golden hour | it's always 6:58pm here 🌇 |
  | 20 | Dec 21 12:00 | animated | nightmare A (moons) | the moon here is wrong 🌕 |
  | 21 | Dec 21 18:00 | beat-cut | autumn | the trees here never drop their leaves 🍂 |
  | 22 | Dec 22 12:00 | animated | rainy night | this street when it rains at night 🌧️ |
  | 23 | Dec 22 18:00 | beat-cut | bloom | every garden, one colour 🌷 |
  | 24 | Dec 23 12:00 | animated | nightmare B | something is wrong on this street 🕯️ |
  | 25 | Dec 23 18:00 | beat-cut | impossible homes 2 | which one would you live in? 🏠☁️ |
  | 26 | Dec 24 12:00 | animated | christmas delivery | christmas gets delivered to the same street every year 🎁 |
  | 27 | Dec 24 18:00 | beat-cut | christmas lights (was 13) | every house, the same christmas 🎄 |

  **TikTok: all 14 scheduled the same night** (cover, AI label, both
  checks clear, each confirmed once in the content list; ~21 uploads that
  day without hitting TikTok's daily content-check limit). Two faults:
  the cover editor sometimes takes >3 s to show "Upload cover" (wait 6 s
  after "Edit cover"), and on Reel 24 the music-check switch didn't take
  the scripted click; a real click on `[data-e2e=copyright_container]
  .Switch__thumb` fixed it.
  **User review (2026-12-11, by voice): 13-26 "all fine"**, no changes;
  Downloads review copies deleted.
  **Next empty slot: Dec 25 12:00.** Animated: 28 clips x 9 credits = 252
  (Omni 1.2 Flash, Frames, 720p, 3 s). Video download that works: tile
  "More options" (eval click) → **hover** "Download" → click "Download" →
  click "720p Original size" (clicking Download without the hover closes the
  menu). Files arrive as `<Title>_<id>.mp4`; moved by download order.
  Fault: Flow's video sub-mode flipped Frames → Ingredients once (after a
  tile-menu test); the "Start" button vanishes, so batches stop safely.
  Re-select Frames in the settings menu.
- Beat-cut timing is final: the tapped template in `beats/04-template`
  (a test with extra drop cuts + rounded frames was rejected, 2026-12-11).
- **Nightmare version in progress (user, 2026-12-11)**: 14 of 24 scenes
  made and shown (`explore/2026-12-12-nightmare/`, section "Nightmare
  uniform" below). Remaining 10 + remakes of 06/07 wait for NB3's daily
  limit to reset. Waiting for the user's picks before any video.
- Image library for the next beat cuts: `explore/2026-12-11-round3/<theme>/`
  (160 images; 20 round-3 prompts still unmade: impossible homes 04-11,
  balloon day, lantern night, christmas delivery). **Don't reuse images
  too much across Reels** (user, 2026-12-11: fine as it is, but avoid it
  from now on).
- Chrome's TikTok and Instagram are logged into the.same.street.
- **To study (user, 2026-12-11): Instagram @heavens_artcore**, "a similar
  thing to the types of images and videos we are doing, except just
  hyperrealistic"; user wants to try mimicking it (the technique, not the
  content). First look (2026-12-11): a tiny account (4 Reels, 12 followers,
  9-16 s each, "Original audio", backrooms/dreamcore hashtags) that
  **reposts @dreamz.core** (its watermark is on the video). The look:
  photoreal dreamcore, e.g. a car-window POV past a lone house in a snowy
  field under a huge glowing sunset sky with cloud streaks. So the real
  source to study is **@dreamz.core**. Not finished: Chrome blocked the
  extra frame downloads from instagram.com after the first one (allow
  "multiple downloads" for instagram.com or ask the user).

## The look (user, 2026-12-10: "this is what I was looking for this entire time")

Too perfect, too clean, too uniform: giant round trees in a dead-straight
line, identical houses in different pastel colours in a row, one flat green,
deep blue sky, round white clouds. Smooth "dreamcore" finish with some
texture in the trees. Full recipe, the user's ratings, the consistency rule
(the `u-style` reference image) and the full-animation rule:
`endlessplace/PLAYBOOK.md` → "Uniform dreamcore". Proven Reels made in this
style: never.places 12 / 14 / 16 (`neverplaces/reels/`).

- Video: one slow camera move per shot plus everything that would move
  (clouds, trees, water, doors). Not the house-tour still camera.
- Clips: Flow Omni 1.2 Flash, Frames, 720p, **3 s** (cheapest) slowed to
  fit by `architecture/build_tour.py` (RIFE v4.26); **download every clip
  as 720p Original size** and let the build upscale it with Real-ESRGAN
  to 1440x2560 (default since 2026-12-11, "Best-quality pipeline" below).
- Song: **The Endless Place's "main"** (user, 2026-12-11: "main sounds good
  to me"). It's the trend sound for this exact look (13K Reels, the 7.6M
  one), so sharing it doesn't tie our accounts together; matching visuals
  and times would. Cuts 3.622 / 7.245 / 10.879, end 14.5 (4 shots).
  Options played to the user (heavens, music box lullaby, snowfall, two
  different worlds) are kept for variety later.
- Keep it apart from The Endless Place (megastructures, POV dreams,
  "I've been here before" nostalgia) and never.places (multi-theme).

## Setup

- **2026-12-11: Instagram @the.same.street** made by the user in the phone
  app (from the profile switcher).
- **2026-12-11: Facebook Page "The Same Street"**, facebook.com/the.same.street,
  made by Claude from the user's Facebook (Facebook was acting as The
  Endless Place's Page; /pages/create said "This content isn't available"
  until switched back to the personal profile via Account → Quick switch).
  Category Digital creator, Page type Creator, bio "nothing ever changes
  here", handle the.same.street, profile picture `brand/profile.jpg`.
  Friend invites skipped; marketing emails and "Page notifications on your
  profile" turned off.
- **2026-12-11: Instagram switched to Creator by the user.** Name "the same
  street" and profile picture set by Claude from **Accounts Center on the
  web** (accountscenter.facebook.com/account_overview → the.same.street,
  Accounts Center id 17841453812043208 → Name / Profile picture; the
  account sits in the user's Meta account with the others). Verified on the
  logged-out profile page. Bio and the Page link aren't in Accounts Center:
  phone app only (web logins as a brand-new account get blocked, and the
  Page's "Connect Instagram" popup offers whatever Instagram is logged into
  Chrome, which is the personal account: never connect that).
- **2026-12-11: bio and Page link done by Claude from the website** after
  the user logged Chrome's Instagram into the.same.street (instagram.com
  in a normal tab; no approval prompt this time):
  - Bio: instagram.com/accounts/edit → Bio → Submit (verified after reload).
    Left the new "AI-generated profile" switch off.
  - Page link: Facebook, acting as the Page (profile menu → Switch Now on
    the Page) → facebook.com/settings/?tab=linked_instagram → Connect
    account → Connect → "Choose Instagram message settings" Continue →
    a popup tab "Log in as the.same.street" (**check the name: it offers
    whatever Instagram Chrome is logged into**). A normal click there does
    nothing; a JS `.click()` on the "Log in as …" element finishes it. Then
    "Adding this Instagram profile to your business portfolio" → Add (a
    portfolio named the.same.street, only the user has access). The page
    then shows "Connected Instagram: @the.same.street".
- **Posting access (2026-12-11):** Graph API Explorer → Generate Access
  Token → "Edit settings" (popup tab; buttons need JS `.click()`): ticked
  The Same Street (Page 1431007036773761) and the.same.street
  (17841453812043208) with every other Page and Instagram account left
  ticked (4 + 4) → Save. Then `FB_USER_TOKEN` copied from `softspots/.env`
  (the only `.env` on this PC) into `samestreet/.env`, `connect` (Page token
  never expires), `push-secrets` (SAMESTREET_* set), three lines added to
  `.github/workflows/reels.yml`. Checked afterwards that the token still
  finds all four Pages (softspots3, the.endless.place, never.places,
  the.same.street).
- **TikTok @the.same.street** made by the user in the app; nickname "the
  same street". Picture and bio set by Claude from the website (Edit
  profile → Choose File → Apply, then Bio → Save). The logged-in profile
  kept showing "No bio yet." for a while; the logged-out page
  (`"signature"` in the HTML) showed the bio was saved.
- Profile everywhere: name `the same street`, bio `nothing ever changes
  here`, picture `brand/profile.jpg` (the endless street with the giant
  tree line, 1080×1080 from the 1080p frame of never.places 12's first clip).
- **Chrome is now logged into the.same.street on both Instagram and
  TikTok** (2026-12-11).
- Next: its own song, then the first week of Reels (images shown to the
  user first). `account.json` stays `"enabled": false` until the first post
  is checked.

## Week 1 (Dec 23-29), images done 2026-12-11

User (2026-12-11, voice): "make them in that same style, but some a little
darker themed, some a little lighter … as much uniqueness in this same
exact style as the people making Reels that go viral … create the images
for now, I'll let you know if we want videos" (saving Flow credits).
**Images only until the user says to animate.**

| Reel | Date | Theme | Mood |
|---|---|---|---|
| 01 | Dec 23 | summer forever (canal street, playground under giant trees, lawn pool, fenced grid) | light |
| 02 | Dec 24 | christmas eve (lit identical houses in snow, giant cone tree, lit grid from above, lamppost road) | dark |
| 03 | Dec 25 | snow day (snowy pastel street, snowman army, frozen round pond, snowy tree line) | light |
| 04 | Dec 26 | the night street (moonlit street, lone lamp + bench, glowing round pool, lamp road to the moon) | dark |
| 05 | Dec 27 | cotton clouds (clouds on the lawn, floating lawns, stair into clouds, road over clouds) | light |
| 06 | Dec 28 | pastel morning (sunrise street, hill + pink sun, topiary rows, pier on a pink lake) | light |
| 07 | Dec 29 | last light (dusk cul-de-sac, lone lit door, bus stop, lit terraces) | dark |

Method: prompts in `reels/NN/image-prompts.json` = a shared style core +
a per-theme lighting block + the scene + the reference line. Every prompt
had the **`u-style` image attached** (Flow project never.places) with "Use
the reference image ONLY for its visual style … Do NOT copy its
composition, its street or its time of day"; with that, night, dusk,
sunrise and snow scenes kept the same rendering and none copied the
street. Nano Banana 3, 2k, x2, 0 credits; 28 prompts queued back to back
(no usage limit hit). Picks (best of 2) saved as `reels/NN/shot1-4.jpg`
(1530×2720). Fast full-size download without opening each tile: in the
page, `fetch(img.src.split('=s512-rw').join('=s0'), {credentials:'include'})`
and an `<a download>` per pick (a regex written inside the Browser MCP
eval string lost its backslash and fetched 20 KB thumbnails instead).
Contact sheets per Reel: canvas of the 8 tiles, numbered, one download.

**User feedback on week 1 (2026-12-11, voice):**
- **Post as soon as possible, ideally today, then daily** ("it's a new
  account"); not from Dec 23. The table's dates are void.
- Images "not horrible, not anything special". Summer forever and
  Christmas Eve "not bad"; **the night street = "a very good idea"**, but
  the dark look can be improved. Wants **extremely high quality and high
  definition** pictures and videos.
- **Not always houses lined up:** "different events, just in that similar
  style". Be more creative; **research more accounts first**.

## Research: top #dreamcore posts (2026-12-11)

Instagram's #dreamcore keyword search (logged in as the.same.street; logged
out, `curl https://www.instagram.com/p/<id>/` gives `og:image` and the
likes/caption in `og:description`). Top 24 by the grid, likes:
- **anotherworldcore** 6M "Someone chose to live here 🏠" (a tiny house on
  top of a colossal grass cliff), 2M "Liminal dreams 🌝" (a glowing phone
  booth in a flower field at sunset). Same account as our "main" song.
- **Everyday events in a dream** do numbers: gaby_tomato 1M "Cloud Service
  Center | Now Open" (people boxing harvested clouds), uncanny_dreams 246K
  (clouds pegged on a washing line), lingrid336 224K "Who pan-fried
  tonight's moon?", bugugugugu_aigc 2M (retro woman mailing butterflies).
- **Nostalgic pink sunsets on ordinary places:** calituresdream 2M / 1M /
  123K (empty desert road, rainy suburb street, lone farmhouse).
- **Dark done right:** starry/milky-way skies over glowing flower fields
  (caelum.waves 392K, ft_bhv), a tree tunnel opening onto a blue night
  valley (parallelcoreheaven 849K): rich blue night + something lit.
- Bright Windows-XP green hills + deep blue sky + cumulus (heavens__artcore
  212K door on a hill, dreamcorer4lity).
- Captions are short and emotional ("the sky is remembering ☁️", "Trying
  to reach somewhere I can't", "Share this to the person who loves
  dreamcore 👀💗☁️").

## Round 2 images (2026-12-11)

Built on that research, in our uniform style: one **event/idea** per Reel,
4 shots. Prompts: `explore/2026-12-11-round2/prompts.json` (style core now
adds "ultra-detailed and crisp high-definition image, every leaf, blade of
grass and window sharp"; u-style reference as before; NB3 2k High, x2).
Picks (best of 2) in the same folder:
- **cloud harvest** (light): clouds growing in rows with a red tractor,
  clouds in crates, clouds on washing lines, a truck delivering a cloud.
- **moon night** (dark): the moon on a flatbed truck in the street, a
  crane hanging the moon, the moon in every identical pool, a ladder to
  the moon.
- **glow garden** (dark): glowing flower rows under the milky way,
  glowing front lawns with firefly rows, glowing round trees, a ring of
  glowing lily pads.
- **someone lives here** (light): a house on a colossal grass tower, in a
  round grass crater, on a ridge above the clouds, in a shallow sea.
- **sunset street** (warm): rain-wet street at pink sunset, a phone booth
  on a lawn, a pink ice cream truck on an endless road (shot 4, bicycles,
  is the weakest: the bikes barely show).

**Round 2 fixes (2026-12-11, user: "the moon one is a decent concept but
the execution is wrong, especially the ladder: it looks like a ladder on
the ground in front of the moon, and the moon is up in the sky"; the rest
"pretty good").** Fix that worked: put the impossible object **on the
ground and physically touching** the props, and say so: "a gigantic glowing
full moon rests on the flat lawn just beyond the last house … a long white
ladder leans against the moon's surface with its feet planted in the
grass, clearly touching the moon and casting a shadow on it. Realistic
scale and perspective." Crane: "taut steel cables holding a giant glowing
full moon wrapped in a heavy rope cargo net just above the rooftops". Also
redid the phone booth (now glowing onto the grass) and the bicycles (now a
pink bike at every fence). Prompts `r2b-*` in prompts.json; picks replaced
`r2-moon-night-2/4`, `r2-sunset-street-2/4`. Final set sheet shown to the
user.

## First videos (2026-12-11)

User (voice): "clean, crisp, smooth animation that makes sense … animate
one", plus a new idea: **a second format on the same song that cuts on
every beat**, "not sure animating is even necessary since you're changing
through them so much … put all the images together and sync them to every
beat".

- **Reel 01 "moon night" (animated)**, `reels/01/`: the 4 round-2 moon
  images (Flow assets renamed `ss-moon1..4`) → Omni 1.2 Flash, Frames,
  720p, **3 s, x1 = 9 credits each (36)**; prompts in
  `reels/01/video-prompts.json`: the truck rolls toward the camera, the
  camera tilts up with the crane, a drone glide over the pools, a push-in
  on the moon + ladder; tail "Smooth, steady, cinematic motion with no
  cuts … no morphing, no warping, nothing appears or disappears". All four
  came out clean. 1080p Upscaled downloads: 1 of 4 the first time, the
  other 3 on a retry with a 70 s wait. Built with
  `architecture/build_tour.py` (main song, slowed x1.25 to fill 3.6 s):
  435 frames, cuts 3.60/7.23/10.87 on the hits.
- **Beat-cut format**, `samestreet/build_beats.py` +
  `beats/01-the-same-street/beats.json`: 32 stills, one per beat. Beat
  grid = each of main's 4 sections (0.012 / 3.622 / 7.245 / 10.879 / 14.5)
  split into 8 equal slots (0.451 s), checked against the song's onset
  envelope (within ~0.03 s). Gentle 5% push-in per still (per-frame scale
  + fixed crop; a shrinking crop does nothing in ffmpeg). Order tells a
  day → sunset → dusk → glowing night → moon story, ending on the ladder.
  0 credits. 435 frames, 31 cuts, each on a beat (to the frame).

## Best-quality pipeline (2026-12-11, user: "research and find the best tools … make sure they are legit, then go ahead")

Research (web, 2026): for slow-motion fill **RIFE** is the reliable
default (GIMM-VFI scores higher in papers but makes artifacts on hard
frames; FILM is slower); for upscaling **Real-ESRGAN** is the safe standard
(SeedVR2 is the quality leader but very heavy). Both MIT/BSD, run locally
on the RTX 4070 Ti Super in `~/rifeenv` (PyTorch cu128).
- **RIFE v4.26** from the author's own Hugging Face (hzwer/RIFE), sha256
  checked; code identical to what was reviewed; weights loaded
  weights_only. On the ladder clip: in-between frames keep 89% of the
  source sharpness (minterpolate 84%), worst frame 72% (vs 64%).
- **Real-ESRGAN realesr-general-x4v3** from the author's GitHub release
  (xinntao v0.2.5.0, sha256 8dc7edb9…), compact net re-declared in
  `architecture/sr_upscale.py` (no basicsr), x4 then area-downscale.
- **Key finding:** Flow's own "1080p Upscaled" adds a wormy texture on
  roads/grass/moon; **720p original → Real-ESRGAN → 1440x2560** is clean
  and smooth. So: download "720p Original size" (instant), keep in
  `reels/NN/src720/`, tour.json `"interp": "rife", "sr": true, "size":
  [1440, 2560]`. Build ~2.5 min. Encode capped `-maxrate 22M -bufsize 11M`
  (Reel 01 peak 20.6 Mbps < Instagram's 25).
- Reel 01 final: 1440x2560, 435 frames, cuts 3.60/7.23/10.87 on the hits,
  -16.1 LUFS. Caption "who ordered the moon? 🌙☁️" + 5 dreamcore tags;
  cover = the ladder image.

## Posted

- **2026-12-11: two posts a day** (user: "switch to two a day on this one"; noon = animated, 6 pm = beat-cut), `account.json` post_times 12:00 + 18:00. **Queued on Instagram/Facebook (post.json) and scheduled in TikTok Studio, each confirmed once in the content list:**
  | # | When (PT) | Format | Theme | Caption |
  |---|---|---|---|---|
  | 02 | Dec 12 12:00 | beat-cut | template (mix) | pick one to live in forever ☁️💭 |
  | 03 | Dec 12 18:00 | beat-cut | poolrooms | would you swim here? 🫧 |
  | 04 | Dec 13 12:00 | animated | someone lives here | who lives up there? 🏠☁️ |
  | 05 | Dec 13 18:00 | beat-cut | blue hour | the hour everything feels like a memory 🌙 |
  | 06 | Dec 14 12:00 | animated | cloud harvest | cloud season 🌾☁️ |
  | 07 | Dec 14 18:00 | beat-cut | water world | the water is always this calm here 💧 |
  | 08 | Dec 15 12:00 | animated | glow garden | the garden only glows at night ✨ |
  | 09 | Dec 15 18:00 | beat-cut | winter wonder | it never stops snowing here ❄️ |
  | 10 | Dec 16 12:00 | animated | sunset street | this street at 7:42pm 🌅 |
  | 11 | Dec 16 18:00 | beat-cut | pastel sky | wake me up here ☁️💗 |
  | 12 | Dec 17 12:00 | beat-cut | summer days (kites/picnic swapped for impossible homes) | summer that never ends ☀️ |
  | 13 | Dec 24 18:00 | beat-cut | christmas lights | every house, the same christmas 🎄 |
  **Next empty slot: Dec 17 18:00** (then Dec 18-24 except Dec 24 18:00).
- Beat-cut image order: the 11 a-takes in scene order, then the b-takes in the order 6,1,8,3,10,5,2,9,4,11,7 (no scene twice in a row), the strongest image last (the 1.7 s hold). Builds in `beats/<theme>/` (reel.mp4 there is git-ignored; the copy in reels/NN is posted).
- Animated: start frames uploaded straight from the local picks (Start → Upload media → the file → Add to prompt), so the exact image is used; 16 clips x 9 = 144 credits (8,421 left before); queued at ~1 per 40 s with no "unusual activity" trouble; 720p originals downloaded; built with the default pipeline (Real-ESRGAN 1440p + RIFE). Encode cap lowered to 18 Mbps in build_tour.py (24.6 Mbps peaks at 22M were too close to Instagram's 25); final peaks 19.7-20.5.
- TikTok: Dec 16's first upload hung on "Music copyright check" (switch came up off; turning it on left it checking for 2+ min); Discard → beforeunload dialog → accept → fresh upload, then a real click on the music switch → both checks clear in ~25 s.
- Old week-1 image folders moved from reels/01-07 to `explore/2026-12-11-week1/` (they were taking post numbers).

- **Reel 02 "pick one to live in forever ☁️💭"** (beat-cut template, 22 images) queued **Sat Dec 12 12:00** on Instagram/Facebook (post.json; account `"enabled": true` since 2026-12-11, the user checked Reel 01 on the phone) and scheduled in TikTok Studio (cover, AI label, both checks clear). Encode fix: the beat cut peaked at 25.9 Mbps (fast cuts burst); `build_beats.py` now caps `-maxrate 18M -bufsize 9M` (peak 21.0).

- **2026-12-11 ~12:15 PT: Reel 01 "who ordered the moon? 🌙☁️"** (moon
  night, 1440p pipeline) posted by hand after the user's OK:
  Instagram https://www.instagram.com/reel/Dg0hYKPuHZl/ , Facebook
  https://www.facebook.com/reel/1379571200817352/ (`reelpost samestreet
  next`, after a `next --check` dry run), TikTok via Studio "Post now"
  (cover, AI label on, both checks clear; shows "Content under review, Only
  me" right after posting, normal for a new account). `account.json`
  stays `"enabled": false` until the user has checked the post on the
  phone and the next Reels exist.

## Beat cuts, redone on the notes (2026-12-11)

User on the first (fixed 0.451 s grid) version: "mid … not on the correct
beats … the beats change, bum bum bum bum bum, it has to be matched up on
the actual beat". Cause: main has bass only on its 4 drops; the rhythm is
the melody notes, unevenly spaced. `build_beats.py` now detects the note
onsets (spectral flux 30 Hz-3 kHz, threshold 0.45, min gap 0.18 s) and cuts
on the frame at or just before each note; writes `cuts.json`.
`beats/02-on-the-notes/`: 44 cuts (0.19-0.68 s apart, mean 0.32), 45
images in a day → sunset → dusk → glow → snow/moon arc ending on the
ladder, 1440x2560, every cut 0-33 ms before its note (never late).

## Beat cuts v3: the user's own beats (2026-12-11) = THE beat-cut template for "main"

v2 (every detected note, 44 cuts) was also wrong: user, "it's the song's
main notes, the main loudest sounds you cut on … look at other accounts".
Other Reels on this sound couldn't be measured (Instagram serves blob
video; the one measurable Reel was a single scene; the tab is throttled in
the background) and the waveform has no clean pattern (one boomy drop that
decays). **What worked:** a tap page (`tap the beat.html`, the song
embedded, tap pad/space bar, saves `beat-taps.json` to Downloads); the user
tapped once ("not perfect but it's those beats, lock them in"). Their taps
(`beats/03-tapped/taps-user-2026-12-11.json`) were within ±45 ms of real
note onsets, so each was snapped to the nearest detected onset (threshold
0.12, within 60 ms). Pattern: sections 1-2 hit about every 0.45 s for 5
hits after each drop, then hold; sections 3-4 change to +0.2, +0.55, +1.0,
+1.45, then a quick double at +1.7/+1.9. The user did NOT tap the drops of
sections 3-4 (kept as tapped).
**Template cuts (start 0.012, end 14.5):** 0.673, 1.01, 1.428, 1.823,
3.628, 4.093, 4.563, 5.01, 5.451, 7.448, 7.779, 8.233, 8.667, 8.945,
9.149, 11.105, 11.337, 11.842, 12.307, 12.492, 12.788 (21 cuts, 22 images;
the last image holds 1.7 s, a good spot for the strongest shot).
`beats/03-tapped/beats.json` has them as "cuts" (overrides detection).
Built at 1440x2560, 435 frames.

**v4, perfected (2026-12-11; user: "almost perfect … you should be able to
see the type of beat I'm trying to click on").** What the taps hit: the
**bright melody notes (500 Hz-4 kHz flux)**, not the sub-bass drops (the
untapped section 3/4 drops are pure sub/bass). Song structure **A A B B**
(spectral similarity sec1/sec2 0.89, sec3/sec4 0.95, across 0.82-0.86).
Section 1 taps had slipped (the song started as the user pressed Play), so
the template uses one rhythm per pair, snapped to melody onsets (≤38 ms):
- A (sections 1-2, from 0.012 / 3.622): +0.006 (sec 2 only), +0.471,
  +0.941, +1.388, +1.829
- B (sections 3-4, from 7.245 / 10.879): +0.215, +0.496, +0.976, +1.425,
  +1.657, +1.906
- **Final cuts:** 0.493, 0.94, 1.376, 1.829, 3.628, 4.122, 4.563, 5.01,
  5.451, 7.448, 7.726, 8.202, 8.667, 8.87, 9.143, 11.105, 11.401, 11.848,
  12.307, 12.51, 12.823 (`beats/04-template/beats.json`, 22 images).
Method for any new song: tap it once with `tap the beat.html` (kept as
`samestreet/tools/tap-the-beat.html`), find the band the taps sit on,
check section repeats, make each repeated section use one averaged
rhythm, snap to that band's onsets.

**Push-in (2026-12-11, user: "the zoom in is a bit too overpowering"):** was a fixed 5% per image, so 0.2 s cuts zoomed fast. Now a constant speed: `"zoom_per_second": 0.015, "zoom_max": 0.025` in beats.json (quick cuts barely move, long holds drift gently).

## Round 3 image bank (2026-12-11; user: "create all the images we would ever need for now, clean, highest quality")

Plan: 2 weeks of daily Reels alternating animated (4 shots) and beat-cut
(22 images). 100 prompts in `explore/2026-12-11-round3/prompts.json`:
8 beat-cut themes × 11 (x2 = 22 images each: winter wonder, blue hour,
pastel sky, water world, poolrooms, christmas lights, summer days,
impossible homes) + 3 animated ideas × 4 (balloon day, lantern night,
christmas delivery). Same style core + u-style reference; NB3 2k High x2.
- **Fast queueing:** prompts served from a local CORS server
  (`python3 cors_srv.py <dir>` on 127.0.0.1:8777, `fetch` from the Flow
  page works), stored in `window.__P`; each prompt = attach u-style (tool
  clicks), click the box, `document.execCommand('insertText', false,
  window.__P[key])`, Enter. ~16 s per prompt, tiny tool calls.
- **Fault: Flow's anti-automation check.** After ~80 prompts in ~25 min,
  the next 15 came back "Failed — We noticed some unusual activity. Note
  that browser extensions that modify the page may cause issues" (not
  charged). Stopped there; don't push through it. Done: 80 prompts = all
  7 full themes + impossible homes 1-3. **Not generated yet:** impossible
  homes 4-11, balloon day, lantern night, christmas delivery (20 prompts):
  run them later at a slower pace (a few per minute, spread over the day).
- Grid is virtualized: collect tiles by scrolling the
  `.cdk-virtual-scrollable` container and sort by position (newest
  first). Full-size files saved per theme in `explore/2026-12-11-round3/
  <theme>/NNa|b.jpg` (1530x2720, 160 files, 111 MB, kept local, not
  committed; commit only the picks a Reel uses).
- Weaker ones: summer-days 07 (kites read as a flat red mass), 08 (plain
  picnic blanket), winter 08 (plain swing). Strongest sets: poolrooms,
  blue hour, christmas lights, water world.

## User review of Reels 02-13 (2026-12-11)

"02 good, 03 good, 04 decent but reuses the same images as another one, 05
really good, 06 good, 07 fine, 08 good, 09/10/11 good, 12 good but the
timing might be a bit off, 13 same, a tiny bit off; besides that all good."
- **Rule: never reuse an image across Reels** (04's grass-tower house etc.
  were also in the 02 mix). Animated Reels and beat-cuts get separate
  images from now on.
- **Timing check:** all beat-cuts share one template and measure the same:
  every cut is 0-33 ms before its melody note (one frame at 30 fps), none
  late. What can read as "off": the song's two biggest booms (7.245 s,
  10.879 s) have no cut; the user's tapped cut comes ~0.2 s after each.
  Offered: add cuts on those two drops (23 cuts / 24 images).
- **New idea (user): a dark, gloomy, nightmare-ish version of the same
  uniform style** ("same exact style, just instead of happy, almost scary").
  To make next, at a slow pace in Flow.
- **Timing test rejected (2026-12-11):** Reel 12 rebuilt with cuts added on
  the two big drops (7.245/10.879) and every cut rounded to the nearest
  frame instead of the frame before. User: "this is just not good, it's a
  lot worse … keep what we had, it's good enough." **The tapped template
  (`beats/04-template`, floor to the frame at or before each note, no drop
  cuts) stays THE beat-cut timing.** `build_beats.py` keeps an opt-in
  `"frame_mode": "round"` but the default is unchanged.

## Nightmare uniform (started 2026-12-11)

User: "something that was dark, gloomy, or induced a little bit of fear …
same exact style … nightmare-ish". Same rows / round trees / pastel houses /
picket fences, but night, red or green storm skies, one light source. No
people, creatures or gore: the fear comes from order that is slightly
wrong (one red window, every door open onto black, a moon that is only in
the pond, one dark square in a lit grid, footprints to one door).

- Prompts: `explore/2026-12-12-nightmare/prompts.json` (header + per-scene
  "Lighting:" + "Scene:" + the u-style tail). NB3, 2k, High, x2, u-style
  ingredient attached, 0 credits.
- **Fault v1:** the plain night prompt came out like daytime turned down
  (evenly lit bright-green lawns, open doors grey). **Fix (works):** a
  LOW-KEY LIGHTING paragraph in the header ("most of the frame in deep
  black-blue shadow, lit ONLY by the named light sources, hard pools of
  light, grass dark not bright green, mood of dread") and the tail tells
  the reference not to pass on "its bright daylight, its bright green grass".
- Results (2026-12-11): strong = 01 red window, 02 open doors, 03 red-sky
  tree line, 05 moon only in the pond, 09 hedge corridor, 10 dark square,
  11 lit house, 13 empty ferris wheel, 14 footprints; decent = 04, 08, 12;
  **missed** = 06 swings (never frozen mid-air) and 07 curtains (no
  curtains visible) → rewritten as 06 tricycles tipped over on every lawn
  and 07 a close view along the upstairs windows.
- **Limit hit:** Flow's **NB3 daily usage limit** ("You've reached your
  usage limit. Please try again later … not charged") after about 130 NB3
  prompts that day (round 3 + this set). The anti-automation check did NOT
  fire at 1 prompt per ~45 s. **Nano Banana Pro is still free but only
  768x1376** (no 2k option), so don't use it for this account; wait for
  NB3 to reset. **Nano Banana 2.1 also still works when NB3 is limited**
  (separate quota, as on 2026-12-08), tested on n-15/n-17: good mood, but
  **also only 768x1376** and plainer, more CG detail than NB3's native
  1530x2720. Usable in a pinch (Real-ESRGAN to 1440x2560), but NB3 is the
  quality pick. **User, 2026-12-11: "can't we just use Nano Banana 2.1? I
  don't think it's that much worse"** → when NB3 is limited, use 2.1 and
  run `architecture/sr_image.py` on the folder (x4 Real-ESRGAN, area down
  to 2720 tall; keeps the 768 original as NAME.768.jpg, git-ignored).
  2.1 had no limit for 60 prompts in a row that night. Failed tiles: their own "delete_forever" button removes
  them; finished tiles: More options → Move to trash.
- To do next run: n-15 … n-24, n-04 (v2 lighting), n-06-tricycles,
  n-07-curtains.

## Round 4 + second Google account (2026-12-11 evening)

- **Second Flow account (user's idea, 2026-12-11):** when the Ultra
  account's NB3 hit its daily limit, the user's other Google account
  (Chrome **/u/0**) still had NB3 2k free. Project there: "the.same.street".
  The style reference is uploaded as `u-style.jpg` (ingredient option name
  "u-style.jpg Image"); the file is in the repo at `brand/u-style.jpg`.
  Upload method: Add media menu → `upload getByRole('menuitem', { name:
  /Upload/ }) <absolute WSL path>` (browsermcp sets the file chooser).
  **That account's own NB3 limit came after only ~37 prompts** (vs ~125 on
  the Ultra account), so it's a top-up, not a replacement.
- Done there: nightmare n-15…n-24, n-04 v2, n-06 tricycles, n-07 curtains
  (nightmare set complete: 24 scenes x2 = 48 images), and round 4
  (`explore/2026-12-12-round4/`, prompts.json has 83): impossible homes
  04-11, balloon day 1-4, lantern night 1-4, christmas delivery 1-4,
  autumn 01-05. **Still to make (next NB3 run):** autumn 06-11, after the
  rain, sakura, golden hour, bloom (11 each), first snow 1-4, rainy night 1-4.
- Download trick used: after each batch of 5 prompts download tiles 2-11
  (the newest prompt may still be rendering; it's picked up next batch).
- **Coverage plan for the open slots (Dec 17 18:00 → Dec 24 12:00):**
  noon animated x7 = balloon day, lantern night, christmas delivery
  (Dec 24 noon), nightmare x2, impossible homes, first snow or rainy night;
  6 pm beat-cuts x7 = nightmare, autumn, after the rain, sakura, golden
  hour, bloom, + one more. Beat-cut images wait for tomorrow's NB3 run.
