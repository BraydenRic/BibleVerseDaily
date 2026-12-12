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
