# For each scene in a render: the speech end, then RMS/peak/ZCR in the clip's last 200 ms and the gap after it.
import sys, json, numpy as np, soundfile as sf
x, sr = sf.read(sys.argv[1]); x = x.mean(1) if x.ndim > 1 else x
secs = [s["seconds"] for s in json.load(open(sys.argv[2]))["scenes"]]
t = 0.0
def m(a, b):
    s = x[int(a*sr):int(b*sr)]
    zc = np.mean(np.abs(np.diff(np.sign(s))))/2*sr
    return f"rms {20*np.log10(np.sqrt((s**2).mean())+1e-9):6.1f} dB peak {20*np.log10(np.abs(s).max()+1e-9):6.1f} dB zcr {zc:5.0f}/s"
for i, sec in enumerate(secs):
    start = t + 10/30; end = start + sec; nxt = t + (10 + np.ceil(sec*30) + 18)/30
    print(f"scene {i+1}: clip end {end:6.2f}s | last 200 ms: {m(end-0.2, end)} | gap {end:.2f}-{nxt:.2f}: {m(end, nxt)}")
    t = nxt
print("whole file peak", f"{20*np.log10(np.abs(x).max()):.1f} dBFS")
