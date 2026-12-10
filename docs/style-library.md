# Style library: video formats we can make on demand

Started 2026-12-07 for the next account (see "Account 4: multi-theme" below):
**one account that rotates through several distinct styles** instead of one
world like The Endless Place. Each style gets perfected once (prompt formula,
motion, sound, cut timings), written down here, and then becomes routine:
generate images, animate, drop on the song.

**Update this file** every time a style is tried: what worked, what didn't,
the prompt that won. A style is "locked" only after the user approves a
finished Reel in it.

## Research sweep of the user's references (2026-12-07)

Grid view counts read from each account's Reels tab; top Reels opened for
caption, length and sound. Thumbnails sheets were built locally (method at the
bottom).

| Account | Followers | Top Reels (views) | What it is |
|---|---|---|---|
| @predmet_ai | 617K | 72.9M, 26.4M, 24.4M, 3.6M | **One surreal idea, clean and minimal**: the solar system on a dark plain like objects on a table, a transparent airplane full of passengers above clouds, a white modern house alone on a vast green slope. 10.8–14.4 s, one shot. Captions: "Solar System 🪐", "Transparent airplane above the clouds. ☁️🛩" |
| @rank.sss | 537K | 53.2M, 11.3M, 10.3M, 7.6M | **Immersive lush worlds, slow camera**: jungle canopy looking up, a giant moon through vines, an observatory-library full of brass instruments, clockwork gears. ~13 s. "Just relax ✨🌿" |
| @agiaayush.arts | 355K | 2.7M, 1.2M, 487K, 325K | **Sideways, hyper-vibrant fantasy landscapes** (the video is rotated 90°: you turn the phone). Orange/blue/purple glowing trees, lantern villages, moons. ~17 s, several scenes. Caption: short title + "created using @openart_ai" + a keyword list ("breathtaking fantasy landscapes, glowing valleys…") + 5 hashtags |
| @voidseasonart | 78.8K | **17.2M**, 2.7M, 1.5M, 728K | **Sideways Milky Way over flower fields / deserts**, saturated reds, magentas, blues. 23–24 s, 1080x1920 file with the landscape rotated inside. Caption hook + keyword list: "Look up. You're standing inside a galaxy. ✨" |
| @with_peace_46 | 58K, only 30 posts | **16.8M**, 9M, 6.2M, 1.5M | **Moody first-person nature**: wet night road under trees, under a pier in dark water with your feet, lying in wind-blown grass, storm over a field, foggy forest path. Dark, desaturated, rain. 16–20 s. Song: "welcome home" (Deepanwita Astutiernasri, audio 1275156880948765) on the top two. Caption: "Peaceful 🕊️🏔️" + 5 tags |
| @ai.shione_art | 32.7K | 5.4M, 3M, 2.3M, 780K | **Lone samurai silhouette, one color per Reel**: purple flowers + full moon, red spider lilies + red sun, blue forest. Wind in the cloak, petals. ~12 s. "A warrior born under the moon 🌙" |
| @arcane.16bit | 103K | 1.6M, then 61K | 16-bit pixel art with a **question overlay** ("One protects you. The rest hunt you.", "Which legendary helm would you carry into battle?"). Comment bait. Uses text, so different from our no-text rule |
| @fatuiai | 24K | 95K, 85K | Knight in a red cape, romance scenes. Small; skip |
| @elite.scaleco | 2K | 1.1M (one) | Real-life **1:24 model car in a hand → full-size car on a snowy plain** transition. The trick is the scale switch, not AI |
| @endervibe.3567 | 5K | ≤4K | Minecraft shader comparisons switching on the beat. Only the song matters (audio 28730792313196495) |
| @sunt_mmr | – | – | "Page isn't available" on Instagram (2026-12-07). Ask the user where they saw it (TikTok?) |

What the biggest ones share:
- **One clear idea per Reel**, readable in the first frame (a galaxy, a
  glass plane, a moonlit samurai). No setup.
- **Strong single palette**: either very vibrant (agiaayush, voidseason,
  shione) or very moody (with_peace). Never muddy middle.
- **Short captions**: a 1–6 word title + emoji, or a hook line; some add a
  keyword list (SEO) and 5 hashtags.
- **Calm, emotional songs**, 10–24 s Reels.
- Everyone with tens of millions of views posts **AI content openly** (most
  are Higgsfield / OpenArt partners).

## Styles for the multi-theme account (proposed 2026-12-07)

Each is distinct from The Endless Place (no megastructures, no red raincoat).

| # | Style | From | Shape | Credits a Reel* |
|---|---|---|---|---|
| S1 | **Sideways worlds**: vibrant landscapes rotated 90°, "turn your phone" | agiaayush, voidseason, the user's "turn your phone sideways" idea | 4 scenes × 4 s, landscape images rotated into a 9:16 file | ~48 |
| S2 | **Rain POV**: first-person, moody, raining, feet / hands in frame | with_peace_46 | 2–4 slow clips, 16–20 s | 24–48 |
| S3 | **Impossible object**: one surreal thing, minimal and clean (glass whale over a city, a staircase into the sea, a moon in a field) | predmet_ai | one 8 s shot, slow push-in | ~24 |
| S4 | **Lone figure, one color**: a silhouetted wanderer (our own character, not a samurai copy) in a scene of a single color, wind and petals | ai.shione_art | 2–3 clips, ~12 s | 24–36 |
| S5 | **Beat switch**: the same walking figure (or the same view), the world behind changing on every beat | the user's walker idea, endervibe's song | 1 walking clip + many free images | ~12 |
| S6 | **Look up / immersive canopy**: slow camera inside lush, detailed worlds (jungle, library-observatory, clockwork) | rank.sss | 2–3 slow clips | 24–36 |

*720p Omni 1.2 Flash at 3 credits a second (`docs/google-flow.md`). About
285 credits are left: **the multi-theme account needs the bigger Google plan**
the user mentioned ($99.99, 10,000 a month) before it posts daily.

**First samples, 2026-12-07** (Flow collection never.places; images only):
the user loves **S1 Sideways** but every frame must truly be sideways, and
each video starts with a "for the best experience, turn your phone
sideways" card (like the reference account). **S3 Impossible object, S4 One
color and S2 Rain POV**: liked. **S6 Look up: dropped** (the user didn't get
it). **S5 Walker**: only with the background switching, see below.

### S1 Sideways: how it's built (2026-12-07)

- Generate **true 16:9 landscapes** (Flow aspect 16:9; prompts "Wide 16:9
  cinematic landscape photograph, horizon level …, hyper-vibrant
  saturated colors …"). Square/3:2 prompts gave mixed results (some came
  out pre-rotated, some not), so rotate ourselves.
- Each scene: scale to 2200 wide, pan a 1920x1080 window left→right over
  the scene's length, then **`transpose=1` (90° clockwise)**, so it's
  upright when the viewer turns the phone **counterclockwise** (the user
  chose that direction, 2026-12-07; the first preview used the opposite).
- **Opening cards: APPROVED 2026-12-07** (user: "extremely clean good
  job"). `python neverplaces/intro.py <out.mp4> [total_seconds]` (default
  5.06 s = Sleeping city's first hit; ~30 s to render). Approved render:
  `neverplaces/brand/intro-approved-5.06s.mp4`. Design (v8, built after
  studying @agiaayush.arts' 2.7M Reel frame by frame):
  - File **1440x2560** (that account's size), black background, CRF 12.
  - Card 1 **upright** (reads on a phone held normally): bold gold
    "Rotate Your Phone" / "For Better Experience" (Orbitron Bold, gold
    gradient, thin dark edge, faint glow; both lines one size, the longer
    80% of the width), a glossy phone with a gradient gold rim and soft gold
    glow, two curved gold arrows; the phone turns a quarter
    **counterclockwise** (0.7–1.35 s, motion-blurred); after a short beat a
    **green ring draws itself** (1.45–1.95 s), a **green checkmark** draws
    inside (1.95–2.3 s), then a springy pop, glow pulse and faint green wash
    on the screen; a light glint sweeps the screen (2.5–3.1 s); fade by 3.3 s.
  - Card 2 **sideways** (like the scenes, rotated clockwise): solid white
    headphones icon over "USE HEADPHONES FOR THE BEST EXPERIENCE" (Lato
    Bold), 3.4 s to the end; the first world hard-cuts in on the hit.
  - Fonts: `neverplaces/fonts/` (SIL OFL). History of rejected versions:
    v1–v4 thin/small 1080p cards ("looks like 360p"), v5 all-sideways,
    v6 green refresh-style arrow ("that's like a reverse sign"), v7 check
    too fast.
- Preview 1: card + 5 worlds (autumn lantern valley, Milky Way over red
  arches and flowers, floating cherry-blossom islands) cut on the shader
  song's beats; the real song for this style is still open.
- Flow aspect menu: `getByRole('menuitemradio', {name: '9:16 Stories'})`
  clicks landed on the wrong ratio twice; a JS `.click()` on the item whose
  text starts with "9:16" works.

### S5 Walker / "choose your character" (user's idea, 2026-12-07)

**Approved and documented step by step in `neverplaces/WALKER.md`** (Reel 01,
sideways 16:9, Sleeping city). The notes below are the early history.

The same man walks left→right in side profile while **his outfit and the
whole world switch on every beat** of @endervibe.3567's shader-showcase
song, opened with a "choose your character"-style line.
- Song: `neverplaces/sounds/shader.m4a` (Instagram audio 28730792313196495,
  "Original audio" by endervibe.3567, 27.42 s). `endlessplace/beats.py`:
  intro until the first big hit at **4.69 s**, then a hit every **1.335 s**
  (cuts at 4.69, 6.025, 7.36 … 26.05: 17 cuts).
- Consistency method that worked first try: make one master image (prompt:
  "a young man with short dark hair walks from left to right in perfect side
  profile, mid-stride, full body, centered, middle third of the frame
  height, waist-height level camera, like a character select screen"),
  rename it `walker-ref` in Flow, then for every world: tile menu **More
  options → Add to prompt** (exact; the ingredient picker's list reorders)
  and "Use the reference image for the exact framing: the same man, same
  walking pose …, same position, same size, same level camera. Change only
  his outfit and the world. He now wears … Background: …". The reference
  clears after each prompt, so add it again every time.
- Worlds made: knight/snowy castle (ref), astronaut/Mars, techwear/cyberpunk
  street, nomad/dunes, wizard/glowing-mushroom forest, viking/aurora fjord,
  1920s suit/Paris. Same face, stride and spot in all of them.
- **User's verdict on version 1 (2026-12-07): "pretty shit"**: the shots
  must all be framed and focused the same way and **the person must be tiny
  against a huge world**. Version 2 (same day): master "walker-wide-ref"
  ("extremely wide establishing shot with deep focus … a tiny lone young man
  … walks left to right on a straight path in the lower third … about one
  twelfth of the frame height, exactly in the horizontal center. Camera
  locked off at standing eye level … The world dwarfs him: a colossal …"),
  then each world with the ref attached and "Keep the reference image's
  exact camera: same extremely wide framing, same locked eye-level camera,
  same straight path in the lower third, the same tiny man at exactly the
  same size and spot …". Result: path line and figure land in the same place
  in all 6 worlds (Mars canyon with ringed planet, cyberpunk megacity,
  desert with a colossal statue, giant glowing mushroom forest, aurora
  fjord).
- **User on v2 (2026-12-07): "a lot better, this aspect ratio is very very
  good"; every place he travels through must be extremely unique** (no two
  worlds alike: vary biome, era, color, scale object, weather). Next worlds
  should push that (e.g. underwater city, giant clockwork, cloud kingdom,
  crystal caves, a colossal library, a world of floating islands, lava).
- **Open: how to animate it cleanly** (the user's worry, 2026-12-07). Plan to
  test, cheapest first: (1) Omni Frames with each world as the start frame,
  "camera completely locked and still; the tiny man walks steadily left to
  right along the path; nothing else moves except [snow/dust/neon rain]",
  4 s at **360p first (4 credits)** for two worlds, to check the walk and
  that the camera holds; (2) hard cuts on the beat (that is the shader-song
  look, and a locked camera hides small differences); (3) keep him in the
  same screen spot across cuts: either cut each clip at the moment he
  passes the center, or generate the worlds wider (1:1) and pan a 9:16
  window that follows him; (4) only then 720p (12 credits a world).
- Preview 1 (static images, 0 credits): hard cut + small zoom kick on each
  beat, slow push-in on the intro with "choose your character". Walking
  motion would need a clip per world (Omni, credits).

Open for the user: which 3–4 styles to start with, rotation order, the song
for each style (build it into the file, per the 2026-12-07 decision), and the
account name (shortlist in `docs/growth-plan.md`).

## Idea: "How was your trip?" walker (never.places, song 24, 2026-12-08)

The trend: text "how was your trip?", then the person stands in the center
of the frame and walks away from the camera while the background swaps on
every beat after the drop. never.places version: **"how was your trip to
never.places?"**, a lone traveller seen from behind, walking into a new
impossible world on each beat (the account's worlds: walker Reel 01,
winter worlds, the zoom loop's train/canal/study).
- Upright 9:16, no rotate intro (the hook text is the intro).
- **Measured the 6.2M original (2026-12-08):** prashansaxadu "Well, China
  was bomb" (DaF0EWYTcjo, 531K likes), 1440x2560, 17.47 s, and it is
  **sideways** (landscape footage turned so the scene's up is on the right,
  the same orientation as our walker Reels). Reel time 0 = song 4.65 s
  (refcuts score 0.73). 0–4.10 s: the hook shot (her in a misty village with
  a phone and a straw hat, turning away). **First cut on the drop (song
  8.75 s), then one location every ~0.64 s**: reel cuts 4.10 4.73 5.37 6.03
  6.70 7.33 8.00 (8.37 8.60 = quick flashes) 9.20 9.90 10.50 11.07 11.70
  12.33 12.97 13.63 14.30 14.93 15.53 16.17 16.83 → song +4.65 s. ~20
  locations; in every one she is centered, seen from behind, walking away
  down a path/corridor/bridge toward the vanishing point; her outfit
  changes between places.
- Cheapest clean build: ONE Flow clip of the traveller walking away from
  the camera in front of a flat green screen (~10 s, ~30 credits), keyed
  out and laid over many free Nano Banana world images, each with a slow
  push-in so the ground seems to move. The walker stays perfectly
  continuous while only the worlds cut (the trend's look), instead of one
  paid clip per world.
- Needs: a back-view traveller design (silhouette that reads small and
  centered), 12–20 world images in one light direction (back-lit, the
  traveller walks toward the light), the green-screen walk clip.
- Song 25 "Two Different Worlds" (slow swell → full by ~15 s) suits a
  slower reveal version of the same idea.

## Perfect-loop Reels (user's idea for never.places Reel 03, 2026-12-07)

The user: "a reel that perfectly loops back onto itself". Reels replay
automatically, so a clip whose last frame flows into its first gets
rewatched without people noticing the restart.

How loops are made with AI video (web research 2026-12-07):
- **Same image as start AND end frame** (Flow: Video → Frames → Start and
  End slots). The clip begins and ends on the identical frame, so the
  restart has no jump. Pick motion that is naturally cyclic (turning,
  circling, flowing); motion that "goes somewhere" (a cup breaking, someone
  leaving) fights it. The camera may still drift mid-clip.
- **A ring of frames:** clip 1 = world A → world B, clip 2 = B → C, …, last
  = D → A. The cuts vanish (each clip ends on the next one's start frame)
  and the Reel ends where it began: an endless journey.
- **Trim to the best match:** find the frame in a raw clip that best
  matches its first frame and cut there (measure with frame differences).
- **Infinite zoom (Droste):** each image is the previous one shrunk into
  the center with new surroundings painted around it (image edits, free in
  Flow); an ffmpeg zoom through the stack is the video (0 video credits).
  Closing the loop needs the outermost image to sit inside the innermost
  one (a painting, window or snow globe that shows the first scene).
- **Audio must loop too:** cut the sound at a bar line so the end runs into
  the start (the method behind `neverplaces/sounds/ranksss-art-break-loop.m4a`).
- **The rotate-phone intro breaks a loop** (it plays once, then the loop
  would restart on it). Loop Reels need no intro card: upright 9:16, or
  sideways with no card.

Sources: magichour.ai/blog/how-to-make-seamless-ai-video-loops,
artlist.io/blog/ai-video-transitions-study-case,
contra.com/p/YgLoLZMR-making-ai-nature-videos-loop-forever,
veo3ai.io/blog/veo-3-seamless-looping-video-guide-2026.

## How the research was done (so it can be repeated)

- Instagram, in the user's Chrome (Browser MCP), logged into one of our
  accounts (never the user's personal one).
- Reels tab (`instagram.com/<user>/reels/`): each `a[href*="/reel/"]`
  holds the view count as its text and the thumbnail as a background image.
  Several accounts were read in one batch by saving results to
  `localStorage` between pages.
- Getting thumbnails out without pasting long URLs through chat: copy the
  list in the page (`document.execCommand('copy')` on a temporary textarea),
  read it in WSL with
  `powershell.exe -NoProfile -Command '[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Clipboard -Raw'`,
  download with Python (the full signed CDN URL; trimmed ones return 403),
  and tile them with ffmpeg `xstack`.
- Browser MCP screenshots time out while Chrome isn't the visible window;
  the steps above don't need screenshots.
- A Reel page's `og:description` meta gives likes, comments, date and
  caption; the first `a[href*="/audio/"]` is its sound.
- A handle is free when `instagram.com/<handle>/` says "Sorry, this page
  isn't available" (a fetch of that page doesn't contain
  `"username":"<handle>"`). A removed account's name can still be
  blocked, so the sign-up screen is the final word.
- **Also check the twin without dots/underscores** (2026-12-07):
  `nowhere.visions` showed no profile but Instagram's sign-up said "not
  available"; `nowherevisions` is a live account. A name whose undotted
  twin exists is likely blocked. TikTok: `tiktok.com/@<name>` page title
  "Couldn't find this account" means free.


## Audio + format sweep, 2026-12-07 (for never.places Reel 02+)

Two passes: (1) the reference accounts' biggest recent Reels and the audio
under each (Instagram audio pages, reel counts read 2026-12-07); (2) a web
sweep of trend roundups (Tokchart, Buzzlytics, vidIQ, Virlo, SocialPilot,
Later, NewEngen, Metricool, DashSocial; TikTok Creative Center wouldn't load).
Listening copies: `Downloads/never-places-audio-research/` on the user's PC
(A = library tracks, B = "Original audio" re-uploads via the Graph API
download_url).

**What the big AI-visual accounts use (Instagram):**

| Reel | Views | Audio | Reels using it |
|---|---|---|---|
| @predmet_ai "Solar System" (3 parts) | 73.3M, 2.1M, 1.3M | "Weary Soul", Melodia Simples / Celestial Voices (library, 1968586227314780) | 46K |
| @predmet_ai "Peace" | 24.6M | Original audio predmet_ai (29575166765455068) | 465 |
| @rank.sss "Just relax" | 53.2M | "dream river.", Woodsman (1162158440841647) | 373K |
| @rank.sss "A little art break" | 7.6M | Original audio rank.sss (30412664744990701) | 623 |
| @voidseasonart galaxy (sideways) | 17.2M, 1.5M | Original audio ayaibrahimx (1071729404559721) | **361K** |
| @voidseasonart star storm | 2.7M | "Ruslan Life", MELODERS (655459750434144) | 55K |
| @with_peace_46 moody POV | 17.1M, 9.1M, 1.5M | "welcome home", Deepanwita Astutiernasri (1275156880948765) | 32K |
| @ai.shione_art lone samurai | 3M, 810K | "Chubina (Chill)" / "(Slowed)", East Duo (848095941206358 / 2017160595433486) | 250K / 531K |
| @agiaayush.arts sideways | 2.7M, 1.2M, 512K | their own Original audios (41345206198399841, 40589343460681478, 29413206058320580) | 381 / 1.5K / 259 |

Patterns: each account sticks to one sound for many Reels (with_peace_46
uses "welcome home" on all its hits); calm/ethereal instrumentals dominate;
captions are a 1–3 word title + emoji; all show Instagram's "AI content"
label.

**Trending now (web sweep, early Dec 2026):** holiday songs lead; GTA VI's
"Flower In A Hurricane" (Justice ft. Tame Impala…) is the big cinematic
sound (major label: mute risk if baked in); "snowfall" by Øneheart &
reidenshi is back (≈6.6M TikTok videos, independent, winter ambient);
"forget everything" by PROTZ MARC KEANU is rising fast for visual
transitions (+605%/week, ~101K videos). Rising calm library sounds
(trendsetter lane, TikTok, lower mute risk by name, unverified): "Stoic
Solitude" (Sabedoria), "Moonlit Cello Drift" (Molly Redmond), "Stargazing
(Slowed + Reverb)" (Marcelo De Carvalho), "Whispers of a Distant Horizon"
(Sam the Scribe). Cozy winter instrumentals: "Sleigh Bell Wagon" (Peg
Hartley), "Christmas Waltz" (Rohan Stevenson), "Christmas Market" (Magical
Vibe / Eoneun). Formats trending: game-world framing (GTA VI wave), year-end
recaps ("one per month"), slow soft-focus edits + a comment prompt,
glowing-lights-in-darkness Christmas visuals.

**Mute risk:** our posts bake the song into the file. Major-label songs are
likely muted/claimed when baked; "Original audio" re-uploads and library or
independent tracks have worked (Soft Spots' "Let Go"). Check each new song on
its first post (sound plays, no notice). Status of Sleeping city on Reel 01:
to be checked on the phone.

Decision pending: the user picks the style + audio for Reel 02 from the
concepts sent 2026-12-07.

## STRATEGY: make Reels people SEND to someone (user, 2026-12-08) — top priority to explore

User, on Reel 06 (the snowman's journey to meet Mrs. Snow): "this could be a
huge style… Reels explode when it's something you can send to other people,
this is something couples can send to each other… record this as a serious
thing to look into… reels that are able to be sent to others is a style we
should explore for a lot of different themes and reel ideas".
Why it matters: sends/shares are the strongest reach signal on Instagram
and TikTok; a Reel that says something *about* a relationship gets forwarded
("this is us", "tag your person"). Design rules for "sendable" Reels:
- **A clear relationship it's about:** couple, best friend, sibling, mum/dad,
  long distance, "my person", "the friend who…". One look at it and the
  viewer thinks of one specific person.
- **A tiny story with a payoff** (journey → meeting / reunion / "home"),
  not a montage; characters the viewer projects onto (cute non-human
  stand-ins work: snowmen, two birds, two lanterns, two little robots…).
- **Lyric or caption that does the sending:** "you are my home", "send this
  to your person", "tag who you'd run away with".
- Keep our visual strengths (impossible worlds, one character kept identical
  with Nano Banana 3 reference images, cuts on the song's big hits).
Idea bank (to build out): long-distance couple as two lanterns drifting
across the sky until they meet; two penguins sliding across an ice world to
each other; best friends as two little paper boats sailing impossible seas
together; a fox and a rabbit sharing an umbrella through rain worlds;
"mum/dad" version: a big and a little snowman / bear; "my person" version
of the trip walker (two travellers holding hands across worlds); seasonal:
Valentine's (Feb), Mother's/Father's Day.
**Balance (user, 2026-12-09):** "it seems like we are pushing a bit too
hard into the sending-Reels genre": keep sendable stories as one strand
among spectacle Reels (dreamcode-style worlds, walkers, Runaway worlds), not
every new template.
Measure: shares/sends per view on each Reel (Instagram Insights "Shares")
vs. the non-sendable ones.
**Not every world bent into a vortex (user, 2026-12-09):** "a lot of the
reasons why our images are not looking like some of these other people are
because we are just duplicating the bottom to the top … it can be used
sometimes, like for this reel, but it shouldn't be the default". The
look in question: the ground curls up the sides and over the top (spiral
tunnel, "Inception fold"), so the top of the frame repeats the bottom. Keep
it for the dream-flight template (its openings need it); everywhere else
default to **one believable world with a normal horizon/sky**, and get the
impossible part from something else (scale, an object, light, weather, a
single bent element), not from mirroring the land overhead.

## "Runaway" (AURORA) research, 2026-12-08 (user: "lets use runaway by aurora, I like that song")

- Our copy `neverplaces/sounds/runaway-agiaayush.m4a` = agiaayush's original
  audio 40589343460681478 (1.5K Reels): the **chorus**, 17.2 s, sung from
  0.2 s (no quiet intro); envelope hits ≈ 1.7, 2.7, 3.0, **7.4 (the drop:
  "and I was running far away")**, 9.7, 12.4, 13.2, 14.7, 15.05 s; fades out
  16.5–17.0. Speech check: only lyrics (the earlier "Who are you?" was
  Whisper mishearing the vocal).
- **Top Reels on that audio** (audio page, 2026-12-08): agiaayush.arts
  "Village Edition" **1.2M** (55K likes, Dec 3; 1440x2560, 17.2 s = the
  whole clip), "If peace was a place" **848K** (27K likes), "Feel the
  Frames" **332K**, "Max Brightness" 153K; then small accounts (72K travel
  montage, 57K). All of agiaayush's: **sideways** dreamy fantasy-landscape
  montages, captions = short title + ❤️ + "Created using @higgsfield.ai" + a
  long keyword list ("Enchanted countryside, blossom-covered cottages,
  springtime paradise, moonlit treehouses, fairytale villages…").
- Keyword search "runaway aurora": nature/"piece of heaven" edits ("i saw a
  piece of heaven 🌿"), cinematic landscape montages (103K likes), lyric
  edits; theme = escaping to beautiful, peaceful places.
- Other "Runaway" original-sound uploads exist (beautifuldestinations 9–10 s,
  slowed, piano, acapella: `r00..r14` in the scratch folder, not kept).
- **Mute risk:** major-label song baked into the file. Post it once and check
  it plays with sound before building more on it (`growth-plan.md`).
- Downloading other creators' Reels (yt-dlp, CDN URLs) and reading their
  pixels in the browser are blocked by Claude's safety rules: study them by
  watching (the earlier 2.7M frame-by-frame study is in this file, "Opening
  cards"), not by downloading.

## @arcade_ai1 (user's find, 2026-12-08: "looked so unreal but relaxing")

Small dreamcore/liminal account (3.9K followers, 327 posts, OpenArt
affiliate). One breakout: **"The Giants of the Endless Green World — A
Forgotten Realm Beyond Imagination"** (DgsphsXzytw, posted 2026-12-08, 108K
views, 8.1K likes, 1080x1920, 15.1 s, its own original audio
30064201576521374 used on 4 Reels); the rest 1–7K ("The Infinite Sky Vortex
Village", "The Moonlit Gateway of Dreams", "The Infinite Architectural
Canyon", "Moonlit Dreamcore Garden Above the Clouds"). Caption pattern:
"The [epic place name] — A [World Beyond Reality]" + "Made with
@madewithopenart" + #dreamcore #liminalspaces #dream #weird #weirdcore.
Same niche as The Endless Place (impossible-scale places).
**Watched 2026-12-08 (screenshots at 0, 4, 6.3, 8.5, 11, 13.5 s; they work
when Chrome is the front window):** 3 scenes, ~5 s each, each one slow
drone drift with almost no other motion: (1) night, an endless grid of
ordinary American suburban houses with a mile-high wall of forest curving
beside it, moon; (2) day, broccoli-shaped trees hundreds of metres tall
over tiny farmhouses and a winding road; (3) day, a valley of cypress
terraces spiralling down into the earth, white and terracotta houses in
front, cumulus clouds. Palette: deep blue sky + deep greens, slightly
illustrated/painterly, no glow. **Why it feels "unreal but relaxing":**
impossible natural scale next to completely ordinary, familiar homes (the
eye reads the size instantly), calm slow camera, cool colours, no people,
no text. Twist vs our Endless Place (concrete megastructures): giant
*nature* over normal towns.

## @coolacloy (user's find, 2026-12-09)

Big, established account: **766K followers**, 471 posts, "Digital creator"
(Aiden Faherty; also 620K on TikTok; sells concert visuals). Highlights:
Concert visuals, Alan Watts, Science, Exurb1a, Jim Carrey, Joe Rogan,
Trippy art: **spiritual/philosophical "trippy" visuals**.
Top Reels (views): 10.2M "The way life goes" (2021), 6.7M "Going back to
source" (2023), 5.7M a parallel-universe/dark-matter text (2023), **3.8M
"One light appearing as countless reflections" (Aug 2026)**, 1M (Sep 2026, a
Robert Monroe quote), 829K, 640K, 472K…; recent ones (Nov–Dec 2026) 58–92K.
Caption formula: **one short philosophical line** ("Beyond the physical.",
"Visible push from an invisible pull", "We mistake the familiar for the
absolute, forgetting how little of infinity we have seen.") + 5 tags
(#digitalart #unrealengine5 #dreamworld #renderlovers #motiongraphics).
Made in **Unreal Engine 5** (renders, not AI video).
**Watched (screenshots):**
- 3.8M "One light…" (DbqmklfubGK): 1080x1920, **12.0 s, one continuous
  shot**: a fast, low FPV glide through a dark meadow (poppies, grass,
  motion blur) past rows of **glowing white human silhouettes**, under a
  fixed turquoise nebula sky with floating rocks and a bright star; the end
  matches the start (seamless loop). 291K likes, **44K sends**, 18K reposts.
  Sound: original audio @themonroeinstitute (Monroe Institute:
  consciousness/meditation audio; 54 Reels).
- 10.2M "The way life goes" (CVIq4bigWns, 2021): 720x1280, **5.7 s loop**:
  real footage of a waterfall (Seljalandsfoss-like) re-graded blue/teal
  with a huge planet and moon composited into the sky. Sound: original
  audio 1256844608117219.
**What we can learn:** short seamless loops (5–12 s) rewatch many times;
one meaningful line of text in the caption gives people a reason to send
it ("one light appearing as countless reflections" = we're all one: 44K
sends); cosmic sky over a familiar earthly place; the cool teal palette; a
contemplative sound (meditation / philosophy voice) instead of a pop song.
Fits never.places as a calm "meaning" Reel, and the sendable direction (a
line people send to someone). Note: the user disliked our single-shot sky
whales; the difference here is fast FPV motion + a loop + a message.

## "Drift" style (saved by the user, 2026-12-09): film-photo journeys

User: "I actually do like this style but this isn't really the
dreamcode_films style … we should save this style … keep these in our
back pocket in case we don't get any better ones and remember this style".
- **Look:** 35mm film photograph (Kodak Portra), hard natural light from one
  side, deep shadows, muted colours, grain; a believable foreground; the
  impossible scale behind it (walls "ten times taller than any real cliff"
  that close overhead, a giant terraced bowl, a glacier curling like a
  frozen wave), a cloud bank inside for scale, one window of sky.
- **Story:** one character doing one action across 4 worlds (Reel 11: the
  red-raincoat wanderer rowing a small wooden boat), morning → dusk.
- **Backup set:** `endlessplace/explore/2026-12-09-drift-backup/world1-gorge, world2-chalk-dome,
  world3-autumn-bowl, world4-glacier-wave` (Nano Banana 3, prompt recipe
  in `docs/dreamcore-account.md` → "First images in the new look").
- Not the dreamcode_films look itself (see that doc for the differences);
  use it when a calmer, landscape-photography journey fits.

## "POV dreams" style (kept by the user, 2026-12-09)

User: "this is a good style that I want to keep but it wasn't the one I was
thinking of … make two reels with this style for endless right now, perfect
the images before anything". First-person view: the viewer *is* the
red-raincoat wanderer (red raincoat hem/sleeves, light jeans, white canvas
sneakers in frame) in a soft pastel dream: stepping across floating planks
over pink clouds, swinging over floating islands, rowing toward a giant
moon. Prompt start: "First-person POV photograph, vertical 9:16, soft
dreamy film look, pastel colours, gentle grain. Looking straight down at my
own legs and feet …" Inspired by dreamcode_films' "Gateway". Exploration
images: `endlessplace/explore/2026-12-09-dreamcode-look/r-, s-, t-*.jpg`.
Still open: the dreamcode look the user actually had in mind.
- **What went wrong in Endless Reel 11 "Dreamwalk" (user: "12 is not
  horrible but 11 is pretty shit", 2026-12-09):** all four shots were the
  same framing (looking straight down at jeans + sneakers, the red raincoat
  hem filling 30-40% of the bottom like a blanket), so only the background
  changed; almost no action (feet shift, swing barely moves, motion 1.5-3);
  no journey; two shots with no horizon; odd scale (huge steps, floaty
  feet). Reel 12 "Let go" worked better because each shot has a clear
  action with a payoff (door opens and you walk out, the lantern leaves your
  hands and rises, the oars pull you to the moon) and looks *forward* at the
  world. **Rules:** look forward (world fills the frame, body only at the
  edges), vary the framing (hands / feet in at most one shot / wide), give
  every shot an action with a payoff, keep a little story across the 4.
- **Reel 11 fix (user: "the first shot the person is walking not down the
  steps, the second shot the pathway jerks and changes midway"):** Omni
  can't animate first-person *walking*: legs step on the spot while the
  world stays put, and a plank path rearranges itself mid-clip (planks swap,
  the curve changes). Re-prompting the same image ("I stand still") didn't
  help: the image itself (feet straddling two planks) asks for a step.
  Fixes that worked: **keep the feet planted and move the world** (the
  spiral staircase slowly turning beneath you like a carousel), and **a new
  image with both feet on ONE wide plank** gliding like a raft; its first
  1.85 s were clean (later the planks ahead slid into the raft), so it's
  used at half speed with minterpolate. Rule for POV: never ask for walking
  steps; the body stays still, the world or the vehicle moves.
- **Second Reel 11 fix (user: "shot 2 does not look like he is walking, it
  looks like he is leaned back really far"):** legs running from the bottom
  edge up to mid-frame read as sitting or leaning back. A standing person
  looking down sees only the toes. Prompt that fixed it: "First-person POV
  photograph taken by a person **standing upright and looking straight down
  past their own chest**: **only the toes** of my white canvas sneakers are
  visible at the very bottom edge of the frame, close to the camera and
  strongly foreshortened, **the legs hidden behind my body, no knees**, a
  hint of red raincoat at the bottom corners." Redone for the staircase,
  raft and diving board (the swing stays seated). Motion that worked: raft =
  "the view slowly tilts up from the toes to the path ahead" (no planks can
  collide); diving board = "slowly lean forward to look over the edge".
  Omni ignored "the staircase rotates like a carousel" (no rotation in 2
  takes), so clip 1 gets a **digital push-in toward the island (1.0→1.12)
  with a 3° twist** (PIL affine per frame; a masked rotation of only the
  inner rings ghosted where the spiral crossed the blend circle).
  Fix cost for Reel 11 in all: 144 credits.

## Sound bank: saved for later (start 2026-12-10)

Sounds the user liked but that didn't fit the current project. Check here
before searching for a new song.

- **"golden hour" (piano instrumental), Chilled Pig**
  (youtube.com/watch?v=ZkUQcn1DU5I; ~2.2M Reels per a May 2026 trend list).
  User, 2026-12-10: "amazing but not for this dark and gloomy vibe, that
  would be for a brighter vibe." **Good for:** bright, warm, sunlit
  visuals: the golden-hour version of the house-tour account (sunbeams,
  glowing water, aspirational "would you live here?"), sunny travel or
  dream-place Reels, cozy warm Soft Spots-style scenes. Not for moody,
  misty, overcast or night looks. Steady soft piano pulse: room or scene
  cuts every ~3-4 s land naturally. No vocals. It's a cover of JVKE's
  "Golden Hour": baked into our MP4 it may be muted on copyright, so prefer
  picking it from Instagram's own audio library when posting, or check
  before use.
- **"Cornfield Chase", Hans Zimmer (Interstellar soundtrack)**
  (youtube.com/watch?v=JuSsvM8B4Jc). User, 2026-12-10: "should be saved for
  like futuristic architecture." **Good for:** futuristic / sci-fi
  architecture Reels: space-age homes, glass-and-steel megastructures,
  houses on other planets or in orbit, a futuristic city tour. A steady
  pulsing organ that builds, so it suits a tour that grows bigger toward
  the last shot ("wait till you see the end"). Not for the moody jungle
  villa or cozy scenes. Heavily used in edits (familiar, but less unique).
  Copyrighted film score: check how it's posted (Instagram's audio library
  vs. baked into the MP4) before use.
