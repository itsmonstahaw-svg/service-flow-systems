"""Sound effects like v3b: whoosh on scene changes, C-major chime when chips/notifications land, click on cursor clicks.
Then mix with the voice normalised to v3b's loudness (-14 LUFS)."""
import json, numpy as np, subprocess, re
from scipy.signal import butter, sosfilt
SR = 48000; END = 206.4
meta = json.load(open('/home/claude/v4/scenes2.json'))
rng = np.random.default_rng(7)
def db(x): return 10 ** (x / 20)
def whoosh():
    n = int(0.55 * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    # sweep: split into chunks with moving bandpass centre 1.5k -> 6k -> 2.5k
    hop = 1200
    for i in range(0, n, hop):
        u = i / n; fc = 1300 + 3200 * np.sin(np.pi * min(1, u * 1.1)) ** 1.5
        sos = butter(2, [max(300, fc * 0.45), min(SR / 2 - 100, fc * 2.2)], 'bandpass', fs=SR, output='sos')
        seg = noise[max(0, i - 2000):i + hop]
        out[i:i + hop] = sosfilt(sos, seg)[-len(out[i:i + hop]):]
    env = np.where(t < 0.3, (t / 0.3) ** 2, np.exp(-(t - 0.3) / 0.07))
    w = out * env
    return w / np.sqrt(np.mean(w[int(.15 * SR):int(.4 * SR)] ** 2))  # unit RMS at the swell
def chime():
    n = int(1.4 * SR); t = np.arange(n) / SR
    y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in [(2093, 1.0, .45), (3136, .55, .35), (4186, .35, .25)])
    y *= np.minimum(1, t / .004)
    return y / np.max(np.abs(y))
def click():
    n = int(0.03 * SR); t = np.arange(n) / SR
    y = rng.standard_normal(n) * np.exp(-t / .004)
    y = sosfilt(butter(2, [1500, 9000], 'bandpass', fs=SR, output='sos'), y)
    return y / np.max(np.abs(y))
W, C, K = whoosh(), chime(), click()
track = np.zeros(int((END + 2) * SR))
def put(sig, t, gain):
    i = int(t * SR)
    if i < 0: sig = sig[-i:]; i = 0
    track[i:i + len(sig)] += sig[:len(track) - i] * gain
# levels relative to full scale; voice ends up ~-13.5 dB RMS
for sc in meta[1:]:
    put(W, sc["a"] - 0.3, db(-21))
last = -9
for sc in meta:
    for L in sc['layers']:
        if L.get('sfx') == 'ping' and L['t'] - last > 0.45:
            put(C, L['t'], db(-24)); last = L['t']
    for c in sc.get('clicks', []):
        put(K, c, db(-14))
track.astype(np.float32).tofile('/tmp/sfx.raw')
# voice gain to -14 LUFS
o = subprocess.run(['ffmpeg', '-nostats', '-i', '/home/claude/raw.mp4', '-t', str(END), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1]); g = -13.1 - I
print('voice LUFS', I, 'gain', round(g, 1))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/home/claude/raw.mp4', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '/tmp/sfx.raw',
                '-filter_complex', f'[0:a]aresample={SR},aformat=channel_layouts=mono,volume={g}dB[v];[v][1:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.8:level=false,aformat=channel_layouts=stereo[a]',
                '-map', '[a]', '-t', str(END), '-c:a', 'pcm_s16le', '/tmp/mix.wav'], check=True)
o = subprocess.run(['ffmpeg', '-nostats', '-i', '/tmp/mix.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
print('mix LUFS', re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1])
