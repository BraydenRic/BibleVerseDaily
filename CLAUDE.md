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
| Planned "turn your phone sideways / wear headphones" account | local branch `dreamy-style-wip` (slowed Snowman + Aurora "Runaway") |

Standing rules from the user:
- Don't guess UI click paths (Meta, TikTok, GitHub, Flow). Check the live
  page or official docs first, or ask for a screenshot.
- Never post or schedule anything unchecked. Verify images before use and
  regenerate weak ones.
- The repo is public, and that's fine. Never commit `.env` or tokens.
- Clean up after any test (test downloads, test images in Flow, test posts) without being asked (2026-12-06).
- New accounts must not be linked to the user's personal Instagram (braydenstach1): don't create or add them while logged into it, and never add them to its Accounts Center (2026-12-06).
- Other bots push to `main` (post records), so `git pull --rebase` before pushing.
