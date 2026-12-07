# Notes for Claude sessions in this repo

This repo runs several social accounts. Read the docs for the part you're
touching **before** working on it. **Update them as you learn or the user
decides something**: other sessions and other PCs rely on them, and the
user asked for this to happen often (2026-12-06). Put dates on decisions.

| Part | Read first |
|---|---|
| Scripture accounts (christianity, islam, hinduism) | `README.md`, `SPEC.md` |
| Soft Spots (@softspots3, Facebook Page, TikTok @soft.spots5) | `softspots/README.md`, `softspots/PLAYBOOK.md` |
| Google Flow (images free, video credits, 2K/1080p downloads) | `docs/google-flow.md` |
| The Endless Place (@the.endless.place, dreamcore; Facebook Page + TikTok) | `endlessplace/PLAYBOOK.md`, `docs/dreamcore-account.md` |
| Posting for the video accounts (Endless Place and later ones) | `reelpost/README.md` |
| Adding more video accounts (rules, ideas) | `docs/growth-plan.md` |
| Style library (formats for the multi-theme account, reference research) | `docs/style-library.md` |
| never.places (@never.places, multi-theme; accounts + posting access ready, no Reels yet) | `neverplaces/PLAYBOOK.md`, `docs/style-library.md` |
| Planned "turn your phone sideways / wear headphones" account | `docs/growth-plan.md`; local branch `dreamy-style-wip` on the other PC (slowed Snowman + Aurora "Runaway") |

Standing rules from the user:
- Don't guess UI click paths (Meta, TikTok, GitHub, Flow). Check the live
  page or official docs first, or ask for a screenshot.
- Never post or schedule anything unchecked. Verify images before use and
  regenerate weak ones.
- The repo is public, and that's fine. Never commit `.env` or tokens.
- Clean up after any test (test downloads, test images in Flow, test posts) without being asked (2026-12-06).
- New accounts must not be linked to the user's personal Instagram: don't create or add them while logged into it, and never add them to its Accounts Center (2026-12-06).
- Other bots push to `main` (post records), so `git pull --rebase` before pushing.

## Setting up another PC (written 2026-12-06)

Git has all the code, docs, Reel folders (`softspots/scenes/`,
`endlessplace/reels/`) and sounds. What git does **not** carry:

1. **Secrets**: `softspots/.env` (Meta app keys, the Soft Spots Page token
   that never expires, TikTok keys). Copy it privately (USB stick, password
   manager), never through git or chat. GitHub Actions has its own copies as
   `SOFTSPOTS_*` secrets. The Endless Place has no posting setup yet.
2. **Tools**: Python 3.12, `pip install -r requirements-dev.txt` and
   `pip install -r softspots/requirements-dev.txt`, ffmpeg (plus libfribidi0
   for the scripture text), `gh` logged in (`gh auth login`) for workflow
   runs and secrets.
3. **Browser control for Claude**: install the Browser MCP Chrome extension
   and add the `browsermcp` MCP server to Claude Code (follow Browser MCP's
   own install instructions; don't guess them). Claude uses it for Google
   Flow, TikTok Studio scheduling, Instagram/Facebook settings and Gemini.
4. **Logins in that Chrome**: Google (Flow, Gemini), Instagram
   (the.endless.place, softspots3), Facebook (the Pages), TikTok
   (soft.spots5 / the.endless.place / never.places; the website holds one account at a time;
   TikTok Studio uploads also need Chrome's "local network access" allowed for
   tiktok.com once per PC, so it can fetch videos from localhost),
   GitHub.
5. **Claude's memory notes** (`~/.claude/...`) stay on each PC. These repo
   docs are the source of truth, so keep them updated.

Posting status: Soft Spots posts by itself (GitHub Actions) and TikTok is
scheduled through Dec 22. The Endless Place has Reel 01
(`endlessplace/reels/01/reel-main.mp4`) and an uploader + daily workflow
(`reelpost/`, `.github/workflows/reels.yml`, built 2026-12-07); it's off
(`"enabled": false`) until Meta access is connected and the first post is
checked.
