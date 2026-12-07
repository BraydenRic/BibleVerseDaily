# The Endless Place playbook (@the.endless.place)

How a Reel is made, what the user approved, and what goes wrong. **Update
this file whenever something is learned or decided** (the user asked for it,
2026-12-06). Account setup, references and sound research:
`docs/dreamcore-account.md`. Flow how-to and gotchas: `docs/google-flow.md`.

## Status (update every session)

As of **2026-12-07**: Reel 01 posted (Instagram https://www.instagram.com/reel/DgqCQSbK9Ft/,
Facebook https://www.facebook.com/reel/1186532523888955/), audio shows as
"Original audio · the.endless.place", not muted. The daily scheduler is **on**
(`account.json` → `"enabled": true`, one Reel a day at 15:00 Pacific, workflow
`reels.yml`). **The queue is empty:** every new Reel goes in `reels/NN/` as
`reel-main.mp4` (or a `post.json` naming the file) and posts at the next 15:00.
Caption (approved 2026-12-07): `lost somewhere vast #dreamcore #liminalspace
#weirdcore #surreal`; a folder's `caption.txt` overrides it. Posting how-to:
`reelpost/README.md`. TikTok: Reel 01 posted through TikTok Studio
(https://www.tiktok.com/@the.endless.place/video/7716628680310541582), both
checks "No issues found"; next Reels get scheduled there for the same 15:00
slot (`python -m reelpost endlessplace tiktok <reel> <YYYY-MM-DDTHH>`).
Chrome's TikTok login on the WSL PC is the.endless.place (2026-12-07).

## Approved (2026-12-06, test Reel 1)

The user: "reel-heavens is absolutely perfect", "reel-main is also
perfectly timed", "the video itself … pretty damn good". So this is the method.

- **Format:** 4 clips of one world from 4 angles, cut on the beat, no text,
  the red-raincoat wanderer in every shot, about 14 seconds, loops.
- **Sounds (switch between them):** `main` (anotherworldcore, 14.5 s, cut every
  3.62 s) and `heavens` (heavens__artcore, 13.6 s, cut every 3.40 s). Cut
  times and gains in `sounds.json`; **don't change those numbers**. The
  sped-up allcore.ai sound was dropped (its timing was "completely off").

## Making one Reel (credits: images 0, video 4 × 12 = 48)

1. **Master image** in Flow (Image mode, Nano Banana 2.1, 9:16, x4, "0
   credits"): an impossible enclosed world (no open sky) with "a small lone
   wanderer in a faded red hooded raincoat with a small brown backpack …
   seen from behind, tiny against the immense scale". Pick the best of 4
   and download it at 2K. **Review it up close** (crop around the wanderer):
   hood and backpack clean, no text, no extra people, no glitches.
2. **3 more angles of the same place** (free; see google-flow.md "Making
   several angles"). Aim for 4 clearly different views, e.g. ground wide,
   high ledge looking down, worm's-eye looking up, side view / walking in
   profile. Reject an "angle" that only moves the wanderer while the
   background keeps the master's composition: it reads as a zoom.
3. **Only when all 4 images are final, make the videos, one at a time**
   (user's rule): Video mode, **Frames** with the angle image as Start,
   Omni 1.2 Flash, 9:16, 720p, **4 s** (12 credits; the sections are under 4 s),
   **x1**. Check the prompt bar says "Video · 720p · 4s … x1" and the settings
   menu shows the credit cost before pressing Enter. Check each clip before
   writing the next prompt.
4. **Download each clip at "1080p Upscaled"** (free). It shows "Upscaling"
   for about a minute, then the file `<title>_<id>_1080p.mp4` lands in
   Downloads. A file without `_1080p` is the 720p original; delete it.
5. **Check each clip**: frames at 0/1.2/2.4/3.6 s side by side, plus a crop on
   the wanderer. Look for warped or melting architecture, the wanderer
   vanishing, and motion that's too fast.
6. Put the clips in `endlessplace/reels/NN/clip1.mp4 … clip4.mp4` and run
   `python -m endlessplace.build endlessplace/reels/NN --sound all`. Then
   check the cuts with ffmpeg's scene detection (they should sit within a
   frame of the cut times) and the loudness (about -16.5 LUFS).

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
