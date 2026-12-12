# Marble music (test, started 2026-12-11)

Reels like @satisfy3dverse / @marvinblend: a marble bounces from key to key and
every hit plays one note of a melody. Research and why: `docs/growth-plan.md`
→ Idea 13. User asked for a first test on **"Me Rehúso" (Danny Ocean)**
(2026-12-11). Famous melodies are copyrighted compositions: fine for a test,
think twice before an account is built on them.

## Tools (all on this PC)

- **Blender 4.5** (Windows): `/mnt/c/Program Files/Blender Foundation/Blender 4.5/blender.exe`,
  driven from WSL; Windows paths via `wslpath -w` (UNC `\\wsl.localhost\Ubuntu\...` works).
- **Marble Studio (free edition) by Qik3D** v1.0.1, GPL-3.0. Got from
  Superhive (the user's free Superhive account, order $0, 2026-12-11; no card).
  Code read before installing: plain Python, no network calls (only a help
  link opens a browser), no scripts inside its .blend, CC0 HDRI from Poly
  Haven. Installed headless:
  `blender.exe --command extension install-file -r user_default -e C:\...\marble_studio_1.0.1.zip`
  (id `marble_studio_qik3d`). Free edition = bars as keys, plain wall, key
  colours by hand. Pro ($99) adds own models as keys (bells, ducks...), tracks,
  palettes, wall images, own marble: needed for the satisfy3dverse look.

## Steps (what worked)

1. **Melody → MIDI.** No free MIDI for most pop songs. Hooktheory TheoryTab
   has the melody note by note; its page loads public JSON from
   `https://www.hooktheory.com/v1/songs/public/<id>?fields=ID,xmlData,song,jsonData`
   (the id shows in the page's network requests). `jsonData.notes` =
   `{sd, beat, octave, duration, isRest}` in the song's key. Saved as
   `<song>/notes.json`, then `python3 marble/hooktheory_to_midi.py <song>/notes.json <song>/melody.mid`.
2. **Sound.** `python3 marble/synth_notes.py <song>/melody.mid <song>/melody.wav`
   (own bell/vibraphone synth: inharmonic partials + decay, small stereo room;
   no samples, no licences). Marble Studio imports `melody.wav` automatically
   because it has the MIDI's name and folder.
3. **Course.** `blender.exe -b --python marble/make_course.py -- <song dir (Windows path)> [FPS_30]`
   → empty scene, 1080x1920, `scene.mms.frame_rate = "FPS_30"` (must be set
   before Generate), `bpy.ops.mms.generate_course(filepath=melody.mid)`,
   saves `<song>/course.blend`. Me Rehúso: 73 keys, frames 37-567, course
   check clean, EEVEE raytracing on (glass marble), HDRI world.
4. **Render.** `blender.exe -b <song>/course.blend --python marble/render_course.py -- OUT.mp4`
   (FFmpeg H.264 + AAC from the sequencer audio). EEVEE ~0.6 s/frame at
   1080x1920 on the RTX 4070 Ti Super.

Look of the free edition (first stills): glass marble, coloured bars on posts
(orange / red / pink / slate), beige wall, camera following top-down-ish.
Clean but plainer than satisfy3dverse (their keys are themed objects).

## Test 1 result (2026-12-11): "Me Rehúso"

Rendered in 3.5 min: 1080x1920, 531 frames, 17.7 s, H.264 + AAC (the
`MMS_Song` strip sits at frame 37 = the first note). **Sync checked**: at
every note time the marble is on a key, between notes it is in the air.
Copy for the user: Downloads "MARBLE TEST - me rehuso.mp4" (delete after
review). Waiting for the user's verdict.

## Test 2 (2026-12-11): all instruments, HD, smooth

User on test 1: "not a bad start … a little bland … could be more HD and
smooth … can we add other instruments … the trumpet … all the different
instruments."
- **Arrangement**: `marble/build_arrangement.py <dir> <chorus notes.json>`
  builds `arrangement.mid` from Hooktheory's Intro (id yvmrLDazxOW: the hook
  + tresillo chord stabs) and Chorus (kwxAQzrLxKG): intro beats 1-16 then
  the chorus = 27.4 s. Tracks: trumpet lead (GM 56), electric-piano chord
  stabs in the 3-3-2 rhythm (GM 4), synth bass on the same rhythm (GM 38),
  dembow drums (kick every beat, snare/clap on the "a", soft hats).
  `melody.mid` (what the marble plays) = the lead **plus the intro chord
  stabs**, because the hook alone hits once per 2 beats (too sparse; the
  first v2 stills looked empty). 107 hits.
- **Sound**: FluidR3_GM soundfont (MIT; from Ubuntu's fluid-soundfont-gm
  package via `apt-get download` + `dpkg-deb -x` into `~/sf2`, no sudo) +
  fluidsynth from conda-forge (`~/fsenv`):
  `~/fsenv/bin/fluidsynth -ni -g 0.7 -r 48000 -F mix_raw.wav ~/sf2/x/usr/share/sounds/sf2/FluidR3_GM.sf2 arrangement.mid`,
  then `ffmpeg -af loudnorm=I=-14:TP=-1.5` → `melody.wav`.
- **HD + smooth**: `make_course.py <dir> FPS_60` now renders 1440x2560,
  60 fps, EEVEE 128 samples, motion blur, AgX "Punchy" look, exposure
  +0.45; wall bright lilac, keys in a saturated candy palette (set through
  each key's `MMS_KeyColor` + the wall material's Base Color). First pass
  with soft pastels was washed out by the HDRI (wall read beige-grey).
