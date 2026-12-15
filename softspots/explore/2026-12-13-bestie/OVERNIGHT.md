# Overnight job 2026-12-13/14 (resume from here after any context compaction)

User (2026-12-13 ~23:45, going to sleep): "You can animate them overnight … use your best
judgment … make sure we don't stop rendering the thing [tree bells] … make sure it's all perfect
… make sure you still work if you auto compact." So: keep going without asking.

## Goals, in order
1. **Don't disturb the tree render** (`marble/render_job.sh`, frames → Windows
   `Temp\tree_bells_frames`, 1200 frames, ~32 s/frame, finishes ~06:00-06:30). No GPU work
   (Real-ESRGAN/RIFE) until it says `encoded ->` in `marble/render_job_status.txt`. Then verify
   "XMAS TREE BELLS FINAL.mp4" (frames 1200, 20.0 s, contact sheet, flicker, audio) like the
   Carol check in `88chimes/PLAYBOOK.md`.
2. **Animate the 48 approved scenes** (8 Soft Spots Reels B,C,D,E,F,G,H,I × 6) in Flow and
   download each clip (720p Original) + the 2K still.
3. Build the 8 Reels (Soft Spots format, song "Let Go", `labels.txt` for E/F/G, hooks below),
   review every clip/Reel, redo weak clips, leave everything ready for the user's review.
   Do NOT post or schedule anything.

## Files
- `pick_hashes.json`: key (B1..I6) → sha256 of the picked tile's grid thumbnail (identifies the
  exact Flow tile; titles are not unique).
- `video-prompts.json`: key → motion prompt.
- `full/<key>.jpg` (2K stills), `clips/<key>.mp4` (720p Flow clips). Local only (not committed).
- Local CORS server for the Flow page: `python3 /tmp/claude-1000/s/024195683417/scratchpad/srv/cors_srv.py
  /home/lm1/BibleVerseDaily/softspots/explore/2026-12-13-bestie` (127.0.0.1:8777, GET files,
  POST ?name= saves into in/). Restart it if the port is closed (kill by PID, never pkill -f).
- Per-scene Browser MCP batch: `python3 /tmp/claude-1000/s/024195683417/scratchpad/batch.py <key>`;
  collect downloads: `/tmp/claude-1000/s/024195683417/scratchpad/collect.sh <key>`
  (if /tmp was wiped: the procedure is below, rewrite them).

## Flow procedure (account /u/5/ "Full S", Ultra, project "soft spots bestie")
URL https://flow.google.com/u/5/project/0263257e-dc75-4ee0-9eec-23b0f4af79b5
1. In the grid page define `window.__tag(key)` (scrolls the virtual grid, hashes each tile
   thumbnail with crypto.subtle, finds pick_hashes[key].sha, sets `data-pick=key` on its
   `[role=group]`), then `click [data-pick="KEY"]`.
2. On the image page: Download media → "2K Original size (2K)" (→ Downloads, move to full/).
3. Click **Animate** → settings chip `getByText('Video · 720p · 8s')` (it resets to 8 s every
   time) → Select model family → **Omni 1.2 Flash** → Length slider → Home (= **3 s, 9 credits**)
   → Escape → check the chip says "Video · 720p · 3s".
4. Click "How should this image move?", **`type`** the prompt (execCommand insertText + fast
   pace got "We noticed some unusual activity" at 23:00; typing at ~1 clip / 2-3 min worked),
   click Start generation. Flow goes back to the grid.
5. Wait ~2 min; the new video tile (play_circle icon) is the TOP-LEFT tile by position (not the
   first `[role=group]` in DOM order). Open it → Download media → "720p Original size" → move
   to clips/<key>.mp4. Back.
- If a tile says "unusual activity": stop Flow for 20-30 min, then retry slowly. Not charged.

## Hooks (shorter, 2026-12-14) and labels
- B: pick where you and your best friend get snowed in
- C: one week here with your best friend. pick one
- D: you and your best friend at 80. pick your house
- E: stranded with your best friend. pick one thing to bring — labels: hot air balloon /
  flamingo raft / a whole diner / ice cream truck / fruit tree house / grand piano
- F: pick a superpower to share with your best friend — labels: flying / underwater breathing /
  cloud walking / freezing time / walking on water / teleport doors
- G: you and your best friend in another life. pick your job — labels: cloud farmers / moon
  polishers / lighthouse keepers / cake bakers / star hangers / rainbow painters
- H: pick your sleepover with your best friend
- I: pick your road trip with your best friend
- Caption: `send this to your best friend 👀 comment your number 👇` (+ the account's hashtags).
- Song "Let Go" (Ark Patrol), cuts from `softspots/account.json` hit_seconds: question until
  3.627 s, scenes 3.627/6.26/9.385/12.689/15.897/18.525 → end 21.66 (6 slots of 2.6-3.3 s).
  Clips are ~3.0 s at 24 fps: slow each to its slot (RIFE, `architecture/rife_slowmo.py`) and
  upscale (Real-ESRGAN `architecture/sr_upscale.py`) to 1440x2560 after the tree render ends.
- Builder now outputs 1440x2560 with labels.txt support (commit e6ab612).

## Progress (update after every clip)
- I6 ✓ clip + still (test, 23:10)
- ALL 48 clips + 48 stills ✓ (01:50). Next: review, then build after the tree render.
- 00:38: chain `after_render.sh` running detached (status in `after_render.status`): waits for the
  tree render's LAST status line "encoded -> Downloads/XMAS TREE BELLS…", then `process_clips.sh`
  (RIFE to 30 fps + slot fit, Real-ESRGAN 1440x2560 → reels/<R>/0N.mp4), then
  `python -m softspots preview reels/<R>` for B..I (→ softspots/out/<R>.preview.mp4).
  First launch matched the Carol job's old "encoded" line and was killed by PID within 15 s,
  before any GPU work. TODO after it: verify tree video; review the 8 previews (cuts on the beat,
  labels, question screen, no frozen tail); copy reviewed previews to Downloads for the user.
- 05:36 tree render encoded and verified (see `88chimes/PLAYBOOK.md`); 05:52 all 48 clips processed;
  05:56 8 previews built. Review found the intro freezing ~0.9 s (scene 1 clip shorter than the
  intro) → `make_covers.sh` added `reels/<R>/cover.mp4` for all 8, previews rebuilt, freezedetect
  clean, text readable at full res. 06:1x: 8 previews in Downloads for the user. **Done; nothing
  posted or scheduled.** Next (with the user): approve/redo, then swap into `softspots/scenes/`.
- 2026-12-14 21:00: hooks shortened after the user's review ("too wordy"); the current text is in
  `reels/<R>/question.txt` (the Hooks section above is the old wording). Previews rebuilt.
