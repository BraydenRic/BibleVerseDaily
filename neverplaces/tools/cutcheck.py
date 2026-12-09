"""Timing check for beat-cut Reels (never.places, 2026-12-08).

    python neverplaces/tools/cutcheck.py <reel.mp4> <chart.png>

Finds the cuts in the RENDERED video by frame difference (not from the
config, so the check isn't circular), prints each cut with the nearest audio
peak, and draws the cuts (red) over the file's own audio envelope. A cut is
on the beat when its peak is within ~0.05 s. Needs numpy + matplotlib.
"""
import sys, subprocess, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
vid, out = sys.argv[1], sys.argv[2]
raw = subprocess.run(['ffmpeg','-v','error','-i',vid,'-vf','scale=108:192','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
fr = np.frombuffer(raw,np.uint8).reshape(-1,192,108).astype(np.float32)
d = np.abs(np.diff(fr,axis=0)).mean((1,2))
cuts = [(i+1)/30 for i in np.where(d > max(12, np.median(d)*5))[0]]
a = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',vid,'-ac','1','-ar','22050','-f','f32le','-'],capture_output=True).stdout,np.float32)
hop=220; n=len(a)//hop; env=np.sqrt((a[:n*hop].reshape(n,hop)**2).mean(1)); t=np.arange(n)*hop/22050
fig,ax=plt.subplots(figsize=(14,3.6)); ax.plot(t,env,color='#555',lw=0.8)
for c in cuts: ax.axvline(c,color='#d33',lw=1.2)
ax.set_xlim(6,t[-1]); ax.set_xlabel('Reel time (s)'); ax.set_title(f'{vid}: video cuts (red, found in the video) over its audio')
fig.tight_layout(); fig.savefig(out,dpi=110)
print('cuts:', ' '.join(f'{c:.2f}' for c in cuts))
for c in cuts:
    w=(t>c-0.15)&(t<c+0.15); print(f'  cut {c:.2f}: audio peak at {t[w][np.argmax(env[w])]:.2f}')
