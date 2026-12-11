# The Same Street playbook (@the.same.street)

The uniform-dreamcore account (idea 15 in `docs/growth-plan.md`). **Update
this file whenever something is learned or decided**, with dates.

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
  fit by `architecture/build_tour.py`; **download every clip as 1080p
  Upscaled** (`docs/google-flow.md`).
- Song: **its own song, still to pick** (2026-12-11 advice: don't reuse The
  Endless Place's "main", so the two accounts don't look like one group).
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
- **TikTok @the.same.street**: being made by the user in the app; nickname
  "the same street".
- Profile everywhere: name `the same street`, bio `nothing ever changes
  here`, picture `brand/profile.jpg` (the endless street with the giant
  tree line, 1080×1080 from the 1080p frame of never.places 12's first clip).
- Still to do: Instagram bio and the Page
  link (Edit profile → Profile information → Page) in the phone app; then
  `samestreet/.env` (copy `FB_USER_TOKEN` from another account's `.env`),
  `python -m reelpost samestreet connect`, `push-secrets`, three secret lines
  in `.github/workflows/reels.yml` (`reelpost/README.md` → "Adding the next
  account"). `account.json` stays `"enabled": false` until the first post is
  checked.
