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
