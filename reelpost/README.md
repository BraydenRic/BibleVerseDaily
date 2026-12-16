# reelpost: the video accounts' uploader

One uploader for every video account after Soft Spots (The Endless Place first,
then each new account). Each account is a folder with an `account.json`
"posting" section and a `reels/` folder of finished Reels.
- Default `"auth": "facebook_page"`: Instagram gets a direct (resumable) upload and
  the linked Facebook Page gets its own upload (`<PREFIX>IG_USER_ID`, `<PREFIX>FB_PAGE_ID`,
  `<PREFIX>FB_PAGE_TOKEN`).
- Optional `"auth": "instagram_login"` (added 2026-12-15 for the 3 repurposed scripture accounts
  `feralfootwork`, `offbeatzoo`, `pastthehill`): posts Instagram-only via `graph.instagram.com/v26.0`
  using existing auto-refreshing `IG_USER_ID_*` + `IG_ACCESS_TOKEN_*` secrets (explicit `"secrets"`
  map in `account.json`) and fetches the video from its public GitHub raw URL — always push
  `reels/NN/reel.mp4` to `main` before posting.
Standard-library Python only, so the workflow installs nothing.

Soft Spots keeps its own code (`softspots/`): it renders its Reels while
posting. Move it onto reelpost only if that's ever worth the risk.

## Commands (from the repo root)

```
python -m reelpost due                          which accounts have a Reel due (the workflow's first step)
python -m reelpost endlessplace queue           every Reel: posted / ready / still being made
python -m reelpost endlessplace next --check    upload + process the next Reel, publish nothing
python -m reelpost endlessplace next            post the next Reel now
python -m reelpost endlessplace next --daily    post only if a slot is due (what the workflow runs)
python -m reelpost endlessplace facebook <folder>   retry Facebook only, after a Facebook failure
python -m reelpost endlessplace connect         FB_USER_TOKEN in endlessplace/.env -> Page token, IDs
python -m reelpost endlessplace push-secrets    copy IG_USER_ID, FB_PAGE_ID, FB_PAGE_TOKEN to GitHub secrets
python -m pytest -q reelpost                    tests
```

## TikTok (Claude, through the user's Chrome)

TikTok's API can't post publicly for our unreviewed app, so TikTok gets each
Reel through TikTok Studio, driven by Browser MCP (same method as Soft Spots):

```
python -m reelpost endlessplace tiktok-serve             # leave running: serves reels/ on :8765
python -m reelpost endlessplace tiktok 02 2026-12-08T15  # prints the Browser MCP batch to schedule Reel 02
python -m reelpost endlessplace tiktok 01 now            # same, but posts right away
```

Schedule each Reel on the same day Instagram will post it (Instagram and
Facebook post at noon Pacific since 2026-12-08; TikTok times picked before
that stay at 15:00 for The Endless Place and 17:00 for never.places, and
noon is fine for new ones). Chrome must be
logged into that account's TikTok (one account at a time on the website).
The batch stops before the final click unless both checks say "No issues
found" and the caption and slot are right. The first time an account
schedules, TikTok asks "Allow your video to be saved for scheduled
posting?"; the batch clicks **Allow** (never.places, 2026-12-07). Emoji in
captions: the batch types them as-is (`ensure_ascii=False`); escaped
`\ud83c…` text was typed literally once and had to be fixed by hand. Record the link in state.json
(`"tiktok"`) after posting. First-time-on-a-PC notes are at the top of
`reelpost/tiktok_studio.py`.

**Buffer Free fallback (Dec 15 2026, used for `@88chimes`):** If TikTok Studio desktop web silently
drops posts on an account (returns `status_code: 0` then deletes the `item_id`, even on `"Post now"`),
connect that TikTok account to **Buffer Free** (official TikTok Content Posting API, 10 rolling
scheduled posts/channel, unlimited monthly posts) and upload pushed GitHub-raw MP4s with explicit
`{ type: 'video/mp4' }` via `DataTransfer` — exact steps in `88chimes/PLAYBOOK.md`.

On GitHub: `gh workflow run reels.yml` (posts if a slot is due),
`-f mode=now -f account=endlessplace` (post now), `-f mode=check` (test only).

**Dec 13 2026: a Facebook "does not exist" right after upload.** The 05:37
run posted the.same.street 03 to Instagram, then failed while waiting for
Facebook: `GET <video id>` answered code 100 "does not exist", yet the Reel
was live on the Page a second later. Before retrying a Facebook failure,
look at the Page's `video_reels` first (it may be up already); here the link
was recorded with `record_extra` instead of re-posting. `meta.py` now treats
code 100 during the wait as "still processing" (tests cover it). The same
day GitHub skipped the noon cron again: `gh workflow run reels.yml -f
mode=scheduled` at 12:02 posted all four accounts.

## Adding the next account

1. Make the folder (`<name>/`) with `account.json` → `"posting"` (copy
   `endlessplace/account.json`; change the username, `secret_prefix`,
   caption, post times; keep `"enabled": false` until its first post is
   checked).
2. Meta access: Graph API Explorer, app **Soft Spots Poser**, User Token with
   `pages_show_list, instagram_basic, instagram_content_publish,
   pages_read_engagement, pages_manage_posts`. In the login popup **keep every
   Page and Instagram account already selected and add the new ones**
   (dropping one cuts off that account's posting). Extend the token in the
   Access Token Debugger, put it in `<name>/.env` as `FB_USER_TOKEN=…`, then
   `connect` and `push-secrets`.
   **Shortcut (worked 2026-12-07 for never.places):** once the Edit settings
   dialog includes the new Page, the long-lived `FB_USER_TOKEN` already in
   another account's `.env` (e.g. `endlessplace/.env`) can read the new Page
   too, so copy it into `<name>/.env` and run `connect`; no new token, no
   Access Token Debugger, no password. The Page must already be linked to
   the Instagram account: for a brand-new Instagram made in the phone app
   that link is made **in the app** (Edit profile → Profile information →
   Page); Instagram blocks the website login for a new account.
3. Add its three secret lines to `.github/workflows/reels.yml` (a test fails
   until they're there).
4. Put finished Reels in `<name>/reels/NN/`, run `next --check`, post the
   first one by hand (`next`), check it on the phone, then set `"enabled": true`.

**Dec 13-14 2026: Instagram publishing outage (Meta's side).** From ~20:40 PT every publishing
call (POST /media, even GET content_publishing_limit) answered code 1 "An unknown error has
occurred" for all accounts, while reads worked; metastatus.com showed Ads Manager "High
disruptions". the.same.street 05 (18:00 slot) failed twice. By 00:40 PT content_publishing_limit
answered normally again; GitHub's cron hadn't run since, so `gh workflow run reels.yml -f
mode=scheduled` caught the slot up (posted 00:41, IG + FB). Check: `content_publishing_limit`
returning data = publishing works.

**Dec 14 2026: random Instagram upload rejections ("unknown error (code None)").** 88chimes 03
missed its noon slot and the 20:05 catch-up. The real answer, hidden by the old error text, was
HTTP 400 `debug_info: ProcessingFailedError "Request processing failed"` from
`rupload.facebook.com`. 15 test uploads (unpublished containers): 10 rejected, including files
that passed minutes earlier, Reel 04 and a copy without sound, so it is **not the file, its
encoding or the music** (a remux passed once and then failed twice: don't trust a single pass).
Most rejected containers stay IN_PROGRESS; 2 of the 10 finished anyway. Fix in
`reelpost/meta.py` and `softspots/publish.py`: up to 10 tries, each with a new container, 20 s
apart, using a rejected container if it reports FINISHED. Publishing still happens once.

## Stats (views, reach, shares, watch time)

`python scripts/reel_stats.py` prints every posted Reel's Instagram numbers and saves a dated
snapshot in `stats/`. It needs `FB_INSIGHTS_TOKEN` in any account's local `.env` (2026-12-13):
Graph API Explorer → app Soft Spots Poser → User Token with the five posting permissions **plus
`instagram_manage_insights` and `read_insights`** → Generate Access Token. The Facebook dialog
then asks for Pages and Instagram accounts: keep **all 5 of each** ticked ("5 Assets Selected"
both times), Save. The short token was exchanged for a long-lived one with the app id/secret
(`oauth/access_token?grant_type=fb_exchange_token`, debug_token: expires 0 = never). The dialog
buttons ignored Browser MCP clicks in the popup ("Chrome doesn't take input in a tab it isn't
rendering"): an `eval` clicking the button worked. Posting tokens did not change. On Dec 13 night
(Meta outage) many metrics came back 0 even with views/likes present: re-run another day.

## Video quality

**TikTok serves our Reels at 720p (measured 2026-12-12).** The served
renditions are in the video page's `__UNIVERSAL_DATA_FOR_REHYDRATION__` JSON
(`bitrateInfo`): 88chimes 01 (1440p, 11 Mbps upload) → only `normal_720_0`,
720x1280 at 0.99 Mbps; never.places and the.endless.place Reels days later →
720p at 1.8-3.0 Mbps plus 540p. The upload itself was byte for byte; TikTok
re-encodes. Fine detail (glass, wood, 60 fps) suffers most. Next test (not
done yet): a TikTok-only 1080x1920 Lanczos downscale at 30 fps vs 60 fps,
judged on the user's phone.

**Instagram (measured 2026-12-12 from the Reel page's `dash_manifest`, the
`FBQualityLabel`/`frameRate` of each Representation):** a brand-new Reel
(88chimes 01, 1440p60 upload) streams only **720p at 30 fps, ~1.27 Mbps**
at first. **The 1080p rendition follows engagement, not age** (9 Reels
checked 2026-12-12, likes via Graph API `like_count`; our app has no
insights permission for views): every Reel with ≥11 likes had 1080p (some
only 7 h old), every one with ≤9 likes was still 720p-only (one 5.5 days
old). Upload size didn't matter (1080p and 1440p uploads on both sides).
So a Reel turns 1080p when it starts spreading; nothing to do on our side. Every rendition is **30 fps** (60 fps uploads get
frames dropped). The Graph API `media_url` is the 720p30 progressive file.
So: upload 1440p (best source for its later 1080p encode), but make the
social version 30 fps ourselves by blending frame pairs of a 60 fps render
(`tmix=frames=2`, keeps the motion blur) instead of letting Instagram drop
frames. Not tested on the phone yet (2026-12-12). Even 1080p streams at
~1.4 Mbps, so visuals with big subjects and clean backgrounds survive best.


The upload sends the Reel file byte for byte (no re-encode here), so make
the file right: up to 1440x2560 (best source; Instagram streams up to 1080p30, ~1.4 Mbps), H.264, **under
25 Mbps at every moment** (cap with `-maxrate 22M -bufsize 11M`), AAC 48 kHz,
under 300 MB. `neverplaces/build_walker.py` does this (2026-12-07).

## Files per account

```
<name>/account.json     "posting": username, secret prefix, video file name, caption, schedule, enabled
<name>/reels/NN/        one Reel; posts "video" (a list rotates per Reel, e.g. alternating sounds; post.json can name another file), caption.txt overrides the caption
<name>/reels/NN/cover.jpg  optional: Instagram cover (cover_url, public GitHub link) and TikTok cover; push it before posting
<name>/reels/NN/post.json  optional: {"video": "…"} to pick the file, {"not_before": "2026-12-08T15:00"} to hold it
                        (account time zone; later Reels wait behind it)
<name>/state.json       what has posted (committed by the bot); never edit by hand while it's running
<name>/.env             local secrets (git-ignored)
```

## GitHub's schedule on this repo (checked 2026-12-07)

The "Video accounts" workflow (cron every 30 min) was added 09:49 Pacific on
Dec 7 and got its **first scheduled run at 22:07**, 12 hours later. Soft
Spots' 30-minute cron gets about 3 runs a day. So a 15:00 slot can post
hours late; `schedule.is_due` still fills the missed slot within 24 h (same
as Soft Spots, where the user decided late is fine, 2026-12-05). TikTok is
scheduled inside TikTok Studio, so it posts on time. The first post of an
account is done by hand (`-f mode=now`); a folder's `post.json`
`{"not_before": ...}` holds a Reel until its day (The Endless Place 02 is
held until Dec 8 15:00, which is why nothing more went up on Dec 7).

**Dec 8 2026: both slots missed until a manual run.** GitHub ran the
workflow on schedule only once all day (10:38 Pacific), so neither the 15:00
Endless Place slot nor the 17:00 never.places slot posted to Instagram or
Facebook. The user noticed at 17:36. Fix that day: `gh workflow run reels.yml
-f mode=scheduled` (posts only what is due; both went up at 17:39/17:40).
TikTok (scheduled in Studio) posted both on time. If you're in a session
near a slot, check `gh run list --workflow reels.yml` after the slot and
dispatch `mode=scheduled` when no run happened.

**Fix (2026-12-08): post at noon, and scheduled runs wait for it.** The user
asked for one simple time, noon every day, for both accounts. The workflow's
first step, `python -m reelpost wait --up-to 330`, makes any scheduled run
that starts within 5.5 hours before the next post time sleep until it (plus
30 s), pull main, then post. GitHub's few runs a day usually include a
morning one, so noon goes out on time; the job timeout is 360 min (GitHub's
maximum). If no run lands in those 5.5 hours, the old catch-up still posts
on the next run. No outside timer (user: "no way we need an outside timer").
Free: Actions minutes cost nothing on a public repo. While a run waits, the
`reels` concurrency group holds later runs as pending (they then find
nothing due).

