# Proven 2-Step Hyper-Realistic Viral Animal Dance Recipe (`@feral.footwork` & `@offbeat.zoo`)

**LOCKED & OWNER-APPROVED 2026-12-16** (first proven on `feralfootwork/reels/02` — 3 upright cats in sunglasses doing *Wassup / Been a Minute*, suburban driveway → night strip-mall parking lot). **Owner verdict:** *"I love it. Honestly, I think we cracked the code... We got this down to a T. Now we just need to correctly reproduce this."*

**NEVER deviate from this exact 2-step pipeline.** NEVER slap recycled songs onto random freestyle AI animals or stock dances. NEVER generate unverified batches.

---

## Step 0: Pick a Clean Native `9:16` Everyday Viral TikTok Reference
1. Source from **TikTok** (`Top liked` everyday viral dance trends — NOT random YouTube amateurs and NOT complex pro studio choreographies that viewers don't recognize).
2. **Hard reference requirements:**
   - **Native `9:16` vertical** (`720×1280` or similar) — **NEVER** crop a `16:9` horizontal video into `9:16` (causes cramped zoom-in!).
   - **Full-body framing, ZERO bystanders, ZERO text overlays**, clean lighting, non-celebrity adult dancers (avoid celebrity close-ups or children/minors — those trigger Flow's prominent-person/minor policy filter even in Direct Edit!).
   - **Duration `<= 14.8s`** (Flow Direct Video Editor max is `15s`).
3. Download watermark-free via `yt-dlp` (keeps exact original viral TikTok audio):
   ```bash
   yt-dlp --no-playlist -o "ref_raw.%(ext)s" "https://www.tiktok.com/@<user>/video/<id>"
   ```
4. Convert to **silent H.264 `yuv420p`** (`-an`) for Flow upload AND extract a 5–6 frame contact sheet so your Step-1 prompt names every dancer's exact position & clothing:
   ```bash
   ffmpeg -y -i ref_raw.mp4 -t 14.5 -c:v libx264 -pix_fmt yuv420p -crf 18 -an REF_9x16_SILENT.mp4
   ffmpeg -y -i ref_raw.mp4 -t 14.5 -vf "fps=0.6,scale=270:480,tile=6x1" -frames:v 1 ref_frames.jpg
   ```
   *(Why silent H.264? YouTube/TikTok AV1 or >15s clips fail upload; clips with copyrighted music fail inside Flow with `"Audio generation failed"`!)*

---

## Step 1: Character Swap ONLY in Flow Direct Video Editor (`3 cr/s`)
1. Open Google Flow (`/u/5/`, project **`Animal Dance Lab`**, `1e10e7ca-356a-408f-b847-f32e9c297f8e`).
2. Confirm **Settings → Return silent videos** is **ON**.
3. Upload `REF_9x16_SILENT.mp4` via **Add ingredients → Upload media**, wait for `Processing...` to finish, then click the tile to open its **Direct Video Editor (`/edit/<id>`)**.
   - **CRITICAL:** ALWAYS use the **Direct Video Editor** (`"Make a direct edit with Omni 1.2 Flash (up to 15s)"`) — **NEVER** Flow Agent Chat!
4. **Lock the original background in Step 1** so 100% of Flow's spatial budget tracks exact limb, head, paw, and camera-cut motion.
5. **Exact winning Step-1 prompt template (verbatim structure from `feralfootwork/reels/02`):**
   > `Transform the [N] human dancers into [N] photorealistic fluffy [animals] standing upright on two hind legs ([map each dancer by position/clothing -> exact animal, e.g., center dancer in red becomes a fluffy orange tabby cat wearing tiny dark oval sunglasses, left dancer in blue becomes a fluffy black-and-white tuxedo cat wearing tiny dark sunglasses, right dancer in patterned hoodie becomes a fluffy gray tabby cat wearing tiny dark sunglasses]), with natural fluffy fur and no human clothes. Match every exact arm, paw, shoulder, head, and body dance move frame-for-frame at the exact same timing across all shots. Keep the exact original background, lighting, cuts, and camera motion identical.`
6. Wait ~90–120s, download **720p Original size**, and visually QA a 6-frame top-vs-bottom comparison sheet against `ref_raw.mp4` (`orig` top row, `V2` bottom row). **Every pose & cut must align cleanly before Step 2.**

---

## Step 2: Extremely Hyper-Realistic Raw iPhone Background Swap ONLY (`3 cr/s`)
1. In the **same `/edit/<id>` page**, verify **V2** (your clean Step-1 animal video — NOT V1 humans, NOT a failed V3!) is selected in the History strip.
2. **CRITICAL STYLE RULE (Owner 2026-12-16):** Background MUST look **EXTREMELY HYPER-REALISTIC — 100% unedited raw handheld iPhone footage in a mundane everyday real-world location**.
   - **DO USE:** ordinary quiet suburban concrete driveways, weathered wooden fences, real telephone poles & power lines, green yard bushes, plain pale overcast/afternoon sky, ordinary concrete sidewalks, empty strip-mall concrete parking lots at night under harsh white overhead streetlights + pitch-black sky (zero stars!), ordinary dim home hallways/kitchens, wet 2 AM gas-station concrete.
   - **NEVER USE:** stylized beaches, turquoise water, glowing clouds, starry skies, Milky Way, warm string lights, neon cyberpunk alleys, glossy CGI lighting, or anything that looks AI-generated!
   - **Match lighting direction & time-of-day** of each shot from V2 (daylight shot → daylight mundane location; night shot → pitch-black streetlight mundane location) so the animals' fur lighting and shadows blend seamlessly!
3. **Exact winning Step-2 prompt template (verbatim from `feralfootwork/reels/02`):**
   > `Keep the exact [N] dancing [animals] ([list each animal]), their exact fur, faces, [accessories], sizes, positions, and every single frame-for-frame dance movement and exact camera cut timing completely identical. Replace ONLY the background with an extremely hyper-realistic, unedited raw handheld iPhone video location: [on daylight shots: an ordinary quiet suburban concrete driveway and front sidewalk next to a weathered wooden fence, green bushes, ordinary utility pole, and plain pale blue late-afternoon sky with flat natural clouds; on night shots: an empty dimly lit concrete strip-mall parking lot at night under a plain pitch-black sky (zero stars, zero glow) lit by harsh real white overhead parking-lot streetlights and distant parked cars, with natural raw smartphone night grain and authentic shadows cast by the animals onto the concrete]. Real ungraded smartphone footage, slight natural lens imperfection, zero CGI or AI look, zero stylized lighting.`
4. Download **720p Original size**, build a 6-frame comparison sheet (`V2` top, `Step-2` bottom), and visually verify **ZERO AI-looking sky/lighting, ZERO animal morphs, and clean natural cast shadows**.
   - *(Known minor quirk: Flow can occasionally introduce a tiny split-second slowdown on dense second-section moves — watch the full video with audio to verify it feels clean.)*

---

## Step 3: Local GPU `1440×2560` Real-ESRGAN Upscale + Exact `1.00×` Original Audio Mux
1. Upscale the 720p Flow Step-2 output to crisp `1440×2560` on the local RTX 4070 Ti SUPER:
   ```bash
   ~/rifeenv/bin/python architecture/sr_upscale.py step2_raw720.mp4 step2_1440p_silent.mp4 --size 1440x2560
   ```
2. Mux the **EXACT original viral TikTok audio** back on at **`1.00×` speed** (zero stretching, Instagram-safe H.264 + AAC 48 kHz, `-16.5 LUFS`):
   ```bash
   ffmpeg -y -i step2_1440p_silent.mp4 -i ref_raw.mp4 \
     -map 0:v:0 -map 1:a:0 \
     -r 30 -c:v libx264 -pix_fmt yuv420p -crf 17 -maxrate 18M -bufsize 9M \
     -af "loudnorm=I=-16.5:TP=-1.5:LRA=11" -c:a aac -ar 48000 -b:a 192k \
     -shortest -movflags +faststart reel.mp4
   ```
3. Extract a sharp `1440×2560` cover frame (`cover.jpg`), verify with `ffprobe` (`1440×2560`, `h264`, `aac@48000Hz`, `< 22 Mbps`, `< 40 MB`), and **show the owner in the local preview gallery (`http://localhost:8780`) with sound BEFORE queuing or posting!**

---

## Credit Cost & Account Split
- **Cost per finished 100% original Reel:** **`6 cr/s`** (`3 cr/s` Step 1 + `3 cr/s` Step 2):
  - `8s` viral dance = **`48 credits`**
  - `11s` viral dance = **`66 credits`**
  - `14.5s` viral dance = **`87 credits`**
- **Owner-Locked Animal Cast & Sync Rules (2026-12-16):**
  - **Approved core cast (HIGHEST VIRALITY + AGILE LIMBS):** **baby cats (kittens), baby dogs (puppies — husky, golden retriever, corgi, etc.), baby raccoons, and baby rats/mice** (plus agile sleek cats/dogs/raccoons).
  - **NEVER cast stiff/barrel-bodied animals** (penguins, capybaras, etc.) whose flippers or stubby torsos cannot hit high arm snaps, arm crosses, or sharp beat accents — those look stiff and off-beat!
  - **Prefer clean viral HUMAN TikTok dances** over converting other creators' existing AI animal videos.
  - **Tailor every Step-1 & Step-2 prompt to that specific dance's signature beat moves:** Extract a 10–20 frame dense contact sheet of the reference BEFORE prompting, explicitly describe its signature hits (e.g., sharp chest arm-crosses, wide arm-flings, kicks, hops, cuts) in Step 1, and explicitly forbid Step 2 from softening or altering those limb motions!
- **Account lane split (never cross-post the same video):**
  - **`@feral.footwork`** (`10:30, 16:30 PT`): high-energy / hype / street baby cats, baby dogs, sleek cats, baby raccoons.
  - **`@offbeat.zoo`** (`13:00, 19:30 PT`): ultra-cute / chaotic / funny baby rats/mice, baby raccoons, baby puppies & kittens.
