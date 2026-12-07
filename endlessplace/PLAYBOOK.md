# The Endless Place playbook (@the.endless.place)

How a Reel is made, what the user approved, and what goes wrong. **Update
this file whenever something is learned or decided** (the user asked for it,
2026-12-06). Account setup, references and sound research:
`docs/dreamcore-account.md`. Flow how-to and gotchas: `docs/google-flow.md`.

## Status (update every session)

As of **2026-12-07 evening**:
- **01** posted Dec 7 on Instagram, Facebook and TikTok (main sound).
- **02** (winter cylinder world, heavens sound) queued for **Dec 8 15:00**:
  Instagram/Facebook by the workflow (`post.json` "not_before"), TikTok
  scheduled in TikTok Studio for the same time.
- **03** (golden rock vortex, main sound) queued for **Dec 9 15:00**, same way.
- After 03 the queue is empty: Reel 04 must be in `reels/04/` (and on TikTok)
  before Dec 10 15:00. Sounds alternate automatically (odd main, even heavens).
- Flow: project "Content Studio" → collection "The Endless Place". Credits
  about 621 after Reels 02–03 (48 each).
- Chrome's TikTok login on the WSL PC: the.endless.place. This account has
  "allow saving for scheduled posting" and automatic content checks on.
- Caption still `lost somewhere vast #dreamcore #liminalspace #weirdcore
  #surreal`; dreamcode_films uses short titles + 💭☁️ (see
  docs/dreamcore-account.md research): a possible change to discuss.
- Lesson (Reel 03): Omni barely rotates the camera on "looking up" shots
  (Reels 02 and 03). For that shot, add the motion in ffmpeg instead
  (slow zoom into the vortex with zoompan on a 4x upscale; keep the Flow
  original as clipN-raw.mp4). Free and predictable.
- Lesson: match Flow downloads by their exact name pattern (`*_2K.jpg`,
  `*_1080p.mp4`), never "newest file in Downloads" (it once grabbed one of
  the user's own photos).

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
