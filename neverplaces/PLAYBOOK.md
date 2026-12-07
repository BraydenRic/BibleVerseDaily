# never.places playbook (@never.places)

The multi-theme account: one account, several distinct styles in rotation
(the user's call, 2026-12-07: "a number of different themes, not as specific"
as The Endless Place). Style formulas and the reference research live in
**`docs/style-library.md`**; this file holds the account's own status and
decisions. **Update it whenever something is learned or decided.**

## Decided

- 2026-12-07: name **never.places** (user). Path there the same night:
  dreamt.places → nowhere.visions → Instagram sign-up refused nowhere.visions
  → never.places. No "AI" in the name: Instagram's
  AI label and TikTok's AI-content switch disclose it.
- TikTok AI-content label on for every upload (the user's rule since
  2026-12-07 for The Endless Place, applied here from the start).
- Songs get built into the video file when the API can't attach them.

## Status

- 2026-12-07: Instagram sign-up refused **nowhere.visions** (`nowherevisions`
  exists); the user picked **never.places** (free on Instagram and TikTok).

As of **2026-12-07**:
- Repo folder and `account.json` made (`"enabled": false`).
- Flow collection **never.places** (renamed from nowhere.visions) in project "Content Studio":
  `flow.google.com/project/78ab8750-7753-484e-8293-fd36499876c7/collection/daf2bfd9-ded1-45ea-aa71-b73fb96a4364`.
- **Facebook Page "Never Places"**, facebook.com/never.places: created by
  Claude 2026-12-07 from the user's Facebook (first as "Nowhere Visions",
  renamed the same night; the name change asked for the user's password and
  was approved at once; the name is now locked for 60 days). Category
  Digital creator, Page type Creator, bio "places that don't exist". Friend
  invites skipped; marketing emails and "Page notifications on your profile"
  off. Profile picture set; no cover photo yet.
- **Instagram @never.places** (Accounts Center id 17841454861140627):
  created by the user in the phone app 2026-12-07, under the Meta account
  with no email or password of its own, and switched to Creator. Name
  "never places" and profile picture set by Claude from **Accounts Center on
  the web** (accountscenter.facebook.com → the profile count → never.places
  → Name / Profile picture), which edits any account in it without logging
  in as it. Bio isn't there (phone app).
  - Every website route to *log in as* it failed (2026-12-07): the account
    switcher and the Page's "Connect Instagram" window end at a username +
    password form (that window's "Switch accounts" also **logged Chrome out
    of Instagram**); the logged-out login page lists all Meta-account
    profiles and sends an "approve" notification to the iPhone, but
    Instagram then said **"we prevented a login"** (new account, new
    device). Meta Business Suite's "Add Instagram account" also asks for an
    Instagram login (and would put it in another account's portfolio). Don't
    retry web logins on a brand-new account; linking the Page and the bio
    go through the phone app.
- **TikTok @never.places** ("never places"): created by the user in the app
  2026-12-07. **Chrome's TikTok is now never.places** (the user logged in);
  log the.endless.place back in before scheduling its TikToks. Profile
  picture and bio "places that don't exist" set by Claude from the website
  (Edit profile → photo crop → Apply → Save; verified after reload).
- Bio "places that don't exist" and the Page link were done by the user in
  the Instagram app (Edit profile → Profile information → Page → Connect or
  create → Never Places), 2026-12-07.
- **Posting access connected 2026-12-07:** Graph API Explorer → Generate
  Access Token → Edit settings, Never Places + never.places added with every
  other Page/Instagram account left ticked. Page 1458745063992390 →
  @never.places 17841454861140627. `connect` made a Page token that never
  expires; `push-secrets` set NEVERPLACES_IG_USER_ID / _FB_PAGE_ID /
  _FB_PAGE_TOKEN. Soft Spots' check run passed afterwards (access intact),
  and the.endless.place's token still reads its account.

### Where we stopped (2026-12-07, late; the user continues on the other PC)

- Styles: the user likes **S1 Sideways, S2 Rain POV, S3 Impossible object,
  S4 One color**, and the **S5 walker** in its wide version; **S6 dropped**.
  Details, prompts and feedback per style: `docs/style-library.md`.
- Sideways intro card: `neverplaces/intro.py` v4 (smooth rewrite) needs a full
  render and the user's OK. Sideways scenes rotate **clockwise**
  (`transpose=1`) to match the counterclockwise phone turn.
- Walker: v2 wide worlds approved in principle; make every world extremely
  unique; decide how to animate (test plan in the style library).
- Song: `neverplaces/sounds/shader.m4a` (walker). Sideways and the others
  still need songs (build into the file, per the 2026-12-07 decision).
- Flow collection never.places holds every sample (style samples S1–S6,
  walker v1 "walker-ref", walker v2 "walker-wide-ref" + 5 worlds × 4,
  sideways 16:9 landscapes). Previews were local only; rebuild with
  `neverplaces/tools/` after downloading images.
- Chrome state left behind: **TikTok = never.places** (log the.endless.place
  back in for its Dec 17 scheduling), **Instagram web logged out**,
  Facebook on the personal profile (not a Page).
- Credits: about 285; nothing animated for never.places yet.
- **Next:** finish the intro and the first style, make Reel 01, post it by
  hand, then `"enabled": true`.
- **Profile picture (user's pick, 2026-12-07):** the floating island with a
  glowing blossom tree in front of a crescent moon (Flow, collection
  never.places, "Floating island with glowing tree", 1:1, 2K).
  `neverplaces/brand/profile.jpg` (1080) from `profile-2k.jpg`. Chosen over
  the galaxy door because it reads better at icon size (circle previews at
  150/77/32 px). Set on the Facebook Page 2026-12-07; Instagram and TikTok
  once they exist. The door image may become the Facebook cover (needs a
  wide version).
- To decide: which 3–4 styles to start with (`docs/style-library.md`, S1–S6),
  the song per style, the post time (17:00 Pacific proposed).
- Credits: about 285 Flow credits left; daily posting here needs the
  bigger Google plan.
