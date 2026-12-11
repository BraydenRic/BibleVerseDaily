# The Endless Place (@the.endless.place): dreamcore account

How to make a Reel (the approved method and pitfalls): **`endlessplace/PLAYBOOK.md`**.

A fifth account the user is exploring (2026-12-06). Nothing is built yet.
Name, handle, song and text are still open. **Update this file as decisions
are made.**

## The look the user wants

- References on Instagram: **@dreamcode_films** ("gigantic, scary but calming")
  and **@anotherworldcore** (dreamcore scenes with an ambient soundtrack).
- **Impossible scale ("megalophobia"), with no open sky.** What made it click
  in testing:
  - **Enclosed megastructure:** colossal overgrown brutalist concrete pillars
    and beams arching overhead like an endless hangar, clouds trapped inside,
    hanging vines, a sunlit meadow floor. The user's favorite.
  - **Inverted gravity:** the landscape curves up 180° into a wall and
    ceiling, zero sky visible.
  - A **tiny lone figure** (under ~2% of the frame) for scale.
- Dreamy, but a "happy medium": not a raw phone photo, and not so smooth it
  looks like green plastic.
- Also tried: Minecraft End City over a suburb or highway, giant towers on
  empty roads, a bus stop at twilight, and a green crater with a turquoise
  lagoon, a ladder and a cottage.

## Format being tested

- **4 clips from the same "universe"**: one master image, then 3 more angles
  of the same place made with the master as the reference image (top
  walkway looking down, low angle looking up, across the pillars). Each clip
  gets its own camera move: orbit/rotate, slow tilt, slow glide, not all
  push-ins. The edit loops back to the opening shot (split clip 1 and put
  its first half at the end).
- **Motion rules that worked (Omni):** locked or very slow camera; **lead
  the prompt with the foreground motion** ("a noticeable breeze sweeps the
  tall grass in the bottom third…") or Omni animates only the clouds; keep
  the architecture "completely rigid and locked in place"; "drift/glide"
  wording causes sideways floating.

## Sounds and lengths (researched 2026-12-06)

The reference accounts use "Original audio" (sounds uploaded inside the
video). Several are reused widely, so they can be picked from Instagram's
audio pages. Candidates (reel counts and top views as shown then):

| Sound | Audio page | Use |
|---|---|---|
| anotherworldcore "Original audio" (same track as parallelcoreheaven's re-upload) | instagram.com/reels/audio/25755317267452712/ (+ /27780126624953189/) | 6.9K reels, top 20M views; dreamcode_films' go-to (incl. "Escape", 165K likes) |
| allcore.ai "Original audio" | instagram.com/reels/audio/26004664909121439/ | 13K reels, top 3M |
| anotherworldcore, "The christmas visitors" | instagram.com/reels/audio/29590335847267136/ | 38 reels; the post had 540K likes / 8.6M views |
| anotherworldcore, "Not earth" | instagram.com/reels/audio/41112271228371334/ | 169 reels, 2M; 12 s Reel with 161K likes |
| dreamcode_films, "REPTILE" | instagram.com/reels/audio/28611481101806768/ | 15 reels; the post had 693K likes / 16.9M views |

**User's picks (2026-12-06):** #1 anotherworldcore 25755317267452712 is the
main track; #2 allcore.ai 26004664909121439 is the same music sped up, used
for variety. (Instagram groups re-uploads: allcore.ai's sound shares its
stats with anotherworldcore's original 1073217698326959, 13K reels, the
2M-like "Liminal…" post from Aug 2025.)

Measured (files from the Graph API audio node's `download_url`, same as
Soft Spots' song; now in `endlessplace/sounds/main.m4a` and `heavens.m4a`):
- #1: 14.51 s, 132.5 BPM; big hits at 0.012, 3.622, 7.245, 10.879 s, so 4
  sections of 3.62 s (8 beats) that loop exactly.
- #2: 25.41 s; hits every 2.527 s from 1.277 s (8 beats at ~190 BPM); #1
  is about 1.43× slower. Every other hit = 5.05 s sections, so 4 scenes run
  1.277 → 21.493 s, matching 5 s Omni clips.

**Final set (2026-12-06):** main (#1), sped-up (#2) and heavens__artcore
28921949324164369 ("the same but a bit different"); all three with their cut
times in `endlessplace/sounds.json`. Rejected: emptiness "7 weeks & 3 days"
(same track again) and anotherworldcore 27704057925933346 (user didn't
like it).

More candidates from the #dreamcore top posts (2026-12-06):
- "7 weeks & 3 days (liminal)" by emptiness: a **music-library track**, 19K
  reels; top posts 1M and 902K likes. Licensed, so building it into the
  file risks a copyright mute.
- anotherworldcore original 27704057925933346: 1.4K reels, top 8.1M views
  (993K-like post, Jul 2026).
- heavens__artcore original 28921949324164369: 778 reels, top 1.4M.
- "New Look Wii U Mii Maker Lofi Mix (Nostalgia Mix)" by Lordict: library
  track, more nostalgic than mind-bending (glassmeadow_world uses it).

Lengths: @anotherworldcore (1M followers) mostly ~30 s (12–35 s);
@dreamcode_films (72K) 10–17.5 s; parallelcoreheaven 14.6 or 35.7 s;
allcore.ai ~27 s. anotherworldcore credits Dreamina / Leonardo AI;
dreamcode_films is a Higgsfield partner.

## Research sweep: @dreamcode_films (2026-12-07)

72.4K followers, 119 posts, "@higgsfield.ai Creative Partner", sells a Skool
community. 32 Reels loaded, Aug 12 – Dec 3 2026: about 2/week, 3–4/week lately.
Every Reel carries Instagram's **"AI content"** label.

**Two lanes.** (1) Cinematic AI skits with real public figures / conspiracies
(16.9M, 2.5M, 2.4M views) with "Comment 'REPTILE' and I'll send you how I
made this" DM funnels: **not for us** (no real people, nothing to sell).
(2) The dreamcore "💭☁️" series, which is our lane:

| Reel | Views / likes | Length | Sound | Look |
|---|---|---|---|---|
| (untitled) Nov 24 | 7.6M / 863K | 15.8 s | anotherworldcore 25755317267452712 (**our main**) | red-autumn valley curving up into a giant terraced spiral overhead, cloud bank inside, tiny planet/moon, speck of a figure |
| Infinite Dream | 2.6M / 285K | 14.5 s | our main | desert dunes + canyon curling into a colossal rock vortex, small hole of blue sky at its center, huge clouds |
| Dreamscape | 2.3M / 255K | 14.5 s | our main | lush meadow, overgrown cliffs curving into a cavern ceiling, sky window, cloud bank |
| Escape | 1.6M / 166K | 14.5 s | our main | climber on a vertical green wall of a colossal valley, beach and lagoon far below, clouds inside: vertigo |
| Minecraft Jump | 500K / 36K | 17.5 s | allcore.ai sped-up | (Dec 3) |
| Multiplayer dream | 55K | – | parallelcoreheaven re-upload of main | – |

What the hits share:
- **Clouds as the scale ruler**: giant cumulus banks *inside* the world,
  so the figure reads microscopic. A small far-away **window of sky** at the
  center of the vortex is fine (enclosure still reads).
- **Warm, cinematic light**: golden hour, sunbeams, deep shadow; real
  landscapes (autumn forest, desert, green meadow, lagoon) bent impossibly.
- **Figure ~1% of the frame**, often a dark silhouette; one Reel uses a
  climber on a vertical wall for vertigo.
- **~14.5 s, our main sound** on most of the big ones.
- **Captions**: a 1–2 word title + 💭☁️ ("Infinite Dream 💭☁️", "Escape 💭☁️"),
  plus "Made with @higgsfield.ai"; no hashtags on the top ones.
- Comments: "peaceful and scary at the same time", dream jokes ("my dreams
  before the alarm").

Takeaways for us (proposed 2026-12-07): bigger clouds and scale anchors,
warmer light now and then, the wanderer even smaller, vertigo angles, and
short titled captions. Keep the red raincoat: it's our signature.

## Research sweep: @lawsonthing (2026-12-07): eerie giant cities

21.4K followers, 29 posts, all "AI content". Top Reels: **20.8M views / 1.8M
likes** ("Between the walls and sea."), **10.3M** ("Divide."), **3.2M**
("Overlook."), 1M. What they share:
- **One single 8.08 s shot** per Reel (no cuts).
- **Hans Zimmer** soundtrack pieces ("Mountains", "S.T.A.Y.") from the music
  library: we can't build those into our files (copyright), so we keep ours.
- **One-word captions with a full stop.**
- Composition: a small figure (white cloak, often **sitting**) on a grassy
  slope in the lower foreground, overlooking an **impossibly vast, hyper-
  detailed megacity** far below: a colossal ring-shaped wall-city curving
  across the ocean, endless spires to the horizon, clouds below the hill.
- Muted, cool blue-green film-still look; eerie and silent, no sun flare.
- Some show numbers on structures; we avoid all text.

Used for Endless Place Reels 09-10 (2026-12-07): their kind of world, in our
4-clip format, with our wanderer and sounds.

## Prompt formula the user called perfect

- **Mode A (closed loop / inverted gravity):** "Vertical 9:16 [wide-angle /
  GoPro fisheye] shot from [POV]. Instead of a normal horizon, the landscape
  curves upward in an impossible 180-degree loop so [terrain/architecture]
  wraps into a vertical wall and overhead ceiling with zero open sky
  visible. [environment, mist, light, grain]."
- **Mode B (enclosed megastructure hall):** "Vertical 9:16 wide-angle
  photograph from [quiet foreground with a tiny scale anchor]. An endless,
  colossal [structure and material] arches completely overhead like an
  infinite ceiling, enclosing the upper frame with [clouds/mist] trapped
  beneath the beams and only small sky gaps far above. [light, textures,
  subtle grain]."
- Always: no text, no signs, no watermarks.

## Budget

At about 60 credits per 4-clip Reel (Omni 1.2 Flash, 720p, 5 s), 1,000
monthly plus 50 daily credits make roughly 35–40 Reels a month. Images are
free. See `docs/google-flow.md`.

## Account setup (in progress, 2026-12-06)

- Same as Soft Spots: Instagram (Creator account) + a Facebook Page linked to
  it + TikTok, with a Gmail `+alias` of the user's Gmail as the email.
- **Name chosen: `the.endless.place`** (2026-12-06).
- **Accounts Center:** the user's Meta account already holds their other
  accounts, and the user asked to add this one the same way (2026-12-06).
  That link is private, not public. (Personal and account names are kept
  out of this public repo on purpose, 2026-12-07.)
- **Instagram's website can't create an account while logged in:** "Create
  new account" in the Accounts Center add flow bounces back to login, and the
  web account switcher only offers "Log into an Existing Account". Create it
  in the phone app instead (Instagram Help: profile → tap your name at the
  top → Add Instagram account → Create new account → Continue → Allow and
  continue), or log the website out first.
- Names checked 2026-12-06 by opening the profile pages (a page that "isn't
  available" can still be blocked at signup, so the signup form is the final
  check):
  - Free on both Instagram and TikTok: `nowhere.halls`, `the.endless.place`,
    `somewhere.vast`, `liminal.giants`.
  - Taken on TikTok: `endless.halls`, `vastcore`.
  - Taken on Instagram: `vast.dreams`, `dreamscale`, `colossal.dreams`,
    `sky.vaults`, `quiet.colossus`.
- Browser automation can't call Instagram's internal profile API (blocked
  as unauthorized access); open the profile pages instead.

### Done (2026-12-06)

- **Instagram @the.endless.place:** the user created it in the phone app (Add
  Instagram account → Create new account, joined to the Meta account; no
  separate email). Switched to Creator, Digital creator, on the phone.
- **Facebook Page "The Endless Place":** Digital creator, profile id
  61597475513370; created by Claude from the user's Facebook. WhatsApp and
  friend invites skipped, marketing emails off.
- **Page ↔ Instagram connected** from the Page: Settings → Linked accounts →
  Instagram → Connect account. Facebook then made a new business portfolio
  named "the.endless.place" (only the user has access).
  - Gotcha: the connect popup offers "Log in as <whoever is logged into
    Instagram in Chrome>". It named the personal account until the.endless.place was
    the active Instagram login. Never connect the personal account.
  - The popup window doesn't take Browser MCP clicks, and opening its URL in a
    normal tab doesn't finish the link; a JS `.click()` on the "Log in as …"
    button inside the popup worked.
- **Cross-profile settings checked:** auto-sharing the.endless.place stories
  and posts to the personal Facebook is off; no profile-link banners on
  the.endless.place, the personal Instagram or the personal Facebook; profile
  pictures not synced.

- **Profile (2026-12-06):** display name `the endless place` (no emoji),
  bio `lost somewhere vast` on Instagram, the Facebook Page and TikTok.
  Profile picture = the recurring character (below), set on all three; the
  file is `endlessplace/brand/profile.jpg` (2K source `profile-2k.jpg`).
  Facebook cover photo not set yet.
  First version looked "low quality" to the user: the image was sharp, but
  the wanderer was only a few pixels at icon size. Fixed by cropping the 2K
  original to its center (1100 px around the figure), scaling to 1080 and
  a slight contrast/saturation lift. **Profile pictures: make the subject
  big; check at ~150 px before uploading.**
- **TikTok @the.endless.place:** the user made it in the app with "Continue
  with Google" on their personal Gmail. The email isn't public. Google
  sign-in made the profile photo the Google one, so it was replaced right
  away. Nickname can change again after Dec 13, 2026.
- **Chrome's TikTok login is now the.endless.place**, not soft.spots5 (the
  website holds one account at a time). Log soft.spots5 back in before
  scheduling Soft Spots on TikTok.

### The recurring character (user's idea, 2026-12-06)

One lone wanderer in a **faded red hooded raincoat**, usually seen from
behind and small in frame, lost in each gigantic endless world. The red coat
stands out against pale concrete and green and reads even as a tiny icon.
Prompt phrase: "a small lone wanderer in a faded red hooded raincoat, seen
from behind". Flow's "Characters" feature may help keep them consistent;
untested.

### Still to do

- **TikTok @the.endless.place:** TikTok's website can't add a second account
  (its More menu has only "Log out"), so the user creates it in the TikTok
  app (Profile → tap your name → Add account). It needs an email or phone not
  used by soft.spots5 (e.g. a Gmail `+alias`).
- ~~Posting access for the bot~~ **Done 2026-12-07:** the Soft Spots Poser
  app (Graph API Explorer → Generate Access Token → Edit settings) now has
  both Pages (Soft Spots + The Endless Place) and both Instagram accounts
  (softspots3 + the.endless.place); keep all of them ticked whenever that
  dialog is redone. Token extended in the Access Token Debugger (asks for
  the Facebook password; the user types it), then `python -m reelpost
  endlessplace connect` made a Page token that never expires and
  `push-secrets` saved ENDLESSPLACE_IG_USER_ID / _FB_PAGE_ID / _FB_PAGE_TOKEN.
  Test upload of Reel 01 passed; Soft Spots' check run passed afterwards.
  Browser MCP can click inside the Facebook login popup with a JS-dispatched
  pointer/mouse event sequence (plain clicks time out there).
- Facebook cover photo (optional).

## Test Reel 1 (2026-12-06): how it was made

Files (in git): `endlessplace/reels/01/` (angle1-master, angle2-ledge,
angle3-up, angle4-walk .jpg; clip1–4.mp4; reel-main.mp4, reel-heavens.mp4).
1. **Master** (Flow image, free): enclosed-megastructure prompt with the
   wanderer: "Vertical 9:16 wide-angle cinematic photograph from the sunlit
   grassy meadow floor inside an endless, colossal overgrown brutalist
   megastructure … no open sky. A small lone wanderer in a faded red hooded
   raincoat with a small brown backpack … seen from behind …"
2. **Angles** (free): ledge looking down, worm's-eye looking up, walking in
   profile. See docs/google-flow.md "Making several angles" for what worked.
3. **Clips** (Omni 1.2 Flash, 9:16, 720p, 5 s, **x1 = 15 credits each**, start
   frame = the angle image; then Download → **720p Original size** (superseded 2026-12-11: Flow's 1080p upscale adds a wormy texture; `build_tour.py` upscales the 720p original with Real-ESRGAN to 1440x2560 itself, see `docs/google-flow.md`)):
   - clip1 (master): locked camera + foreground wind + walk. Omni still added
     a slow smooth push-in (good); wanderer mostly sways in place.
   - clip2 (ledge): "very slow, smooth camera orbit … arcs to the right …
     pillars shift in parallax". Real orbit, no warping. Best clip.
   - clip3 (up): "keeps looking up … gently rotates clockwise around its own
     axis". Dizzying slow turn, no melting.
   - clip4 (walk): "slow sideways tracking shot … keeping pace with the
     wanderer". Works; a bush passes in front ~2.4 s and the walker leaves
     frame in the last second (only the 5 s sped-up version shows that).
   Total 60 credits (777 → 717). Later clips use **4 s = 12 credits** (Omni costs 3 credits per second; sections are under 4 s).
4. **Assemble**: `python -m endlessplace.build endlessplace/reels/01
   --sound all` cuts each clip to one beat section (cuts within 1 frame of the
   hits), 30 fps, 1080×1920, sound evened to -16.5 LUFS (`gain_db` in
   sounds.json).

## Open questions for the user

Name/handle, soundtrack (ambient or slowed track?), on-screen text or none,
posting frequency, and whether it posts to Instagram, Facebook and TikTok
like Soft Spots.

## dreamcode_films, watched properly (2026-12-09, from the never.places Instagram login)

User: "look at their reels and tell me why we can't get something like
that". Account: 72.8K followers, 119 posts, "@higgsfield.ai Creative
Partner", a Skool course. Watched (paused frames in the browser, nothing
downloaded): untitled 7.6M (De4OOqmICY1, 15.8 s), "Infinite Dream 💭☁️"
2.6M (Df8YNTjRyDI, 14.5 s), "Escape 💭☁️" 1.7M (DgGIIOZRhxO, 14.5 s); all on
anotherworldcore "Original audio" = **our "main" song**. The 16.9M one is
the real-politician skit lane (not ours).

What they actually do (and what we got wrong):
1. **Each cut is a different world**, not 4 angles of one world: a green
   valley, a red-autumn valley, a turquoise lagoon, a desert dune, an ice
   lake, a glacier crevasse, a mossy gorge. 4 scenes on the 4 bass sections.
2. **The camera barely moves.** Frames 3 s apart inside a scene are almost
   identical: only clouds billow and the person moves (the climber climbs
   down, the swimmer swims). So Omni 1.2 Flash *can* do their motion; the
   gap is not the video model.
3. **The person does something:** swims in a pool, walks a dune ridge,
   swims in an icy lake, abseils down an ice wall / a green cliff (Escape:
   the same red-helmet climber in every scene = a tiny story). Placed off
   centre, often close to the camera, never just standing and staring.
4. **Photograph, not render:** a normal, believable foreground (sunlit
   grass slope, beach, dune with ripples, real lake, small white buildings)
   in hard natural sunlight with deep shadow; the impossible part is the
   **background**: miles-high dark walls / terraced bowls curving up **in
   shadow**, a towering cumulus bank pouring down one side like a
   waterfall, a small window of sky. Muted film colours, grain, strong
   diagonals, asymmetric. The overhead part is **a different, darker
   material**, not the ground mirrored to the top (our fault: symmetric,
   evenly lit, saturated, the land copied overhead, the wanderer dead
   centre).
5. Captions: a one- or two-word title + 💭☁️ ("Escape 💭☁️", "Infinite
   Dream 💭☁️"), "Created with @higgsfield.ai"; comments: "I feel something
   but I can't explain", "magical, yet scary", "dreams in 2012".

Plan for The Endless Place from Reel 11 (user's ask: "more unique than the
rest we have scheduled"): same song + cuts, **4 different worlds per Reel**,
the red-raincoat wanderer **doing one continuous action** across them (a
mini journey), photographic prompts in the style above, locked-off camera
clips where only clouds and the wanderer move. New look = stop after the
images and show the user (new-template rule).

### First images in the new look (Endless Reel 11 "Drift", 2026-12-09)

Nano Banana 3, 9:16, 2K, x2. Prompt skeleton that worked: "35mm film
photograph, vertical 9:16, Kodak Portra, [hard morning sun raking from one
side / warm low golden hour / cool blue dusk with a last band of warm
light], deep shadows, muted film colours, subtle grain, not HDR, not
oversaturated. [believable foreground: still lake / beach / autumn forest].
[a tiny old wooden rowboat with a lone wanderer in a red hooded raincoat
rowing], **about 2% of the frame**, in the lower left/right third, ripples.
[The impossible part:] **'ten times taller than any real cliff'**, 'rises
for miles … bending inward until they almost meet overhead like a vast
cathedral ceiling in deep shadow', 'hundreds of dark stone terraces …
curving overhead like the inside of a giant amphitheatre', 'curls forward
like a frozen tidal wave'; an enormous cumulus cloud bank inside for scale;
one small window of sky. Asymmetric, real photographic detail, peaceful
and eerie. No text, no watermarks."
- Round 1 without the "ten times taller / meets overhead" words came out
  as **normal real places** (a plain glacier, a plain mountain with a
  hole); one had the wanderer in close-up. Round 2 fixed all three.
- Picks: `endlessplace/reels/11/world1-gorge, world2-chalk-dome,
  world3-autumn-bowl, world4-glacier-wave` (morning → afternoon → golden
  hour → dusk).

### Exploring closer to dreamcode (2026-12-09, after the user saved "Drift")

User: "this isn't really the dreamcode_films style … keep exploring".
What moved it closer (`endlessplace/explore/2026-12-09-dreamcode-look/`):
"Cinematic film still … soft focus, slight atmospheric haze, low clarity,
crushed blacks, muted [teal-and-amber] grade, fine grain, not HDR, not
sharp. **Most of the frame lies in deep shadow; a single shaft of hard
sunlight lights only the foreground.** Foreground: [tea rows / wheat hill
/ surf / lavender road / snow slope] running diagonally across the bottom
third; a tiny figure in a red hooded raincoat [walks / flies a kite / rides
a bicycle / pulls a sled], lit by the sun. Behind: **the [land] itself rises
impossibly into colossal vertical walls of [the same material] miles high
that curve overhead and close in like the inside of a giant bowl**, almost
black in shadow; a towering bright white cumulus cloud pours down one wall
like a slow waterfall; one tiny window of sky." Best: wheat-kite (the
patchwork fields curve right overhead). Fault: the cloud ended up on the
left in almost every image: vary its side in the prompt.
- **Round 2 (layers):** "Three layers of depth: foreground … middle
  ground far below, a real valley with [river, chapel, village, lighthouse]
  … background …" gave great depth but mostly **normal real valleys**
  again (only the savanna-balloon one arched overhead).
- **Round 3 (what worked best so far):** open with "**We are deep inside an
  impossibly gigantic hollow: the whole upper half of the image is the
  underside of the land itself, [vineyards, hedges and farmhouses / rice
  terraces / pastures and forest / cliffs and red houses] curving up the
  walls and continuing OVERHEAD like a ceiling, upside-down in near-black
  shadow, closing around one small round opening of bright blue sky**",
  then the sunbeam + foreground figure + middle-ground village/lake + "a
  towering bright white cumulus cloud pours down from the opening along the
  [LEFT/RIGHT/CENTRE]". Best: vineyard-overhead (upside-down farmhouses and
  roads), rice-overhead (sunbeam), swing, coast runner, fjord dive.
- **User (2026-12-09): round 1 (dark land-walls) beat round 3 (hollow /
  land overhead).** Deeper study of their Reels ("Dreamcities 💭☁️" 365K,
  DezPR9UgQPD; plus the 7.6M) shows one fixed layout, top to bottom:
  1. bottom quarter: sunlit grassy slope on a diagonal, tall grass at the
     lens, tiny figure walking;
  2. second band, far below: a real lived-in place (village of tiled roofs
     among cherry trees, white buildings, wind turbines, a lake) crossed by
     a long horizontal line: **a train on a viaduct**, a bridge;
  3. a long bright cumulus bank lying **horizontally** across the middle;
  4. top half: beyond the clouds the land **folds straight up**: fields,
     forest and giant white concrete architecture rise as walls on both
     sides and **recede upward like a canyon** to a small strip of sky at
     the top centre. Warm natural late light, not dark overall.
  "Minecraft Jump ☁️💭" (524K, allcore.ai sound) is a different lane: fast
  POV dives with real camera motion (Seedance-type).
- **Round 4 (4-band layout, bright):** right layout but postcard-bright,
  and the top half read as a flipped copy (tulips, desert).
- **Round 5 (round-1 grade + layout + "cliffs seen edge-on"):** right mood
  but the top became plain real mountains: nothing impossible.
- **Round 6 (closest so far):** the decisive cue is **flat-ground things on
  the vertical walls**. Top-half wording: "beyond the clouds **gravity turns
  90 degrees**: the valley floor itself bends and rises straight up on both
  sides, so [fields, winding roads, a whole lake, chalets, pine forests]
  continue **sideways up the vertical walls, standing on the walls as if
  they were the ground**, receding upward in steep perspective into haze
  toward a tiny strip of pale sky at the top centre. It is not a mirror
  image of the valley below." Plus the 4 bands (sunlit slope + tiny figure;
  real village with a train on a viaduct / camels / horses; flat cloud
  bank; the turned land), film grade, one sunbeam. Best: desert, Iceland,
  Scotland, Swiss. The Dutch one still looked mirrored.
- **User (2026-12-09): "gravity turns is what we had been doing … you must
  be looking at the wrong reels".** (@dreamcore_films is an unrelated
  53-follower videographer; dreamcode_films is right.) I had only studied
  their big *older* hits. Their **recent** Reels branch out:
  - **POV**: "Gateway 💭☁️" (DgKE1aDxPmH): your own leg stepping across
    floating grass blocks in a pastel dusk sky; "Minecraft Jump" first-person
    dive.
  - **Pastel surreal**: "On the edge of a dream" (DfvdJTboeSz): a pink house,
    pink car and pool on a sheer cliff edge above clouds.
  - **Clean retro sci-fi art**: "Multiplayer dream(s)" (DgLDkyyRQpx,
    DgLCVT6xQ8h): a group of tiny friends at turquoise pools / lagoon beach
    inside smooth giant arches, cloud waterfalls.
  - **One epic real moment**: "Dreamwave ☁️💭🌊" (DgBB5J5xW-f): a surfer in
    a barrel wave inside a dark fjord.
  - (Skits: "Project blue beam", the politician one: not ours.)
- **Round 7 (our own takes on those, all usable first try):** POV swing
  over floating islands (red raincoat hem + jeans + sneakers in frame), POV
  stepping across floating planks over pink clouds, POV rowing toward a
  giant moon, a pastel mint caravan on a cliff edge above clouds, four
  friends on a white pier under a ringed planet, a kayaker under a waterfall
  falling out of the clouds. Prompts: "First-person POV photograph … looking
  straight down at my own legs and feet in white canvas sneakers and the hem
  of a red raincoat …" (our wanderer becomes the viewer).
