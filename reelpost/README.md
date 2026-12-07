# reelpost: the video accounts' uploader

One uploader for every video account after Soft Spots (The Endless Place first,
then each new account). Each account is a folder with an `account.json`
"posting" section and a `reels/` folder of finished Reels. Instagram gets a
direct (resumable) upload; the linked Facebook Page gets its own upload.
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

On GitHub: `gh workflow run reels.yml` (posts if a slot is due),
`-f mode=now -f account=endlessplace` (post now), `-f mode=check` (test only).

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
3. Add its three secret lines to `.github/workflows/reels.yml` (a test fails
   until they're there).
4. Put finished Reels in `<name>/reels/NN/`, run `next --check`, post the
   first one by hand (`next`), check it on the phone, then set `"enabled": true`.

## Files per account

```
<name>/account.json     "posting": username, secret prefix, video file name, caption, schedule, enabled
<name>/reels/NN/        one Reel; posts <video> (post.json can name another file), caption.txt overrides the caption
<name>/state.json       what has posted (committed by the bot); never edit by hand while it's running
<name>/.env             local secrets (git-ignored)
```
