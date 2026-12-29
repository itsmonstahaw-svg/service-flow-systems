"""Compositor: bg + scene states (fade/slide) + webcam bubble + word captions + progress bar -> ffmpeg."""
import json, sys, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
W, Hh, FPS = 1920, 1080, 30
V = '/home/claude/v4'
RAW = '/home/claude/raw.mp4'
END = 206.4

# ---------- background (v3b look: deep navy, blue bloom centre-right, warm glow top-right)
yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
base = np.array([6, 15, 38], np.float32)
def blob(cx, cy, r, col, k):
    d = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))
    return d[..., None] * np.array(col, np.float32) * k
bg = base + blob(1180, 360, 520, [30, 45, 70], 1.0) + blob(1500, 70, 260, [60, 40, 20], 0.9) + blob(980, 0, 700, [12, 18, 28], 1.0)
BG = np.clip(bg, 0, 255).astype(np.uint8)

# ---------- scenes
meta = json.load(open(f'{V}/scenes.json'))
cache = {}
def load(fn):
    if fn not in cache:
        im = np.array(Image.open(fn).convert('RGBA'))
        a = im[..., 3]
        ys, xs = np.where(a > 0)
        if len(ys) == 0:
            cache[fn] = None
        else:
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            cache[fn] = (y0, x0, im[y0:y1, x0:x1, :3].astype(np.float32), im[y0:y1, x0:x1, 3:].astype(np.float32) / 255.0)
    return cache[fn]

def blend(out, layer, op, dy=0):
    if layer is None or op <= 0.003: return
    y0, x0, rgb, a = layer
    y0 = y0 + dy
    h, w = a.shape[:2]
    ya, yb = max(0, y0), min(Hh, y0 + h)
    if yb <= ya: return
    sa = a[ya - y0:yb - y0] * op
    region = out[ya:yb, x0:x0 + w].astype(np.float32)
    out[ya:yb, x0:x0 + w] = (region * (1 - sa) + rgb[ya - y0:yb - y0] * sa).astype(np.uint8)

ease = lambda u: 1 - (1 - u) ** 3
def scene_layers(t):
    res = []
    for a, e, sts in meta:
        if t < a - 0.01 or t > e + 0.3: continue
        # entrance/exit
        u_in = min(1, max(0, (t - a) / 0.4)); u_out = min(1, max(0, (e + 0.3 - t) / 0.3)) if t > e else 1
        op = ease(u_in) * u_out; dy = int(28 * (1 - ease(u_in)))
        # current + previous state crossfade
        idx = max(i for i, (ts, _) in enumerate(sts) if ts <= t + 1e-6) if t >= sts[0][0] else 0
        ts, fn = sts[idx]
        cf = min(1, (t - ts) / 0.25) if idx > 0 else 1
        if idx > 0 and cf < 1: res.append((load(sts[idx - 1][1]), op * (1 - cf) + op * cf, dy))
        res.append((load(fn), op * (cf if idx > 0 else 1), dy))
    return res

# ---------- bubble (v3b: x58 y673, 345x365, white 5px border, radius 30)
BX, BY, BW, BH, BR = 58, 673, 345, 365, 30
mask = np.zeros((BH, BW), np.uint8)
cv2.rectangle(mask, (BR, 0), (BW - BR, BH), 255, -1); cv2.rectangle(mask, (0, BR), (BW, BH - BR), 255, -1)
for cx, cy in [(BR, BR), (BW - BR - 1, BR), (BR, BH - BR - 1), (BW - BR - 1, BH - BR - 1)]: cv2.circle(mask, (cx, cy), BR, 255, -1, cv2.LINE_AA)
inner = np.zeros_like(mask); IB = 5
cv2.rectangle(inner, (BR, IB), (BW - BR, BH - IB), 255, -1); cv2.rectangle(inner, (IB, BR), (BW - IB, BH - BR), 255, -1)
for cx, cy in [(BR, BR), (BW - BR - 1, BR), (BR, BH - BR - 1), (BW - BR - 1, BH - BR - 1)]: cv2.circle(inner, (cx, cy), BR - IB, 255, -1, cv2.LINE_AA)
MO = (mask.astype(np.float32) / 255)[..., None]; MI = (inner.astype(np.float32) / 255)[..., None]
# shadow
SH = cv2.GaussianBlur(mask, (0, 0), 14).astype(np.float32) / 255 * 0.55
CROP = 'crop=860:910:550:60,scale=345:365'
IW, IH = BW, BH

# ---------- captions: word timings, chunked, word-by-word reveal, keywords yellow
words = json.load(open(f'{V}/words.json'))
fix = {'Serviceflow': 'Service Flow', 'break': 'brake', 'chain': 'change'}
ws = []
i = 0
while i < len(words):
    s, e, w = words[i]
    w = fix.get(w, w)
    if i + 1 < len(words) and words[i + 1][2].startswith('-'):  # 40 -page, two -week
        w = w + words[i + 1][2]; e = words[i + 1][1]; i += 1
    if w == 'has' and i + 2 < len(words) and words[i + 1][2] == 'been' and words[i + 2][2] == 'on':
        w = 'explaining'; e = words[i + 2][1]; i += 2
    ws.append([s, e, w]); i += 1
KEY = {'michael', 'service', 'flow', 'systems', 'google', 'reviews', 'reviews,', '80', 'brendan', 'brendan.', "brendan's", '34', 'best', 'auto', 'repair', 'two', 'minutes', 'first', 'first.', 'photo', 'card', 'name', '100', 'four', 'weeks', 'five', 'stars', 'privately', 'good', 'rank', 'higher', 'calls', 'calls.', 'facebook', 'instagram', 'every', 'single', 'day', 'trust', 'call', 'missed', 'text', 'seconds', 'job', 'website', '40-page', 'service', 'brake', 'auburn', 'quote', 'form', 'chat', 'widget', 'phone', 'buried', 'mobile', 'app', 'lead', 'one', 'place', 'cracks', 'full', 'year', 'friends', 'family', 'ads', 'top', 'hvac', 'california', 'oil', 'change', 'new', 'york', 'handyman', 'ohio', 'mechanic', 'georgia', 'detailer', 'alabama', 'same', 'fix', 'leads', 'jobs', 'two-week', 'free', 'trial', 'contract', 'cancel', 'testimonials', 'proud', 'quick', 'business', 'happy', 'customers', 'real', 'work', 'low', 'losing', 'jobs'}
def iskey(w): return w.lower().strip('.,?!') in {k.strip('.,?!') for k in KEY}
chunks = []; cur = []
for k, (s, e, w) in enumerate(ws):
    gap = s - cur[-1][1] if cur else 0
    if cur and (len(cur) >= 3 or gap > 0.45 or cur[-1][2][-1] in '.,?!'):
        chunks.append(cur); cur = []
    cur.append([s, e, w])
if cur: chunks.append(cur)
FONT = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 60)
cap_cache = {}
def cap_img(ci, n):
    key = (ci, n)
    if key in cap_cache: return cap_cache[key]
    toks = chunks[ci][:n]
    sp = FONT.getlength(' ')
    widths = [FONT.getlength(t[2]) for t in toks]
    tw = int(sum(widths) + sp * (len(toks) - 1)) + 40
    im = Image.new('RGBA', (tw, 110), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 20
    for t, wd in zip(toks, widths):
        col = (246, 195, 67, 255) if iskey(t[2]) else (255, 255, 255, 255)
        d.text((x + 3, 23), t[2], font=FONT, fill=(0, 0, 0, 150))
        d.text((x, 20), t[2], font=FONT, fill=col)
        x += wd + sp
    arr = np.array(im)
    res = ((1005 - 70), int(960 - tw / 2 + 0), arr[..., :3].astype(np.float32), arr[..., 3:].astype(np.float32) / 255)
    cap_cache[key] = res
    return res
def caption(t):
    for ci, ch in enumerate(chunks):
        nxt = chunks[ci + 1][0][0] if ci + 1 < len(chunks) else ch[-1][1] + 0.6
        if ch[0][0] - 0.02 <= t < min(nxt, ch[-1][1] + 0.7):
            n = sum(1 for w in ch if w[0] <= t + 0.02)
            return cap_img(ci, max(1, n))
    return None

def frame(t, cam):
    out = BG.copy()
    for layer, op, dy in scene_layers(t):
        blend(out, layer, op, dy)
    # bubble: shadow, white border, video
    r = out[BY + 8:BY + 8 + BH, BX:BX + BW].astype(np.float32)
    out[BY + 8:BY + 8 + BH, BX:BX + BW] = (r * (1 - SH[..., None])).astype(np.uint8)
    r = out[BY:BY + BH, BX:BX + BW].astype(np.float32)
    r = r * (1 - MO) + 255 * MO
    r = r * (1 - MI) + cam.astype(np.float32) * MI
    out[BY:BY + BH, BX:BX + BW] = r.astype(np.uint8)
    c = caption(t)
    if c is not None:
        y0, x0, rgb, a = c
        h, w = a.shape[:2]
        reg = out[y0:y0 + h, x0:x0 + w].astype(np.float32)
        out[y0:y0 + h, x0:x0 + w] = (reg * (1 - a) + rgb * a).astype(np.uint8)
    # progress bar
    pw = int(W * min(1, t / END))
    out[1074:1080, :] = (out[1074:1080, :] * 0.6).astype(np.uint8)
    out[1074:1080, :pw] = 235
    return out

def cam_reader(start=0.0):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(start), '-i', RAW, '-vf', CROP, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(IW * IH * 3)
        if len(b) < IW * IH * 3: break
        yield np.frombuffer(b, np.uint8).reshape(IH, IW, 3)

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for t in map(float, sys.argv[2:]):
            cam = next(cam_reader(t))
            Image.fromarray(frame(t, cam)).save(f'/tmp/still_{t}.jpg', quality=90)
    else:
        a, b, outfn = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{Hh}', '-r', str(FPS), '-i', '-',
                                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', outfn], stdin=subprocess.PIPE)
        n = int(round((b - a) * FPS))
        cams = cam_reader(a)
        for k in range(n):
            t = a + k / FPS
            try: cam = next(cams)
            except StopIteration: pass
            enc.stdin.write(frame(t, cam).tobytes())
        enc.stdin.close(); enc.wait()
        print('done', outfn, enc.returncode)
