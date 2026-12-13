# 88chimes (@88chimes): satisfying 3D made in Blender

Started 2026-12-12. Name picked by the user ("88" = the keys on a piano) after
five rounds of checks (`docs/growth-plan.md` → Idea 16). **Multi-template, like
never.places** (user: "a bunch of different templates for clean Blender
satisfying videos … explore different genres and themes"). Template 1 = the
marble music Reels, exact recipe in `marble/README.md` → "NEW SONG: the exact
recipe". Other Blender formats come later (user: "keep that in mind").

## Setup

- **2026-12-12: Instagram @88chimes** made by the user in the phone app and
  switched to a professional account by the user. Accounts Center id
  17841473121529216 (it sits in the user's Meta account with the others).
- **2026-12-12: Facebook Page "88 Chimes"**, facebook.com/88chimes, made by
  Claude from the user's Facebook (/pages/create, the personal profile was
  active): category Digital creator, Page type Creator, bio
  `oddly satisfying 3D 🎐`, handle 88chimes, picture `brand/profile.jpg`.
  Friend invites skipped; marketing emails and Page notifications off. The
  browser tool's `upload` takes a WSL path (a Windows path fails with ENOENT).
  Afterwards Facebook was acting as the new Page: Accounts Center redirects to
  "Switching accounts" → Continue (back to the personal profile).
- **2026-12-12: Instagram name `88 chimes` + profile picture** set by Claude
  in Accounts Center on the web (account_overview → 88chimes → Name / Profile
  picture → Upload new photo → Save). Verified on the live profile.
- Profile picture `brand/profile.jpg`: the glass candy-red marble, from the
  approved Snowman course (`marble/snowman-inst3/course_photo.blend`, frame
  1323 = video frame 1250) re-rendered as a still at 400% with a border crop
  (x 400-780, y 1065-1445 of 1440x2560), 256 samples, **motion blur off** (the
  video's shutter smeared the ribbon), 1520² → 1080². Master
  `brand/profile_1520.png`.
- **Still to do:** bio + linking the Page on Instagram (needs Chrome's
  Instagram logged in as 88chimes, or the phone app), posting access (Graph
  API Explorer → Edit settings → tick 88 Chimes + 88chimes, then
  `88chimes/.env`, `connect`, `push-secrets` with prefix `CHIMES88_`: env
  names can't start with a digit), TikTok @88chimes (user makes it in the app).

## Posting defaults

- Clean video, no burned-in text; hook in the caption ("guess the song").
- First Reel: `marble/snowman-inst3/snowman_final_plain.mp4` (approved
  2026-12-12), cover = frame 780 (`marble/snowman-inst3/snowman_cover.jpg`).
