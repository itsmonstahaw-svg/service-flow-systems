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

# ---------- scenes (per-layer animation, v3b style)
meta = json.load(open(f'{V}/scenes2.json'))
cache = {}
def load(fn):
    if fn not in cache:
        im = np.array(Image.open(fn).convert('RGBA'))
        a = im[..., 3]
        ys, xs = np.where(a > 0)
        if len(ys) == 0: cache[fn] = None
        else:
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            cache[fn] = (y0, x0, im[y0:y1, x0:x1, :3].astype(np.float32), im[y0:y1, x0:x1, 3:].astype(np.float32) / 255.0)
    return cache[fn]
for sc in meta:
    starts = {round(M['t'], 3) for M in sc['layers'] if M['anim'] == 'none'}
    for M in sc['layers']:
        M['_inst'] = M.get('out') is not None and round(M['out'], 3) in starts
pcache = {}
def loadpan(p):
    k = (p['img'], p['imgw'])
    if k not in pcache:
        im = Image.open(p['img']).convert('RGB')
        h = int(im.height * p['imgw'] / im.width)
        pcache[k] = np.array(im.resize((p['imgw'], h), Image.LANCZOS)).astype(np.float32)
    return pcache[k]
def blend(out, layer, op, dy=0):
    if layer is None or op <= 0.003: return
    y0, x0, rgb, a = layer
    y0 = y0 + dy
    h, w = a.shape[:2]
    ya, yb = max(0, y0), min(Hh, y0 + h)
    xa, xb = max(0, x0), min(W, x0 + w)
    if yb <= ya or xb <= xa: return
    sa = a[ya - y0:yb - y0, xa - x0:xb - x0] * op
    region = out[ya:yb, xa:xb].astype(np.float32)
    out[ya:yb, xa:xb] = (region * (1 - sa) + rgb[ya - y0:yb - y0, xa - x0:xb - x0] * sa).astype(np.uint8)
ease = lambda u: 1 - (1 - u) ** 3
def ease_io(u): return u * u * (3 - 2 * u)
def scene_layers(t):
    res = []
    for sc in meta:
        a, e = sc['a'], sc['e']
        if t < a - 0.01 or t > e + 0.3: continue
        sop = 1.0 if t <= e else max(0, 1 - (t - e) / 0.3)
        for L in sc['layers']:
            ti, to, an = L['t'], L.get('out'), L['anim']
            if t < ti - 1e-6: continue
            if to is not None and t >= to:
                if L['_inst'] or t >= to + 0.2: continue
                op_out = 1 - (t - to) / 0.2
            else: op_out = 1.0
            if an == 'none': op_in, dy = 1.0, 0
            elif an == 'fade': op_in, dy = min(1, (t - ti) / 0.3), 0
            else:
                u = min(1, (t - ti) / 0.38); op_in, dy = ease(u), int(26 * (1 - ease(u)))
            op = op_in * op_out * sop
            if op <= 0.003: continue
            if 'pan' in L:
                res.append(('pan', L['pan'], op, dy, t))
            else:
                res.append(('img', load(L['png']), op, dy, t))
    return res
CUR = None
def cursor_img():
    global CUR
    if CUR is None:
        im = Image.new('RGBA', (60, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        pts = [(4, 4), (4, 52), (17, 40), (27, 62), (36, 58), (26, 37), (43, 37)]
        d.polygon([(x + 2, y + 3) for x, y in pts], fill=(0, 0, 0, 90))
        d.polygon(pts, fill=(255, 255, 255, 255), outline=(10, 10, 10, 255))
        d.line(pts + [pts[0]], fill=(10, 10, 10, 255), width=3)
        arr = np.array(im); CUR = (arr[..., :3].astype(np.float32), arr[..., 3:].astype(np.float32) / 255)
    return CUR
def draw_cursor(out, t):
    for sc in meta:
        kf = sc.get('cursor') or []
        if not kf or t < kf[0][0] or t > kf[-1][0]: continue
        if t > sc['e'] + 0.01: continue
        for i in range(len(kf) - 1):
            if kf[i][0] <= t <= kf[i + 1][0]:
                u = ease_io((t - kf[i][0]) / max(1e-6, kf[i + 1][0] - kf[i][0]))
                x = kf[i][1] + (kf[i + 1][1] - kf[i][1]) * u; y = kf[i][2] + (kf[i + 1][2] - kf[i][2]) * u
                break
        op = min(1, (t - kf[0][0]) / 0.3)
        for c in sc.get('clicks', []):
            if c <= t <= c + 0.6:
                u = (t - c) / 0.6
                r = int(18 + 34 * u)
                ring = np.zeros((Hh, W), np.uint8)
                cv2.circle(ring, (int(x), int(y)), r, 255, 5, cv2.LINE_AA)
                al = (ring.astype(np.float32) / 255 * (1 - u))[..., None]
                out[:] = (out * (1 - al) + np.array([246, 195, 67], np.float32) * al).astype(np.uint8)
        rgb, a = cursor_img()
        blend(out, (int(y) - 4, int(x) - 4, rgb, a), op)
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
    for kind, L, op, dy, tt in scene_layers(t):
        if kind == 'img': blend(out, L, op, dy)
        else:
            src = loadpan(L)
            u = min(1, max(0, (tt - L['t0']) / (L['t1'] - L['t0']))); u = ease_io(u)
            off = int(L['y0'] + (L['y1'] - L['y0']) * u)
            crop = src[off:off + L['h'], :L['w']]
            hh = crop.shape[0]
            y0 = L['y'] + dy
            reg = out[y0:y0 + hh, L['x']:L['x'] + L['w']].astype(np.float32)
            out[y0:y0 + hh, L['x']:L['x'] + L['w']] = (reg * (1 - op) + crop * op).astype(np.uint8)
    draw_cursor(out, t)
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
