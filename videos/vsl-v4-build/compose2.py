"""Compositor: bg + scene states (fade/slide) + webcam bubble + word captions + progress bar -> ffmpeg."""
import json, sys, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
W, Hh, FPS = 1920, 1080, 30
V = '/home/claude/v4'
RAW = '/home/claude/raw.mp4'
END = 206.4

# ---------- background (measured from v3b frames)
yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
base = np.array([5, 13, 36], np.float32)
blue = np.exp(-((xx - 1150) ** 2 / (2 * 700 ** 2) + (yy - 200) ** 2 / (2 * 480 ** 2)))[..., None] * np.array([8, 20, 40], np.float32)
warm = np.exp(-(((xx - 1480) ** 2 + (yy - 40) ** 2) / (2 * 300 ** 2)))[..., None] * np.array([60, 42, 26], np.float32)
BG = np.clip(base + blue + warm, 0, 255).astype(np.uint8)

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
            sc_ = 1.0
            if an == 'none': op_in, dy = 1.0, 0
            elif an == 'fade': op_in, dy = min(1, (t - ti) / 0.3), 0
            elif an == 'pop':
                u = min(1, (t - ti) / 0.35); op_in, dy = min(1, u * 2), 0
                sc_ = 0.82 + 0.18 * (1 - (1 - u) ** 3) + 0.04 * np.sin(np.pi * u)
            else:
                u = min(1, (t - ti) / 0.38); op_in, dy = ease(u), int(26 * (1 - ease(u)))
            dx = 0
            if L.get('move'):
                m0, m1, x0, y0, x1, y1 = L['move']
                u = ease_io(min(1, max(0, (t - m0) / (m1 - m0))))
                dx = int(x0 + (x1 - x0) * u); dy += int(y0 + (y1 - y0) * u)
            op = op_in * op_out * sop
            if L.get('pulse'):
                f, ph = L['pulse']; op *= 0.45 + 0.55 * (0.5 + 0.5 * np.sin(2 * np.pi * f * (t - ti) + ph))
            if op <= 0.003: continue
            if 'pan' in L: res.append(('pan', L['pan'], op, dy, t, 0, 1))
            elif 'fx' in L: res.append(('fx', L['fx'], op, dy, t, 0, 1))
            else: res.append(('img', load(L['png']), op, dy, t, dx, sc_))
    return res
scache = {}
def scaled(layer, s):
    k = (id(layer), round(s, 3))
    if k not in scache:
        y0, x0, rgb, a = layer
        h, w = a.shape[:2]; nh, nw = max(1, int(h * s)), max(1, int(w * s))
        r2 = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
        a2 = cv2.resize(a[..., 0], (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)[..., None]
        scache[k] = (int(y0 + (h - nh) / 2), int(x0 + (w - nw) / 2), r2, a2)
        if len(scache) > 400: scache.clear()
    return scache[k]
def draw_fx(out, F, op, t):
    if F['type'] == 'sheen':
        x, y, w, h = F['rect']; t0, t1 = F['t0'], F['t1']
        if not (t0 <= t <= t1): return
        u = (t - t0) / (t1 - t0); u = ease_io(u)
        reg = out[y:y + h, x:x + w].astype(np.float32)
        yy_, xx_ = np.mgrid[0:h, 0:w].astype(np.float32)
        pos = -260 + (w + 520) * u
        d = (xx_ + (yy_ - h / 2) * 0.32) - pos
        band = np.clip(1 - np.abs(d) / 95, 0, 1) ** 1.3 * 0.42 + np.clip(1 - np.abs(d - 120) / 25, 0, 1) * 0.18
        al = (band * op)[..., None]
        if F.get('mask') is not None:
            pass
        out[y:y + h, x:x + w] = (reg * (1 - al) + 255 * al).astype(np.uint8)
    elif F['type'] == 'ring':
        cx, cy, r, th = F['cx'], F['cy'], F['r'], F['th']
        u = ease_io(min(1, max(0, (t - F['t0']) / (F['t1'] - F['t0']))))
        if u <= 0: return
        m = np.zeros((2 * r + 2 * th, 2 * r + 2 * th), np.uint8)
        c0 = r + th
        cv2.ellipse(m, (c0, c0), (r, r), -90, 0, 360 * u, 255, th, cv2.LINE_AA)
        x0, y0 = cx - c0, cy - c0
        al = (m.astype(np.float32) / 255 * op)[..., None]
        reg = out[y0:y0 + m.shape[0], x0:x0 + m.shape[1]].astype(np.float32)
        out[y0:y0 + m.shape[0], x0:x0 + m.shape[1]] = (reg * (1 - al) + np.array(F['color'], np.float32) * al).astype(np.uint8)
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
                out[:] = (out * (1 - al) + np.array([243, 178, 0], np.float32) * al).astype(np.uint8)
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
KEY = {'michael', 'service', 'flow', 'systems', 'google', 'reviews', 'reviews,', '80', 'brendan', 'brendan.', "brendan's", '34', 'best', 'auto', 'repair', 'two', 'minutes', 'first', 'first.', 'photo', 'card', 'name', '100', 'four', 'weeks', 'five', 'stars', 'privately', 'good', 'rank', 'higher', 'calls', 'calls.', 'facebook', 'instagram', 'every', 'single', 'day', 'trust', 'call', 'missed', 'text', 'seconds', 'job', 'website', '40-page', 'service', 'brake', 'auburn', 'quote', 'form', 'chat', 'widget', 'phone', 'buried', 'mobile', 'app', 'lead', 'one', 'place', 'cracks', 'full', 'year', 'friends', 'family', 'ads', 'top', 'hvac', 'california', 'oil', 'change', 'new', 'york', 'handyman', 'ohio', 'mechanic', 'georgia', 'detailer', 'alabama', 'same', 'fix', 'leads', 'jobs', 'two-week', 'free', 'trial', 'contract', 'cancel', 'testimonials', 'proud', 'quick', 'business', 'happy', 'customers', 'real', 'work', 'low', 'revenue', 'losing', 'jobs'}
def iskey(w): return w.lower().strip('.,?!') in {k.strip('.,?!') for k in KEY}
chunks = []; cur = []
for k, (s, e, w) in enumerate(ws):
    gap = s - cur[-1][1] if cur else 0
    if cur and (len(cur) >= 3 or gap > 0.45 or cur[-1][2][-1] in '.,?!'):
        chunks.append(cur); cur = []
    cur.append([s, e, w])
if cur: chunks.append(cur)
FONT = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 50)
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
        col = (240, 176, 4, 255) if iskey(t[2]) else (255, 255, 255, 255)
        d.text((x + 3, 23), t[2], font=FONT, fill=(0, 0, 0, 150))
        d.text((x, 20), t[2], font=FONT, fill=col)
        x += wd + sp
    arr = np.array(im)
    res = (983 - 20 - FONT.getbbox('lb')[1], int(960 - tw / 2 + 0), arr[..., :3].astype(np.float32), arr[..., 3:].astype(np.float32) / 255)
    cap_cache[key] = res
    return res
def caption(t):
    for ci, ch in enumerate(chunks):
        nxt = chunks[ci + 1][0][0] if ci + 1 < len(chunks) else ch[-1][1] + 0.6
        if ch[0][0] - 0.02 <= t < min(nxt, ch[-1][1] + 0.7):
            n = sum(1 for w in ch if w[0] <= t + 0.02)
            return cap_img(ci, max(1, n))
    return None


# ---- chapter tab bar + scene shrink (content moved below the bar) ----
CHAPTERS = [("⭐ Reviews", 6.9), ("📣 Posting", 61.5), ("💬 Text back", 82.7), ("🌐 Website", 102.1),
            ("📱 Lead app", 131.24), ("🔁 12-month follow-up", 145.4), ("📢 Google Ads", 158.8), ("🚀 Get started", 169.8)]
TAB_ON = 28.0
SC, SY = 0.92, 66
SX = int((W - W * SC) / 2)
SW, SH_ = int(W * SC), int(Hh * SC)
_fm = np.zeros((SH_, SW), np.float32); _fm[:] = 1
for i in range(40):
    v = (i + 1) / 41
    _fm[i, :] = np.minimum(_fm[i, :], v); _fm[-1 - i, :] = np.minimum(_fm[-1 - i, :], v)
    _fm[:, i] = np.minimum(_fm[:, i], v); _fm[:, -1 - i] = np.minimum(_fm[:, -1 - i], v)
FEATHER = _fm[..., None]
TABF = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 22)
EMOJI = None
try:
    EMOJI = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
except Exception: pass
def _pill_img(label, active):
    em, txt = label.split(' ', 1)
    tw = int(TABF.getlength(txt)); ew = 24 if EMOJI else 0
    w, h = tw + ew + 40 + (8 if EMOJI else 0), 44
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if active:
        d.rounded_rectangle((0, 0, w - 1, h - 1), 22, fill=(240, 176, 4, 255))
        col = (16, 24, 40, 255)
    else:
        d.rounded_rectangle((0, 0, w - 1, h - 1), 22, fill=(255, 255, 255, 18), outline=(255, 255, 255, 40), width=1)
        col = (255, 255, 255, 170)
    x = 20
    if EMOJI:
        e = Image.new('RGBA', (140, 140), (0, 0, 0, 0)); ImageDraw.Draw(e).text((0, 0), em, font=EMOJI, embedded_color=True)
        bb = e.getbbox() or (0, 0, 136, 128); e = e.crop(bb).resize((22, 22), Image.LANCZOS)
        if not active: e.putalpha(Image.eval(e.getchannel('A'), lambda a: int(a * 0.7)))
        im.alpha_composite(e, (x, 11)); x += 30
    d.text((x, 10), txt, font=TABF, fill=col)
    return im
def _bar(active_i):
    ims = [_pill_img(l, i == active_i) for i, (l, _) in enumerate(CHAPTERS)]
    gap = 10; tw = sum(i.width for i in ims) + gap * (len(ims) - 1)
    bar = Image.new('RGBA', (tw + 24, 60), (0, 0, 0, 0)); d = ImageDraw.Draw(bar)
    d.rounded_rectangle((0, 0, tw + 23, 59), 30, fill=(8, 14, 32, 150), outline=(255, 255, 255, 28), width=1)
    x = 12
    for i in ims: bar.alpha_composite(i, (x, 8)); x += i.width + gap
    a = np.asarray(bar).astype(np.float32)
    return a[..., :3], a[..., 3:] / 255
BARS = [_bar(i) for i in range(len(CHAPTERS))]
BAR_Y = 12
def draw_tabs(out, t):
    if t < TAB_ON - 0.4: return
    fade = min(1, (t - (TAB_ON - 0.4)) / 0.4)
    ci = max(i for i, (_, a) in enumerate(CHAPTERS) if a <= max(t, TAB_ON))
    rgb, al = BARS[ci]
    ca = CHAPTERS[ci][1]
    if ci > 0 and t - ca < 0.3:
        u = (t - ca) / 0.3; prgb, pal = BARS[ci - 1]
        rgb = prgb * (1 - u) + rgb * u; al = pal * (1 - u) + al * u
    h, w = al.shape[:2]; x0 = (W - w) // 2
    reg = out[BAR_Y:BAR_Y + h, x0:x0 + w].astype(np.float32)
    a = al * fade
    out[BAR_Y:BAR_Y + h, x0:x0 + w] = (reg * (1 - a) + rgb * a).astype(np.uint8)

def frame(t, cam):
    out = BG.copy()
    for kind, L, op, dy, tt, dx, s_ in scene_layers(t):
        if kind == 'img':
            if L is None: continue
            if abs(s_ - 1) > 1e-3: L = scaled(L, s_)
            if dx: L = (L[0], L[1] + dx, L[2], L[3])
            blend(out, L, op, dy)
        elif kind == 'fx': draw_fx(out, L, op, tt)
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
    # shrink the scene so it sits under the chapter bar
    u = min(1.0, max(0.0, (t - (TAB_ON - 0.45)) / 0.45)); u = u * u * (3 - 2 * u)
    if u >= 1:
        sm = cv2.resize(out, (SW, SH_), interpolation=cv2.INTER_AREA).astype(np.float32)
        out = BG.copy()
        reg = out[SY:SY + SH_, SX:SX + SW].astype(np.float32)
        out[SY:SY + SH_, SX:SX + SW] = (reg * (1 - FEATHER) + sm * FEATHER).astype(np.uint8)
    elif u > 0:
        sc = 1 - (1 - SC) * u; sw, sh = int(W * sc), int(Hh * sc); sx, sy = (W - sw) // 2, int(SY * u)
        sm = cv2.resize(out, (sw, sh), interpolation=cv2.INTER_AREA).astype(np.float32)
        fm = cv2.resize(FEATHER[..., 0], (sw, sh))[..., None] if u > 0.05 else np.ones((sh, sw, 1), np.float32)
        out = BG.copy()
        reg = out[sy:sy + sh, sx:sx + sw].astype(np.float32)
        out[sy:sy + sh, sx:sx + sw] = (reg * (1 - fm) + sm * fm).astype(np.uint8)
    draw_tabs(out, t)
    # cutaway: hide the bubble while the re-recorded voiceover line plays (no lip sync)
    CA, CB, FD = 158.7, 165.15, 0.25
    k = 1.0
    if CA - FD < t < CB + FD: k = max(0.0, min(1.0, max((CA - t) / FD, (t - CB) / FD)))
    pre = out[BY:BY + BH + 8, BX:BX + BW].copy() if k < 1 else None
    # bubble: shadow, white border, video
    r = out[BY + 8:BY + 8 + BH, BX:BX + BW].astype(np.float32)
    out[BY + 8:BY + 8 + BH, BX:BX + BW] = (r * (1 - SH[..., None])).astype(np.uint8)
    r = out[BY:BY + BH, BX:BX + BW].astype(np.float32)
    r = r * (1 - MO) + 255 * MO
    r = r * (1 - MI) + cam.astype(np.float32) * MI
    out[BY:BY + BH, BX:BX + BW] = r.astype(np.uint8)
    if pre is not None:
        out[BY:BY + BH + 8, BX:BX + BW] = (pre * (1 - k) + out[BY:BY + BH + 8, BX:BX + BW] * k).astype(np.uint8)
    c = caption(t)
    if c is not None:
        y0, x0, rgb, a = c
        h, w = a.shape[:2]
        reg = out[y0:y0 + h, x0:x0 + w].astype(np.float32)
        out[y0:y0 + h, x0:x0 + w] = (reg * (1 - a) + rgb * a).astype(np.uint8)
    # progress bar
    pw = int(W * min(1, t / END))
    out[1072:1080, :] = (out[1072:1080, :] * 0.45).astype(np.uint8)
    out[1072:1080, :pw] = (4, 176, 240)[::-1]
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
