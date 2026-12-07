"""Measure where a sound's scene changes should go (its hits), for sounds.json.

    python -m endlessplace.beats endlessplace/sounds/<file>.m4a

Prints the tempo, the strongest onsets overall and in the bass (<200 Hz),
and loudness per second. For the approved sounds, cuts sit on the deep BASS
hits, every 8 beats (main: 0.012/3.622/7.245/10.879 s; heavens:
0.035/3.437/6.827/10.228 s). Cutting on the loudest full-range onsets put
the dropped sped-up sound off. Confirm the result with a test render by ear.
"""
import sys, subprocess, numpy as np
from scipy.signal import find_peaks, stft
def load(path, sr=22050):
    raw=subprocess.run(["ffmpeg","-v","error","-i",path,"-ac","1","-ar",str(sr),"-f","f32le","-"],capture_output=True,check=True).stdout
    return np.frombuffer(raw,np.float32), sr
for path in sys.argv[1:]:
    y,sr=load(path); hop=256
    f,t,Z=stft(y,sr,nperseg=2048,noverlap=2048-hop); S=np.abs(Z)
    logS=np.log1p(100*S)
    flux=np.maximum(0,np.diff(logS,axis=1)).sum(axis=0); flux=np.concatenate([[0],flux])
    low=f<200; lflux=np.maximum(0,np.diff(logS[low],axis=1)).sum(axis=0); lflux=np.concatenate([[0],lflux])
    rms=np.sqrt((S**2).mean(axis=0))
    def peaks(x,n):
        x=(x-np.median(x))/(np.percentile(x,99)-np.median(x)+1e-9)
        p,pr=find_peaks(x,distance=int(0.35*sr/hop),prominence=0.25)
        top=p[np.argsort(pr['prominences'])[::-1][:n]]
        return sorted((round(t[i],3), round(float(x[i]),2)) for i in top)
    # tempo via autocorrelation of flux
    fl=flux-flux.mean(); ac=np.correlate(fl,fl,'full')[len(fl)-1:]
    lags=np.arange(len(ac))*hop/sr; m=(lags>0.3)&(lags<2.0)
    best=lags[m][np.argmax(ac[m])]
    print(f"== {path.split('/')[-1]}  dur={len(y)/sr:.2f}s  beat≈{best:.3f}s ({60/best:.1f} BPM)")
    print(" strongest onsets (all bands):", peaks(flux,16))
    print(" strongest onsets (bass <200Hz):", peaks(lflux,12))
    # loudness profile per second
    sec=[float(rms[(t>=i)&(t<i+1)].mean()) for i in range(int(len(y)/sr))]
    mx=max(sec); print(" loudness/sec:", [round(v/mx,2) for v in sec])
