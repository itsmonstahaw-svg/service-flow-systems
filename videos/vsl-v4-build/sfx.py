"""Sound effects = the exact sounds from the old VSL (v3b), cut out of sfs-vsl-v3b.mp4:
  sfx/whoosh_v3b.wav  (v3b 0.00-0.62s, before the voice starts)
  sfx/chime_v3b.wav   (v3b's two-note ding, 32 copies lined up and averaged so the voice cancels out)
  sfx/click_v3b.wav   (v3b 160.52s cursor click, in a pause)
Played at the same peak levels as in v3b, with the voice at v3b's loudness (-14 LUFS).
Where they play, same pattern as v3b: whoosh at the start, on every scene change and when a big element lands
(name tag, panels, phones, browsers, headlines); ding when a chip or notification lands; click on every cursor click."""
import json, numpy as np, subprocess, re
from scipy.io import wavfile
SR = 48000; END = 206.4; D = '/home/claude/v4'
meta = json.load(open(f'{D}/scenes2.json'))
def load(n, peak):
    r, x = wavfile.read(f'{D}/sfx/{n}_v3b.wav'); x = x.astype(np.float64)
    return x / np.abs(x).max() * peak
W = load('whoosh', 0.36); C = load('chime', 0.21); K = load('click', 0.58)
W_PEAK = 0.23  # whoosh is loudest 0.23s in
track = np.zeros(int((END + 2) * SR))
def put(sig, t):
    i = int(round(t * SR))
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), len(track) - i); track[i:i + n] += sig[:n]
wt = [0.23] + [sc['a'] for sc in meta[1:]] + [L['t'] for sc in meta for L in sc['layers'] if L.get('sfx') == 'whoosh' and L['t'] > 0.6]
WT = []
for t in sorted(wt):
    if not WT or t - WT[-1] >= 0.7: WT.append(t)
for t in WT: put(W, t - W_PEAK)
pings = []
for sc in meta:
    for L in sc['layers']:
        t = L['t']
        if L.get('sfx') == 'ping' and (not pings or t - pings[-1] > 0.45) and min(abs(t - w) for w in WT) > 0.25:
            pings.append(t)
for t in pings: put(C, t - 0.05)
clicks = [c for sc in meta for c in sc.get('clicks', [])]
for t in clicks: put(K, t - 0.005)
print('whooshes', len(WT), 'dings', len(pings), 'clicks', len(clicks))
print('first 12s whooshes', [round(t, 2) for t in WT if t < 12])
track.astype(np.float32).tofile('/tmp/sfx.raw')
o = subprocess.run(['ffmpeg', '-nostats', '-i', '/home/claude/raw.mp4', '-t', str(END), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1]); g = -12.8 - I
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/home/claude/raw.mp4', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '/tmp/sfx.raw',
                '-filter_complex', f'[0:a]aresample={SR},aformat=channel_layouts=mono,volume={g}dB[v];[v][1:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.8:level=false,aformat=channel_layouts=stereo[a]',
                '-map', '[a]', '-t', str(END), '-c:a', 'pcm_s16le', '/tmp/mix.wav'], check=True)
o = subprocess.run(['ffmpeg', '-nostats', '-i', '/tmp/mix.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
print('mix LUFS', re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1], '(v3b: -14.1)')
