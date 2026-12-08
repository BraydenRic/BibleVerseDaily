"""Measure where a real Reel cuts, in song time.

    python neverplaces/tools/refcuts.py <reel_video.mp4> <reel_audio.mp4> <our_song.m4a>

Aligns the Reel's audio to our song file (onset cross-correlation; a score
near 0.9 means the same audio), finds frame jumps (cuts) in the video and
prints them in Reel time and song time. Used for Slowed (2026-12-07); see
neverplaces/WALKER.md. Get the two files from the Reel page's
performance entries (cdninstagram URLs without byte ranges).
"""
import subprocess, sys, numpy as np
from scipy.signal import fftconvolve
def env(p):
    raw=subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","1","-ar","8000","-f","s16le","-"],capture_output=True,check=True).stdout
    x=np.frombuffer(raw,np.int16).astype(float); fr=x[:len(x)//80*80].reshape(-1,80)
    S=np.log1p(np.abs(np.fft.rfft(fr*np.hanning(80),axis=1)))
    f=np.maximum(0,np.diff(S,axis=0)).sum(1); return (f-f.mean())/f.std()
v,a,song=sys.argv[1:4]
A,B=env(a),env(song)
c=fftconvolve(B,A[::-1]); i=c.argmax(); lag=(i-(len(A)-1))/100
print(f"reel t=0 is song t={lag:.2f}s score {c.max()/len(A):.2f}")
raw=subprocess.run(["ffmpeg","-v","error","-i",v,"-vf","scale=96:120,format=gray","-f","rawvideo","-"],capture_output=True,check=True).stdout
fps=eval(subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=r_frame_rate","-of","csv=p=0",v],capture_output=True,text=True).stdout.strip())
fr=np.frombuffer(raw,np.uint8).reshape(-1,120,96).astype(float)
d=np.abs(np.diff(fr,axis=0)).mean((1,2)); med=np.median(d)
idx=[k+1 for k in range(len(d)) if d[k]>max(5*med,5) and d[k]>=d[max(0,k-3):k+4].max()]
print("fps",fps,"frames",len(fr))
print("cuts reel :", [round(k/fps,2) for k in idx])
print("cuts song :", [round(k/fps+lag,2) for k in idx])
