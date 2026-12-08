# never.places sounds

Every file here is a ~30 s Instagram clip (library tracks: the `<audio>` src
on the Instagram audio page; "Original audio": the Graph API audio node's
`download_url`, see `docs/growth-plan.md`). Timings for the walker format are
in `neverplaces/WALKER.md`.

## Approved and used

| File | Song | Instagram audio | Notes |
|---|---|---|---|
| sleeping-city-aura.m4a | EZ TUNZ, "Sleeping city (Aura Version)" | 4444426962478085 (654 Reels) | Reel 01 (posted) |
| sleeping-city-speedup.m4a | EZ TUNZ, "Sleeping city (Speed Up)" | 4475267399361341 | timed, approved |
| sleeping-city-slowed.m4a | EZ TUNZ, "Sleeping city (Slowed)" | 1540214323837006 | timed (3rd try), approved |
| sleeping-city-piano.m4a | piano cover, @pianokiwis_tutorial | 29406512398968220 | "niche", timed, approved |
| shader.m4a | endervibe.3567 original audio | 28730792313196495 | "fire, keep in mind" |

## Focus set for the next Reels (user's picks, 2026-12-07)

From the audio sweep (`docs/style-library.md`, "Audio + format sweep"):

| File | Song | Instagram audio | Length | Where it's proven |
|---|---|---|---|---|
| predmet-peace.m4a | Original audio, @predmet_ai ("Peace") | 29575166765455068 (465 Reels) | 11.1 s | predmet_ai "Peace" 24.6M views |
| ranksss-art-break.m4a | Original audio, @rank.sss | 30412664744990701 (623 Reels) | 11.7 s | rank.sss "A little art break" 7.6M |
| agiaayush-village.m4a | Original audio, @agiaayush.arts | 40589343460681478 (1.5K Reels) | 17.3 s | agiaayush "Village Edition" 1.2M + "Peace" 488K |
| snowman-sia.m4a | Sia, "Snowman" (library) | 1784395118303524 (**1.5M Reels**) | 30 s | the user's pick; December |
| snowman-slowed-lecus.m4a | slowed Snowman, original audio @lecus_edits | 29331780309779404 (1.8K Reels) | 24 s | alternative to the library version |
| 7-weeks-3-days.m4a | "7 Weeks & 3 Days" (Instagram credits Yungatita; elsewhere schwinn.) | 329230544626765 (11K Reels) | 30 s | the user's pick from Spotify |

Mute risk: Snowman is a major-label song (Sia): building it into the file
may get it muted; the first post with it is the test (or add the sound in
the app by hand). The three "Original audio" re-uploads are the kind that has
worked (Soft Spots' "Let Go"). Short clips (11 s) suit one-shot Reels.

## Snowman, 8D / headphone versions (2026-12-07)

The user found the plain and slowed Snowman "mid" and asked for "an 8D crazy
one". Instagram's catalog has no 8D Snowman (only sped-up/remix uploads), so:

| File | What | Source |
|---|---|---|
| snowman-8d-jeevanraj.m4a | "8d sound track", original audio @jeevanraj___ (matches Snowman 0.62) | 29200113686352111 |
| snowman-edit-earphones.m4a | "Snowman (Audio Edited By Me)", "Earphones recommended", @yourbunnyguy | 568598552763601 |
| snowman-edit-meh.m4a | "audio fvcked by meh :)", @excruciatingnights | 863527224864029 |
| snowman-8d-ours.m4a | **our own 8D**: library Snowman + slow auto-pan circling the head (apulsator 0.125 Hz, depth 0.9), triple echo reverb, wider stereo, limiter | made with ffmpeg |
| snowman-8d-slowed-ours.m4a | our 8D, slowed to 0.88x (pitch down), longer reverb (0.1 Hz pan) | made with ffmpeg |

Our 8D recipe (rebuild with a different song the same way):

    ffmpeg -i in.m4a -af "apulsator=mode=sine:hz=0.125:amount=0.9:width=1,aecho=0.8:0.6:70|140|210:0.30|0.22|0.15,extrastereo=m=1.6,highpass=f=40,alimiter=limit=0.89" -ar 48000 -c:a aac -b:a 192k out-8d.m4a
    # slowed: put asetrate=44100*0.88,aresample=48000, first; hz=0.1; echoes 90|180|270:0.35|0.25|0.18

Still Sia's recording underneath: the mute risk stays (test on the first post).
