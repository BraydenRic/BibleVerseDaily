# The Endless Place playbook (@the.endless.place)

How a Reel is made, what the user approved, and what goes wrong. **Update
this file whenever something is learned or decided** (the user asked for it,
2026-12-06). Account setup, references and sound research:
`docs/dreamcore-account.md`. Flow how-to and gotchas: `docs/google-flow.md`.

## Status (update every session)

**2026-12-15 night — Upgraded to 2×/day (`12:30, 18:30 PT`):** Per user direction to move every
account to at least 2 posts/day, `endlessplace/account.json` now schedules `12:30` and `18:30`
Pacific (staggered 30 min from `@the.same.street`), and the 7 remaining queued Reels (`10–16`) were
rescheduled to `Dec 16 12:30` through **`Dec 19 12:30 PT`**. Next empty IG/FB slot: **Dec 19 18:30 PT**.
*(TikTok remains scheduled 1×/day in TikTok Studio through Dec 22 as set on Dec 10.)*

**2026-12-10 afternoon:** Reels **13-16** ("I've been here before":
13 Summer '07, 14 After school, 15 Grandma's house, 16 Night drive)
approved and scheduled **Dec 19-22 12:00** on Instagram/Facebook (post.json)
and TikTok (AI label on, checks clear, each confirmed once in the content
list; the list can lag a few seconds after Schedule, so reload before
retrying). **The Endless Place is now queued through Dec 22 (the Soft Spots
end date). Next empty day: Dec 23.**

**2026-12-10 update:** Reels **11 "Dreamwalk" and 12 "Let go"** (new
"POV dreams" style: first-person, red raincoat, pastel floating worlds;
`docs/style-library.md`) approved and scheduled **Dec 17 and Dec 18 12:00**
on Instagram/Facebook (post.json) and TikTok (AI label on, both checks
clear, each confirmed once in the content list). **Next empty day: Dec 19**
(now filled through Dec 22, see above). Look research for the next ones:
`docs/dreamcore-account.md` (dreamcode_films study) and the saved styles
"Drift" and "POV dreams". **Chrome's TikTok is now on the.endless.place**
(switch: TikTok has no account switcher on the web, only Log out; log out,
then tiktok.com/login → "Continue with Google" → pick the user's personal
Google account in the popup; the popup ignores simulated mouse clicks, so
click the account row with `eval` on `[data-identifier=…]`). never.places
TikTok has to be logged back in the same way for its next scheduling (done
2026-12-10: Chrome's TikTok is never.places again; `tiktok.com/logout` logs
out directly).

As of **2026-12-07 late night**:
- **01** posted Dec 7 (Instagram, Facebook, TikTok).
- **02** posted Dec 8 (Instagram/Facebook late, 17:39, by a manual run:
  GitHub skipped the scheduled runs; TikTok on time).
- **Instagram/Facebook moved to noon Pacific from Dec 9** (user, 2026-12-08);
  TikTok stays at 15:00 as scheduled in Studio.
- **03-10** queued one a day, **Dec 9-16**, on all three:
  Instagram/Facebook by the workflow (each folder's `post.json` "not_before"),
  TikTok scheduled in TikTok Studio. Sounds alternate (odd main, even heavens).
  09-10 are the @lawsonthing-style eerie megacities (wall city, mirror city).
- **Next empty day: Dec 17** (noon on Instagram/Facebook).
- **To do: tidy Flow** (user, 2026-12-07): one collection per *account*, kept
  clean. Keep the image items listed in `endlessplace/flow-keepers.json` and
  all videos; trash the rest. Plan: favorite the keepers (open each by its
  edit URL → Favorite), filter Images + not favorite, trash. Flow has no
  checkbox multi-select on tiles (only Favorite / Reuse prompt / More
  options); check the view settings' "Batch" mode for bulk actions first.
- TikTok AI label: user chose (a), Reels 02-10 stay scheduled unlabelled;
  label on from Reel 11.
- Flow credits about 285 (Reels 09-10 used 96).
- TikTok: the music check switch came up **off** on one of five uploads;
  a real click on `[data-e2e=copyright_container] .Switch__thumb` turns it
  on (a script click doesn't). TikTok Studio also has an **"AI-generated
  content" label switch** (`aigc_container`). **User's call 2026-12-07: turn
  it on for every upload from now on** (safer). Reels 01-10 went out / were
  scheduled without it; TikTok only offers "Delete" on a scheduled post (no
  edit), so changing those means delete + re-upload (uses content checks,
  ~17 a day).
- Downloads: Chrome blocked Flow's downloads after many in a row until the
  user allowed "download multiple files" for flow.google.com (once per PC).
  Flow's 1080p upscale runs **one job at a time** ("Refrain from starting
  multiple upscaling jobs"); leaving the page early drops queued ones. Stay
  on the clip page ~65 s per clip and confirm the "Upscaling your video"
  notice appeared.

## Making several Reels at once (Reels 04-08, 2026-12-07)

Images and videos both render in parallel in Flow, so batch everything:
1. **Masters:** type each world's prompt and press Enter without waiting;
   five x4 prompts render together in about a minute. Review all at 2K
   (sheet + crops around the wanderer), fix with free edits, then save each
   to `reels/NN/angle1-master.jpg`.
2. **Angles:** fire all 15 angle prompts back to back (text only, each one
   re-describing its world in full; references keep copying the master).
   Grid order is newest first, but Flow **virtualizes the grid**: tile
   indexes only hold when scrolled to the top. Pick by index from the top,
   `scrollIntoView` before clicking.
3. **Download picks** one by one at 2K and move each by its Flow name
   pattern (`ls -tr *_2K.jpg`) right after a batch of 3.
4. **Videos:** set Video · Frames · x1 · 4 s (check "12 credits"; 4 s because
   this account's sections are 3.4–3.6 s long; Flow goes down to 3 s, so
   always pick the shortest length that covers the section, see
   `docs/google-flow.md`), then per
   clip: Start → `upload getByRole('button', { name: 'Upload media' }) <file>`
   (the file input only exists after that button is clicked; targeting
   `input[type=file]` fails) → click the asset **twice** → guard (one start
   frame, bar says "Video · 720p · 4s", x1) → type prompt → Enter. The
   start slot empties itself after Enter, so the next clip can follow at
   once. 20 clips queued in about 15 minutes and rendered alongside.
   Upload copies with unique names (`r04-a1.jpg`), since every Reel has an
   `angle1-master.jpg`.
5. Prompts used are saved per Reel in `reels/NN/prompts.json`.

What went wrong / what to watch:
- "Flow is experiencing high demand" can fail a whole x4 image prompt (no
  charge). The tile's Retry button reran it as **one** image.
- A first prompt can silently not start; check a new tile appears.
- Close-up checks found: a visible face in profile (fix: edit "pull the hood
  forward so the face is completely hidden"), a too-big wanderer (edit: "a
  third of their current size"), a tree that read as normal-size (reprompt:
  "trunk fills the entire width of the frame like a wall of bark miles wide;
  a normal-size pine forest around its base looks like moss").
- Editing a finished **video** in Flow costs credits like a new clip
  (12 for 4 s, checked 2026-12-07). Free fixes: ffmpeg (trim, zoom, speed).

## Reel 02 (2026-12-07): winter "inside a cylinder" world

User: "really sick". Files in `reels/02/` (angle1-master, angle2-ledge,
angle3-up, angle4-walk .jpg; clip1-4.mp4; reel-main.mp4, reel-heavens.mp4).
Flow project **Content Studio**, collection **The Endless Place** (made
2026-12-07; the old "Testing" project is scratch).
- **Master:** "looking along the inside of an immense hollow cylinder world
  … the frozen lake bends smoothly upward without any seam … keeps curving
  overhead … One continuous landscape, not a mirror reflection." The first
  wording ("curves upward in a 180-degree loop") gave flipped mirror copies.
  The kept image had a cloud bank in the middle (reads as sky); a free edit
  on its page ("keep everything exactly the same … only replace the clouds
  with more distant upside-down landscape") fixed it.
- **Ledge:** an edit on the master page kept the master's view (reject); the
  master as an uploaded reference + "use the reference only for style … New
  composition: steep high-angle view from the top of a snowy cliff …" worked.
- **Looking up:** with the reference attached all 4 copied the master
  (reject); **text only** with the world described worked.
- **Walk:** text only. Then an edit made the wanderer a third the size and
  hid the face under the hood (consistency with Reel 01: small, faceless).
- **Up close every time:** the looking-up image's backpack had a round
  Fjällräven-like logo; an edit made it a plain canvas backpack. Prompts
  now say "plain brown canvas backpack, no logo".
- **Upload approved images as start frames/references.** A Flow item shows
  its newest edit, so picking it from the asset list can attach a rejected
  version. Upload the exact approved file (`upload` on "Upload media").
- **Video settings carry over from image mode:** the video menu showed x4
  and 8 s = **96 credits** before generating; set Frames, x1, 4 s (Length
  slider + arrow keys) until it says 12 credits.
- Clips: push-in (clip 1) and orbit (clip 2, a pine sweeps across the
  foreground for ~1 s) came out strong; the looking-up spin (clip 3) was
  much subtler than asked (mostly falling snow); tracking walk (clip 4) good.
  Cuts within 1 frame, -16.5 LUFS. Total 48 credits (717 -> 669).
- ffmpeg on the WSL PC: `pip install imageio-ffmpeg` and symlink its binary
  to `~/.local/bin/ffmpeg` (no sudo needed).

## Next Reels: direction (user, 2026-12-07)

Go **even larger**: worlds that make the viewer feel tiny, like
@dreamcode_films ("gigantic, scary but calming"). Push the scale contrast:
colossal structures or landscapes filling the frame, the wanderer a speck.

## Video prompts that worked (Omni 1.2 Flash, start frame)

Always end with: "The concrete architecture stays completely rigid with no
bending or warping. Calm, dreamy, unhurried. No text, no watermarks."
- **Ground wide:** "Locked-off static camera … A gentle steady breeze sweeps
  across the foreground meadow, making the tall grass and ferns in the bottom
  third sway and ripple in slow visible waves. The wanderer slowly starts
  walking forward …" (Omni added a slow smooth push-in; the wanderer mostly
  sways in place.)
- **High ledge:** "Very slow, smooth camera orbit: … the camera gently arcs
  to the right around the hall while keeping its view on the small wanderer …
  pillars slowly shift past each other in parallax." Best shot.
- **Looking up:** "keeps looking up at the colossal arches and gently rotates
  clockwise around its own axis …" A slow dizzying spin.
- **Walking in profile:** "Slow, smooth sideways tracking shot: the camera
  glides gently to the right, keeping pace with the wanderer as they walk
  slowly from left to right …"

## Pitfalls to check every time

- **Flow mode/length/count stick between prompts.** Video mode left on made
  a "profile picture" prompt cost 60 credits. x4 is the default for video
  too (60 credits). Check the bar before every Enter.
- **A reference image pulls the composition**: angle prompts often come
  back as the same view. Use the edit box, "use the reference only for style",
  or text only.
- **Downloads**: tile order shifts, so the wrong file or a duplicate "(1)" can
  arrive. Edits add versions to a history strip; select the new one first.
- **Ask for motion first in the prompt** (grass, vines) or Omni only moves
  the clouds. "Drift"/"glide" can mean sideways floating.
- **Tracking shots can outrun the subject** (clip 4 lost the wanderer in its
  last second). It's fine when the section cuts before then; check it.
- **Profile-picture lesson:** a tiny subject looks "low quality" at icon size.
- **Timing:** cut where the deep bass hits (that's what "main" and "heavens"
  use). Cutting on the loudest full-range onsets put the sped-up version off.

## Reels 13-16 brief (2026-12-10): "I've been here before"

User: "make the next endless reels for dec 19-22 … start with unique images
first and follow the style of these other people … the unreal nostalgic
feeling is huge, we want people to be like I've seen this in a dream or I've
been there before" (dreamcode_films' comments: "Maybe… I've been here
before", "dreams in 2012", "I feel something but I can't explain").
- **Subject:** places everyone remembers from childhood, made impossibly
  vast, empty and quiet: the place is familiar, the scale and the clouds are
  not.
- **Look:** cinematic film still, soft focus, haze, warm faded colours like
  an old photo from ~2006, fine grain, washed-out highlights, not HDR; giant
  soft cumulus clouds; the tiny red-raincoat wanderer (our signature) small
  in each shot; no people otherwise.
- **One memory theme per Reel, 4 places:** 13 "Summer '07" (backyard pool,
  sprinkler lawn, water slide, playground) · 14 "After school" (hallway,
  classroom, bus stop, our street) · 15 "Grandma's house" (living room with
  the old TV, porch, attic, kitchen) · 16 "Night drive" (back-seat window,
  empty mall, carnival, motel pool).
- New look → images first, shown to the user before any video.
- **Images (2026-12-10, Nano Banana 3, x2):** the first try ("cinematic film
  still" + floating playground island, spiral water slide) read as clean AI
  fantasy. What gave the "I've been here before" feeling: **"Photo taken on
  a cheap disposable film camera in 2007, vertical 9:16, eye level, soft
  focus, faded warm colours, slightly overexposed, light leak at the edge,
  fine grain, low contrast, real and imperfect, not cinematic, not HDR."**
  + a real, lived-in place with concrete details (wood chips, chain-link
  fence, garden hose, lockers, floral sofa, CRT TV, magnets on the fridge)
  + **"The one impossible thing: …"** (the pool runs on into the sea, a
  cloud rests on the lawn like a mountain, the hallway never ends with a
  cloud inside, the classroom floor is still water with little clouds, the
  window shows only clouds, the sea comes up to the kitchen door, clouds
  drift inside the empty mall, a city floats past the car window, the ferris
  wheel is so colossal it fills the sky) + the red-raincoat figure + "Quiet,
  empty, like a half-remembered [summer], like I have been here before".
  For a giant object, say "ten times taller than a skyscraper, so huge that
  only its lower curve is visible" or it comes out normal size.
  Flow silently skipped 3 of ~20 prompts: check the newest tile's label
  after each submit and re-run the missing ones.
  Picks: `reels/13-16/shot1-4-*.jpg`.
- **v2 (user: "why are there clouds indoors and the edges have a faint
  tint, make it better"):** the tint was my own "light leak at the edge"
  wording: replaced by **"Even colour across the whole frame: no light leak,
  no vignette, no colour cast at the edges."** Indoor clouds looked silly:
  new impossible things (hallway ends in a sunlit meadow, classroom's back
  wall open to the sea, attic window shows the Milky Way in daytime, mall
  escalator rising through the skylight into the stars, porch with a river
  of fireflies instead of another moon). Flow skipped 5 of 22 prompts again;
  a tile check right after submit can read the *previous* pending tile, so
  count the finished tiles per subject instead.
- **"Endless suburbia" set (user: "different ones with that nostalgic
  feeling … all the houses next to each other, the dystopian feel"):**
  identical houses to the horizon, a cul-de-sac amphitheatre rising into
  clouds, a street walled in by stacked houses, lawns floating above clouds,
  a fogged night street of identical lit windows, a flooded suburb.
  `endlessplace/explore/2026-12-10-endless-suburbia/`. Prompt tail: "Quiet,
  eerie, dystopian and nostalgic at the same time, like a half-remembered
  dream of where I grew up."
- **"Uniform dreamcore" (2026-12-10, user by voice):** the viral look is
  "gigantic trees in a straight line … completely uniform … the same houses
  just different colours in a line … all one green colour for the grass …
  that weird nostalgic feeling" (@arcade_ai1 style). Why we missed it: we
  kept prompting for real film photos, imperfection, haze and moody drama
  (plus the red raincoat); their weirdness is **impossible order and
  cleanliness**, not scale. Header used: "Uncanny dreamcore landscape …
  Everything is too perfect, too clean and too uniform … perfectly smooth
  flat lawns of one single bright green with no texture variation, a vivid
  deep blue sky with a few round white clouds, crisp even daylight … very
  slightly stylised like a pristine 3D render or a miniature model, sharp
  and clean, no grain, no haze, no people, no text." 10 subjects × 2 on
  Nano Banana Pro (NB3 still at its daily limit). Best of each kept in
  `explore/2026-12-10-uniform-dreamcore/` (prompts.json there). Shown to
  the user. **User verdict (2026-12-10): "yes, this is what I was looking
  for this entire time."** Ratings (sheet order): 01 tree line liked;
  02 pastel row decent, could be better; 03 broccoli giants bad; 04 cypress
  spiral bad; 05 pool grid "decent, pretty bad"; 06 hedge wall not bad;
  07 house terraces not bad; **08 street under giant trees good; 09 round
  pond good**; 10 cloud pillars not rated. Song for it: **The Endless
  Place's song ("main")**. The user wants **a new account just for this
  style** (see `docs/growth-plan.md` idea 15); keep it in mind, not started.
  **Consistency (user, 2026-12-10, on the never.places 12/14/16 set):**
  keep every image like the street under giant trees: smooth dreamcore but
  "a tiny bit of texture" in trees and grass; the flat toy-like ones (plain
  white houses on a bare road, blue-roof terraces) "look like a different
  theme". Fix that worked: rename the best image (`u-style`) and attach it
  as an ingredient with "Use the reference image ONLY for its visual style
  … Do NOT copy its composition: completely new camera position, no road in
  the middle of the frame." Without that last line the reference copied
  its street layout into every new image.
  **Video (never.places 12/14/16, 2026-12-10):** user: "make the clips,
  minimize credit cost, and put the Endless Place song on". Song "main"
  (cuts 3.622/7.245/10.879, end 14.5, 4 shots). To save credits the clips
  are **3 s (9 credits) instead of 4 s**, slowed x1.25 with motion
  interpolation to fill the 3.6 s slots (`architecture/build_tour.py` does
  it automatically when a clip is shorter than its slot): 12 clips = 108
  credits instead of 144. Prompt: locked-off camera; clouds drift, trees
  sway very gently, pond ripples; "the houses, roads and the round shapes of
  the trees do not change". Drift ≤ 1 px. **Fault:** minterpolate inside
  the main filter graph dropped ~2 frames per clip, so later cuts landed
  0.1–0.25 s early (427 instead of 435 frames); fix = render each slowed
  clip to its own file with an exact frame count first.
  **User, 2026-12-10: "these type of reels could benefit from full
  animation … the whole thing should be animated, everything that should
  be."** The still camera is the **house-tour** rule only; uniform
  dreamcore gets **one slow camera move per shot** (dolly down the street,
  sideways track along the houses, orbit around the giant tree, drone glide
  over the grid, push-in to the pond / bench, track along the hedge) **plus
  everything that would move** (clouds, trees, water; the lone door swings
  open with light pouring out). Prompt tail: "Everything else that would
  move in a real place moves gently and naturally. The houses, roads,
  hedges and trees keep their exact shapes: no morphing, no warping, nothing
  appears or disappears." Remade 12 clips at 3 s (108 credits); the slowed
  camera moves (x1.25, minterpolate) stay smooth. Still versions kept
  locally in `still-v1/` (not committed).
  **(Superseded 2026-12-11: download the 720p Original and let
  Real-ESRGAN upscale it, see `docs/google-flow.md`.)** Earlier rule:
  **always download clips as 1080p Upscaled (user, 2026-12-10: "they just
  seem like a little low definition … other people's reels look like
  4K").** The first build used the 720p originals blown up to 1080×1920,
  and it showed. The 1080p upscale is free and worked **12/12** this way:
  open one clip's page, Download media → **1080p Upscaled**, stay on that
  page **45 s**, then `back` to the project and do the next (one job at a
  time; tiles are clicked by name, `getByRole('group', { name: '…' })`).
  The file lands as `<Title>_<id>_1080p.mp4`; match it to its slot by first
  and middle frame. Detail measured on the same shot (Laplacian variance at
  1080×1920): **~800 vs ~90** for the 720p version. Old 720p clips kept
  locally in `720p-v2/` (not committed).
  Optional next step, **not approved yet**: RIFE AI slow motion on the GPU
  instead of minterpolate (which softens the made-up in-between frames by
  ~15–20%). `architecture/rife_slowmo.py` + `"interp": "rife"` in
  tour.json; needs `~/rifeenv` (PyTorch, installed on this PC) and the
  RIFE v4.25 weights from a third-party mirror, so ask the user before
  running it.
- **"Dystopian suburbia" v2 (2026-12-10, user: "get the image down of the
  dystopian style stuff"):** shown to the user, not yet approved for
  video. What makes it work: **ordinary, identical tract houses (beige
  siding, grey gabled roofs, garage doors, porch lights) piled up or
  repeated at an impossible scale, seen from an ordinary street**
  (minivan, mailbox, tricycle, green trash bins, basketball hoop) with the
  tiny red-raincoat figure; overcast or dusk light; no other people. Same
  film header as the nostalgic images but "35mm film … muted faded colours
  … not CGI" + the even-colour line, tail "No other people anywhere, no
  cars moving. Quiet, eerie, dystopian and nostalgic at the same time, like
  a half-remembered dream of where I grew up." 15 prompts x2 (Nano Banana
  3), exact text in `explore/2026-12-10-dystopian-suburbia/prompts.json`.
  **Kept 8:** house canyon (houses stacked hundreds of storeys on both
  sides of a street), cliff of houses (a cliff face covered in houses on
  ledges), cul-de-sac sinkhole, house tower, house mountain, fog rooftops,
  mile-high forest wall at night, identical backyards.
  **Faults:** "a tower of houses stacked" came out as a plain apartment
  block: say "ordinary detached houses piled on top of each other like toy
  blocks, slightly crooked and offset, each a complete separate house with
  its own gabled roof … It is not an apartment building." The figure comes
  out too big unless you say "tiny … very small" and where it sits in the
  frame. "Night" scenes look like digital paintings unless you add "real
  night photo on film, grainy, slightly blurry, not a painting." Weak (too
  normal): the empty 20-lane highway, "every house is the same house",
  infinite street (no curvature showed); a giant arch of houses looked
  silly. Downloading tiles at full size: `img.src.replace('=s512-rw','=s0')`
  and keep `?authuser=5` (dropping it gives 2 KB 403 files).
- **Clips (2026-12-10, user OK'd video after the v2 images; "everyone makes
  these with Higgsfield … we should be able to mimic them"):** each clip is
  written like a Higgsfield camera preset: **one** slow camera move (crane
  up, dolly forward, push-in, tilt up, or locked-off) + natural motion in the
  scene (sprinkler arcs, swing, waves, fireflies, CRT flicker, rain on the
  window) + the figure still or barely moving + "Calm, nostalgic, dreamy,
  like an old home video. [Big object] stays solid. No cuts, no text."
  Omni 1.2 Flash, Frames (start = the shot image), 720p, 4 s, x1 = 12
  credits each, 16 clips = 192 credits. Exact prompts: `reels/NN/prompts.json`.
  Build: `python -m endlessplace.build endlessplace/reels/NN --sound all`;
  13 and 15 post `reel-main`, 14 and 16 `reel-heavens`. Checks passed:
  cuts within 0.05 s of the bass, −16.5 LUFS, 1080×1920.
  **Faults:** (1) the 1080p upscale only finishes if you stay on the edit
  page: requesting 4 in a row and navigating away delivered just 1; the
  rest came back as the 720p original (no `_1080p` in the name). Do one
  clip per page and wait ~40 s. (2) 3 clips (water slide, sprinkler, swing)
  returned 720p on every retry, so they were upscaled locally:
  `ffmpeg -i in.mp4 -vf "scale=1080:1920:flags=lanczos,unsharp=5:5:0.5"
  -c:v libx264 -crf 14 -preset slow -an out.mp4`; it looks fine in the Reel.
  (3) Grid tile order ≠ shot order: match each clip to its shot by first
  frame (mean grey diff of a 54×96 thumbnail, right match ~2.5 vs ≥25).
  (4) `cutcheck` on 15 flagged "7.10": that's the attic push-in speeding up
  at the end of clip 2, not a cut; frame diffs confirm cuts at
  3.60/7.23/10.87.
