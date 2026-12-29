"""Sound effects = the exact sounds from the old VSL (v3b), cut out of sfs-vsl-v3b.mp4 (see sfx/):
  whoosh  - v3b 0.00s (before the voice), scene changes and big elements (phones, browsers, headlines, name tag)
  ping    - v3b's bloop + chime (31 copies averaged): every card / chip / element that pops in
  twinkle - v3b's sparkle (award, + more jobs, Ads switched on, Different trades, Book a call)
  tick    - v3b's tick (10 copies averaged): Sent ticks, Booked flips, list items, counter
  key     - 12 real keystrokes from v3b's search typing, picked at random per letter
  pop     - v3b 23.81 (headline "how we did it")
  climb   - v3b 31.03 (row climbing to #1)
  click   - v3b 160.50 (cursor click)
Levels = the same peak levels as in v3b. Voice at v3b loudness (-14 LUFS)."""
import json, numpy as np, subprocess, re
from scipy.io import wavfile
SR = 48000; END = 206.4; D = '/home/claude/v4'
meta = json.load(open(f'{D}/scenes2.json'))
LV = json.load(open(f'{D}/sfx/levels.json'))
def load(n):
    r, x = wavfile.read(f'{D}/sfx/{n}_v3b.wav'); x = x.astype(np.float64)
    return x / np.abs(x).max() * LV[n]
S = {n: load(n) for n in ['whoosh', 'ping', 'twinkle', 'tick', 'pop', 'climb', 'click']}
KEYS = np.load(f'{D}/sfx/keys_v3b.npy') * LV['key']
LEAD = dict(whoosh=0.23, ping=0.02, twinkle=0.05, tick=0.01, key=0.006, pop=0.003, climb=0.02, click=0.005)
rng = np.random.default_rng(3)
track = np.zeros(int((END + 2) * SR))
def put(sig, t):
    i = int(round(t * SR))
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), len(track) - i); track[i:i + n] += sig[:n]
ev = [(0.23, 'whoosh')] + [(sc['a'], 'whoosh') for sc in meta[1:]]
for sc in meta:
    for L in sc['layers']:
        if L.get('sfx'): ev.append((L['t'], L['sfx']))
    for c in sc.get('clicks', []): ev.append((c, 'click'))
ev.sort()
BIG = [t for t, k in ev if k in ('whoosh', 'twinkle')]
last = {}; used = []; gap = dict(whoosh=0.7, ping=0.22, twinkle=0.5, tick=0.12, key=0.03, pop=0.2, climb=0.5, click=0.2)
for t, k in ev:
    if t - last.get(k, -9) < gap[k]: continue
    if k == 'ping' and any(abs(t - u) < 0.2 for u in BIG): continue
    last[k] = t; used.append((t, k))
    put(KEYS[rng.integers(len(KEYS))] if k == 'key' else S[k], t - LEAD[k])
from collections import Counter
print('sounds placed:', dict(Counter(k for _, k in used)))
print('first 40s:', [(round(t, 2), k) for t, k in used if t < 40])
track.astype(np.float32).tofile('/tmp/sfx.raw')
o = subprocess.run(['ffmpeg', '-nostats', '-i', '/home/claude/raw.mp4', '-t', str(END), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1]); g = -12.8 - I
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/home/claude/raw.mp4', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '/tmp/sfx.raw',
                '-filter_complex', f'[0:a]aresample={SR},aformat=channel_layouts=mono,volume={g}dB[v];[v][1:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.8:level=false,aformat=channel_layouts=stereo[a]',
                '-map', '[a]', '-t', str(END), '-c:a', 'pcm_s16le', '/tmp/mix.wav'], check=True)
o = subprocess.run(['ffmpeg', '-nostats', '-i', '/tmp/mix.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
print('mix LUFS', re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1], '(v3b: -14.1)')
