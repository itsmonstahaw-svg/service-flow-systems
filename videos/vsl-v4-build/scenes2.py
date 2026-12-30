"""VSL v4 scenes, built to match the v3b look. Every element is its own layer with its own entrance,
so things build up on screen like v3b (rows fill in, chips pop, search bars type, cursor clicks).
Layer = (t_in, html, t_out, anim). anim: 'up' (fade + rise), 'fade', 'none' (instant swap).
Pan layer scrolls a tall image inside a window. Cursor = keyframes + clicks per scene."""
import json, os, sys
H = '/home/claude'
def U(p): return 'file://' + p
IMG = dict(
 sfs_home=f'{H}/v4/shots/sfs_home.jpg', sfs_tall=f'{H}/v4/shots/sfs_tall.jpg',
 cl_home=f'{H}/v4/shots/cl_home.jpg', cl_brake=f'{H}/v4/shots/cl_brake.jpg',
 brendan='/mnt/user-data/outputs/Clauser_Review_Photo.jpg', dad=f'{H}/v4/shots/card_sarah.png', gb_b=f'{H}/v4/gbp/Clausers_BEFORE_34.png', gb_a=f'{H}/v4/gbp/Clausers_AFTER_100.png',
 award="/mnt/user-data/uploads/Downloads/BusinessRate Award for Clauser’s Service Center (1).png",
 cl_logo=f'{H}/clausers-service-center/public/images/logo.png', hero=f'{H}/clausers-service-center/public/images/hero-800.jpg',
 job1=f'{H}/clausers-service-center/public/images/brake-repair.jpg', job2=f'{H}/clausers-service-center/public/images/engine-repair.jpg',
 job3=f'{H}/clausers-service-center/public/images/welding-rust-repair.jpg', job4=f'{H}/clausers-service-center/public/images/suspension-repair.jpg',
 job5=f'{H}/clausers-service-center/public/images/exhaust-muffler-repair.jpg',
 g_before=f'{H}/v4/shots/g_before.png', g_after=f'{H}/v4/shots/g_after.png',
 lg_a1=f'{H}/a1-auto-mobile-repair/public/images/logo.png', lg_at=f'{H}/air-time-mechanical/public/images/logo.png',
 lg_pw=f'{H}/powers-mobile-auto-detailing/public/images/logo.png', lg_bb=f'{H}/big-brother-company/public/images/logo.png',
 lg_oc=f'{H}/oil-change-on-wheels/public/images/logo.png', sfs_logo=f'{H}/service-flow-systems/images/logo.png',
 t4=f'{H}/service-flow-systems/images/testimonials/testimonial-4-poster.jpg', t5=f'{H}/service-flow-systems/images/testimonials/testimonial-5-poster.jpg',
 t6=f'{H}/service-flow-systems/images/testimonials/testimonial-6-poster.jpg', ta=f'{H}/service-flow-systems/images/testimonials/armando-thumb.webp',
 tb=f'{H}/service-flow-systems/images/testimonials/blair-thumb.webp', tm=f'{H}/service-flow-systems/images/testimonials/matt-thumb.webp',
)
I = {k: U(v) for k, v in IMG.items()}
for k in ('job1', 'job2', 'job3', 'job4', 'job5'):
    if not os.path.exists(IMG[k]): print('missing', IMG[k])

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:1080px;background:transparent;font-family:Inter,sans-serif;color:#0f172a;overflow:hidden;-webkit-font-smoothing:antialiased}
.a{position:absolute}
.card{position:absolute;background:#fff;border-radius:22px;box-shadow:0 24px 70px rgba(0,0,0,.45)}
.pill{position:absolute;display:inline-flex;align-items:center;gap:10px;padding:12px 26px;border-radius:999px;font-weight:700;font-size:29px;white-space:nowrap;letter-spacing:-.2px}
.y{background:#f3b200;color:#1b1400;box-shadow:0 10px 34px rgba(243,178,0,.38)}
.w{background:#fff;color:#111827;box-shadow:0 10px 30px rgba(0,0,0,.35)}
.r{background:rgba(225,70,95,.13);color:#ff9fb0;border:3px solid #e0566a}
.g{background:rgba(40,190,110,.12);color:#7cf0ae;border:3px solid #2fbf71}
.d{background:rgba(255,255,255,.07);color:#eef2ff;border:2.5px solid rgba(255,255,255,.28)}
.dk{background:rgba(10,18,40,.78);color:#e5e7eb;border:2.5px solid rgba(255,255,255,.18)}
.h{position:absolute;left:0;width:1920px;text-align:center;color:#fff;font-weight:900;letter-spacing:-1px}
.h b{color:#f3b200}
.mut{color:#6b7280}
.row{display:flex;align-items:center}
.stars{color:#f5b400;letter-spacing:2px}
.sk1{height:14px;border-radius:7px;background:#c9d4f5}
.sk2{height:12px;border-radius:6px;background:#e3e8f6}
.phone{position:absolute;width:430px;height:890px;border-radius:64px;background:#0a0a0d;padding:13px;box-shadow:0 34px 90px rgba(0,0,0,.6)}
.scr{position:relative;width:100%;height:100%;background:#fff;border-radius:52px;overflow:hidden}
.isl{position:absolute;top:14px;left:50%;transform:translateX(-50%);width:120px;height:34px;background:#0a0a0d;border-radius:20px;z-index:5}
.sb{display:flex;justify-content:space-between;padding:20px 32px 0 40px;font-weight:700;font-size:19px;height:60px}
.bub{border-radius:20px;padding:12px 16px;font-size:19px;line-height:1.38}
.gin{background:#e9e9ee;color:#111}
.blu{background:#0a84ff;color:#fff}
.browser{position:absolute;border-radius:16px;overflow:hidden;box-shadow:0 30px 90px rgba(0,0,0,.55);background:#111}
.bbar{height:46px;background:#eceef2;display:flex;align-items:center;padding:0 18px;gap:9px}
.bbar i{width:13px;height:13px;border-radius:50%;background:#ff5f57;display:inline-block}.bbar i:nth-child(2){background:#febc2e}.bbar i:nth-child(3){background:#28c840}
.bbar span{margin-left:16px;background:#fff;border-radius:8px;padding:6px 16px;font-size:17px;color:#374151;width:520px}
"""
def page(body): return f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"

def pill(x, y, txt, c='w', fs=None):
    f = f'font-size:{fs}px;' if fs else ''
    return f"<div class='pill {c}' style='left:{x}px;top:{y}px;{f}'>{txt}</div>"
def card(x, y, w, h, inner='', extra=''):
    hh = f'height:{h}px;' if h else ''
    return f"<div class='card' style='left:{x}px;top:{y}px;width:{w}px;{hh}{extra}'>{inner}</div>"
def G(sz=30): return f"<span style='font-weight:800;font-size:{sz}px;color:#4285f4'>G</span>"
def stars(n, sz=24, of=5):
    return f"<span style='font-size:{sz}px;letter-spacing:3px'><span style='color:#f5b400'>{'★'*n}</span><span style='color:#d1d5db'>{'★'*(of-n)}</span></span>"
def phone_shell(x, y, inner='', dark=False, header=None):
    bg = '#0d0f14' if dark else '#fff'; col = '#fff' if dark else '#111'
    hd = ''
    if header:
        hd = f"<div style='background:#f3f4f6;padding:4px 0 12px;text-align:center;border-bottom:1px solid #e5e7eb'><div style='width:58px;height:58px;border-radius:50%;background:#0f1b3d;margin:0 auto 6px;display:flex;align-items:center;justify-content:center;overflow:hidden'><img src='{I['cl_logo']}' style='width:50px'></div><div style='font-size:16px;font-weight:600'>{header} ›</div></div>"
    return f"<div class='phone' style='left:{x}px;top:{y}px'><div class='scr' style='background:{bg};color:{col}'><div class='isl'></div><div class='sb'><span>9:41</span><span>●●● ▮</span></div>{hd}{inner}</div></div>"
def browser(x, y, w, h, url, img, imgw=None, top=0):
    iw = imgw or w
    return f"<div class='browser' style='left:{x}px;top:{y}px;width:{w}px;height:{h}px'><div class='bbar'><i></i><i></i><i></i><span>🔒 {url}</span></div><div style='height:{h-46}px;overflow:hidden'><img src='{img}' style='width:{iw}px;display:block;margin-top:{-top}px'></div></div>"

SCENES = []
class Scene:
    def __init__(s, a, e):
        s.a, s.e, s.L, s.cur, s.clicks = a, e, [], [], []
        SCENES.append(s)
    def l(s, t, html, out=None, anim='up', sfx=None, move=None, pulse=None):
        if sfx is None and anim != 'none':
            import re as _re
            head = html.lstrip()[:260]
            big = any(k in head for k in ("class='browser'", "class='phone'", "class='h'", "<svg"))
            sfx = 'whoosh' if big else 'bloop'
        if sfx is False: sfx = None
        s.L.append(dict(t=t, out=out, anim=anim, html=page(html), sfx=sfx, move=move, pulse=pulse))
    def fx(s, t, out, **kw):
        s.L.append(dict(t=t, out=out, anim='none', fx=kw, sfx=None))
    def pan(s, t, img, x, y, w, h, y0, y1, t0, t1, out=None, imgw=None):
        s.L.append(dict(t=t, out=out, anim='up', sfx=None, pan=dict(img=img, x=x, y=y, w=w, h=h, y0=y0, y1=y1, t0=t0, t1=t1, imgw=imgw or w)))
    def typing(s, t0, t1, text, fn, out=None):
        n = len(text); steps = max(1, min(n, int((t1 - t0) / 0.06)))
        ts = [t0 + (t1 - t0) * k / steps for k in range(steps + 1)]
        for k in range(steps + 1):
            sub = text[:round(n * k / steps)]
            nxt = ts[k + 1] if k < steps else out
            s.l(ts[k], fn(sub + ('|' if k < steps else '')), nxt, 'none' if k else 'fade', sfx=('key' if k else False))
    def cursor(s, *kf): s.cur = [list(k) for k in kf]
    def click(s, *ts): s.clicks = list(ts)

# ============ S1 intro: SFS site scrolling + name tag (v3b 0-6.9)
s = Scene(0.0, 6.9)
s.l(0.0, sfx=False, html="<div class='browser' style='left:430px;top:44px;width:1420px;height:852px'><div class='bbar'><i></i><i></i><i></i><span>🔒 serviceflowsystems.cloud</span></div></div>")
s.pan(0.0, IMG['sfs_tall'], 430, 90, 1420, 806, 0, 330, 1.0, 6.9)
s.l(2.3, f"""<div class='card' style='left:430px;top:836px;width:520px;height:116px;border-radius:16px;display:flex;align-items:center;gap:18px;padding:0 22px'>
<div style='width:72px;height:72px;border-radius:14px;background:#0b0b0b;display:flex;align-items:center;justify-content:center'><img src='{I['sfs_logo']}' style='width:62px'></div>
<div><div style='font-size:36px;font-weight:800;line-height:1.1'>Michael</div><div style='font-size:24px;font-weight:600;color:#e8a500'>Owner, Service Flow Systems</div></div></div>""", out=6.6, sfx='whoosh')

# ============ S2 local pack: guy down the road with 80 (v3b 6.9-11.6)
s = Scene(6.9, 11.65)
sb = lambda q: f"<div class='card' style='left:500px;top:90px;width:1000px;height:84px;border-radius:42px;display:flex;align-items:center;gap:22px;padding:0 34px'>{G(40)}<span style='font-size:31px'>{q}</span></div>"
s.typing(7.0, 7.9, 'auto repair near me', sb, out=None)
s.l(7.6, card(500, 206, 1000, 345), sfx=False)
def prow(i, name, n, sc, rev, gray=False):
    y = 206 + i * 115; c = '#9ca3af' if gray else '#1f1fa3'; op = 'opacity:.55;' if gray else ''
    hl = f"<span style='background:#fdf0c8;border-radius:8px;padding:0 6px'>({rev})</span>" if i == 0 else f"({rev})"
    sep = "border-bottom:1px solid #eef0f4;" if i < 2 else ''
    return f"""<div class='a' style='left:500px;top:{y}px;width:1000px;height:115px;{sep}padding:22px 30px;{op}'>
<div style='font-size:32px;font-weight:700;color:{c}'>{name}</div><div style='font-size:24px;color:#555;margin-top:6px'>{stars(sc,24)} {hl} · Open now</div>
<div class='a' style='right:30px;top:35px;background:#e8effd;color:#1a73e8;font-weight:700;font-size:24px;padding:8px 18px;border-radius:999px'>📞 Call</div></div>"""
s.l(7.7, prow(0, 'Main Street Auto', 80, 5, 80), sfx=False)
s.l(8.0, prow(1, 'Valley Garage', 46, 4, 46), sfx=False)
s.l(8.3, prow(2, 'Your business', 3, 3, 3, True), sfx=False)
s.l(10.8, sfx=False, html="<div class='a' style='left:735px;top:210px;width:176px;height:92px;border:4px solid #f3b200;border-radius:16px;box-shadow:0 0 24px rgba(243,178,0,.6)'></div>")
def ncall(i): return f"""<div class='card' style='left:1520px;top:{240+i*104}px;width:350px;height:88px;border-radius:14px;display:flex;align-items:center;gap:18px;padding:0 20px'>
<div style='width:54px;height:54px;border-radius:12px;background:#dcfce7;display:flex;align-items:center;justify-content:center;font-size:30px'>📞</div>
<div><div style='font-size:24px;font-weight:600'>New call</div><div style='font-size:19px;color:#4b5563'>→ Main Street Auto</div></div></div>"""
lost = lambda n: pill(560, 640, f"Jobs lost this week:&nbsp; {n}", 'r', 30)
for i, t in enumerate([8.6, 9.4, 10.4]):
    s.l(t, ncall(i), sfx='chime')
    s.l(t, lost(i + 1), out=[9.4, 10.4, None][i], anim='up' if i == 0 else 'none', sfx=False)

# ============ S3 Brendan + before (v3b 11.7-17.3)
s = Scene(11.7, 17.25)
s.l(11.75, f"<div class='card' style='left:500px;top:110px;width:440px;height:560px;overflow:hidden;border:6px solid #fff;border-radius:26px'><img src='{I['brendan']}' style='width:100%;height:100%;object-fit:cover;object-position:50% 28%'></div>")
s.l(12.8, card(540, 620, 380, 132, "<div style='padding:16px 22px'><div style='font-size:30px;font-weight:800'>Brendan</div><div style='font-size:20px;color:#4b5563;line-height:1.3'>Owner, Clauser's Service Center ·<br>Auburn, PA</div></div>", 'border-radius:14px;'))
s.l(13.9, pill(1080, 110, "⏪ When he started with us", 'd', 28))
s.l(15.7, f"<img class='a' src='{I['gb_b']}' style='left:1080px;top:190px;width:570px;box-shadow:0 24px 70px rgba(0,0,0,.5);border-radius:6px'>")

# ============ S4 award (v3b 17.3-21.8), full award picture
s = Scene(17.3, 21.8)
s.l(17.3, "<div class='a' style='left:0;width:1920px;top:62px;text-align:center;color:#f3b200;font-weight:700;font-size:22px;letter-spacing:6px'>LAST MONTH</div>")
s.l(17.45, anim='pop', html=f"""<div class='a' style='left:560px;top:110px;width:800px;height:560px;background:#13203f;border-radius:16px;border-top:6px solid #3b6fe0;box-shadow:0 30px 80px rgba(0,0,0,.5)'>
<div class='a' style='left:34px;top:30px;background:#fff;padding:8px;border-radius:10px'><img src='{I['award']}' style='height:476px;display:block'></div>
<div class='a' style='left:430px;top:150px;width:340px;color:#fff'><div style='font-size:38px;font-weight:700;line-height:1.2'>Best Auto Repair Shop in Auburn, PA</div>
<div style='width:40px;height:3px;background:#3b6fe0;margin:16px 0'></div><div style='font-size:19px;color:#cbd5e1;line-height:1.5'>November 2026<br>Ranked from Google reviews</div></div>
<div class='a' style='left:470px;top:440px'><img src='{I['cl_logo']}' style='height:80px'></div></div>""")
sp = [(500, 190, 34), (1395, 140, 26), (1430, 340, 22), (1420, 590, 34), (520, 600, 24), (1270, 690, 26)]
for i, (x, y, z) in enumerate(sp):
    s.l(19.2 + i * 0.06, f"<div class='a' style='left:{x}px;top:{y}px;color:#f3b200;font-size:{z+8}px;text-shadow:0 0 14px rgba(243,178,0,.8)'>✦</div>", anim='pop', sfx=('twinkle' if i == 0 else False), pulse=(1.6 + i * 0.23, i * 1.3))
s.fx(19.25, None, type='sheen', rect=(560, 110, 800, 560), t0=19.25, t1=19.8)
s.l(19.25, "<div class='h' style='top:700px;font-size:52px'>Named <b>Best Auto Repair Shop</b> in Auburn</div>", sfx=False)

# ============ S5 timer (v3b 21.8-25.6)
s = Scene(21.86, 25.65)
s.l(21.9, "<div class='a' style='left:870px;top:120px;width:180px;height:180px;border-radius:50%;border:9px solid rgba(255,255,255,.13);display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800;font-size:46px'>2:00</div>", anim='pop')
s.fx(21.95, None, type='ring', cx=960, cy=210, r=86, th=9, color=(243, 178, 0), t0=21.95, t1=22.95)
HW = ["Here's", "exactly", "<b>how</b>", "<b>we</b>", "<b>did</b>", "<b>it.</b>"]
for i, tt in enumerate([23.25, 23.5, 23.9, 24.4, 24.6, 24.75]):
    words = ' '.join(f"<span style='opacity:{1 if j == i else 0}'>{w}</span>" for j, w in enumerate(HW))
    s.l(tt, f"<div class='h' style='top:410px;font-size:74px'>{words}</div>", anim='fade', sfx=('pop' if i == 2 else False))

# ============ S6 Google ranks reviews first (v3b 25.7-32.3)
s = Scene(25.7, 32.3)
s.l(27.8, pill(500, 70, "🔍 Google ranks the most reviews first", 'y', 28))
sc6 = lambda q: f"<div class='card' style='left:500px;top:170px;width:1080px;height:680px;border-radius:20px'><div style='padding:24px 34px;border-bottom:1px solid #eef0f4;font-size:28px' class='row'>{G(32)}&nbsp;&nbsp;{q}</div></div>"
s.typing(25.8, 26.8, 'auto repair auburn pa', sc6)
def skel(i, y0=270, x0=500):
    y = y0 + i * 112
    return f"""<div class='a' style='left:{x0}px;top:{y}px;width:1080px;height:112px;border-bottom:1px solid #f1f3f7'>
<div class='a mut' style='left:38px;top:40px;font-size:26px'>{i+1}</div><div class='a' style='left:90px;top:32px;width:50px;height:50px;border-radius:50%;background:#e5e7eb'></div>
<div class='a sk1' style='left:174px;top:38px;width:{340-i*15}px'></div><div class='a sk2' style='left:174px;top:66px;width:520px'></div></div>"""
def clrow(y, n, badge=False):
    b = "<div class='a' style='right:30px;top:36px;background:#f3b200;font-weight:800;font-size:24px;padding:4px 16px;border-radius:999px'>#1</div>" if badge else ''
    return f"""<div class='a' style='left:500px;top:{y}px;width:1080px;height:112px;background:#fdf3d6;border:4px solid #f3b200;border-radius:6px'>
<div class='a' style='left:86px;top:24px;width:150px;height:56px;border-radius:8px;background:#0f1b3d;display:flex;align-items:center;justify-content:center'><img src='{I['cl_logo']}' style='height:46px'></div>
<div class='a' style='left:270px;top:20px'><div style='font-size:30px;font-weight:700;color:#1f1fa3'>Clauser's Service Center</div><div style='font-size:22px'>{stars(5,22)} {n} reviews</div></div>{b}</div>"""
for i in range(4): s.l(27.0 + i * 0.2, skel(i), sfx=False, move=(30.85, 31.3, 0, 0, 0, 112))
cnts = [34, 41, 52, 64, 77, 88, 100]
for k, n in enumerate(cnts):
    tt = 28.6 if k == 0 else 29.3 + k * 0.17
    nxt = (29.3 + (k + 1) * 0.17) if k < len(cnts) - 1 else None
    s.l(tt, clrow(718, n), out=nxt, anim='up' if k == 0 else 'none', sfx=('bloop' if k == 0 else ('tick' if k % 2 == 0 else False)), move=(30.85, 31.3, 0, 0, 0, -450))
s.l(30.85, "<div></div>", sfx='climb')
s.l(31.4, "<div class='a' style='left:1500px;top:304px;background:#f3b200;font-weight:800;font-size:24px;padding:4px 16px;border-radius:999px'>#1</div>", anim='pop', sfx='chime')

# ============ S7 past customers + card text (v3b 32.3-41) + review reply (v3b 41-45)
s = Scene(32.3, 43.6)
names = [("Sarah M.", "0142"), ("James R.", "0187"), ("Linda K.", "0113"), ("Carlos P.", "0164"), ("Megan T.", "0129"), ("David L.", "0151"), ("Priya S.", "0176")]
s.l(32.4, card(470, 110, 600, 530, "<div class='row' style='justify-content:space-between;padding:22px 26px 14px;border-bottom:1px solid #eef0f4'><b style='font-size:28px'>Brendan's past customers</b></div>", 'border-radius:14px;'), out=40.8)
for i, (n, ph) in enumerate(names):
    y = 182 + i * 64
    s.l(32.45, sfx=False, out=40.8, html=f"<div class='a' style='left:496px;top:{y}px;width:550px;height:64px;display:flex;align-items:center;gap:12px;border-bottom:1px solid #f1f3f7'><b style='font-size:25px'>{n}</b><span class='mut' style='font-size:21px'>(570) 555-{ph}</span></div>")
    s.l(34.65 + i * 0.27, sfx='tick', anim='pop', out=40.8, html=f"<div class='a' style='left:950px;top:{y+15}px;background:#dcfce7;color:#15803d;font-weight:700;font-size:20px;padding:4px 14px;border-radius:999px'>Sent ✓</div>")
s.l(34.45, pill(500, 40, "📱 Texted every one", 'y', 29), out=40.8)
PX, PY = 1190, 60
s.l(35.0, phone_shell(PX, PY, header="Clauser's Service Center"))
s.l(36.5, f"<div class='a bub gin' style='left:{PX+30}px;top:{PY+190}px;font-size:26px;letter-spacing:3px'>• • •</div>", out=37.0, sfx=False)
s.l(37.0, anim='pop', sfx='chime', html=f"<div class='a' style='left:{PX+28}px;top:{PY+190}px;width:250px;border-radius:20px;overflow:hidden'><img src='{I['dad']}' style='width:250px;display:block'></div>")
s.l(37.7, f"<div class='a bub gin' style='left:{PX+28}px;top:{PY+540}px;width:300px'>Hey Sarah! Brendan from Clauser's here 🙏 Thanks for trusting us with your car. Mind leaving a quick review?</div>")
s.l(38.9, pill(690, 690, "Their name, on his card ✍️ →", 'w', 28), out=40.8)
s.l(41.7, f"<div class='a bub blu' style='left:{PX+150}px;top:{PY+735}px;width:250px'>Aww that's so sweet! Just left you 5 stars ⭐</div>")
rv = lambda n: card(500, 250, 600, 265, f"""<div style='padding:24px 28px'><div class='row' style='justify-content:space-between'><div class='row' style='gap:12px;font-size:24px;font-weight:700'>{G(26)} New Google review</div>
<span style='background:#dcfce7;color:#15803d;font-weight:700;font-size:18px;padding:2px 12px;border-radius:999px'>+1</span></div>
<div style='margin:14px 0 10px'>{stars(n,38)}</div><div style='font-size:23px;color:#374151'>"Brendan is simply the best! He's honest and cares about his customers."</div><div class='mut' style='font-size:18px;margin-top:8px'>Trisha D. · just now</div></div>""", 'border-radius:16px;')
for k in range(6):
    t = 42.4 + k * 0.12
    s.l(t, rv(k), out=(42.4 + (k + 1) * 0.12 if k < 5 else None), anim='up' if k == 0 else 'none', sfx=('chime' if k == 0 else None))

# ============ S8 before/after (v3b 45-50)
s = Scene(43.6, 46.95)
def ba(x, lab, img, box, ring):
    bx, by, bw = box
    k = 600 / 747
    return f"""<div class='a' style='left:{x}px;top:110px;width:640px;padding:20px;background:#151b2b;border-radius:10px;box-shadow:0 24px 70px rgba(0,0,0,.5)'>
<div style='margin:0 auto 16px;width:max-content;background:{'#f3b200' if ring else '#2a3142'};color:{'#1b1400' if ring else '#fff'};font-weight:800;font-size:28px;padding:6px 22px;border-radius:999px;letter-spacing:1px'>{lab}</div>
<div style='position:relative;border:6px solid #f3b200'><img src='{img}' style='width:600px;display:block'>
<div class='a' style='left:{int(bx*k)}px;top:{int(by*k)}px;width:{int(bw*k)}px;height:30px;border:3px solid #f3b200;border-radius:8px'></div></div></div>"""
s.l(43.7, f"<img class='a' src='{I['gb_b']}' style='left:470px;top:100px;width:620px;box-shadow:0 24px 70px rgba(0,0,0,.5);border-radius:6px'>")
s.l(45.0, f"<img class='a' src='{I['gb_a']}' style='left:1180px;top:100px;width:620px;box-shadow:0 24px 70px rgba(0,0,0,.5);border-radius:6px'>", anim='pop')
s.l(45.7, pill(800, 730, "34 → 100 reviews in 4 weeks", 'y', 32), sfx='chime')

# ============ S9 review gate (copied from v2: form on phone, cursor picks stars, cards either side)
s = Scene(46.95, 57.65)
PX, PY = 740, 40
LOGO = f"<div style='margin:0 auto;width:170px;height:54px;border-radius:8px;background:#0f1b3d;display:flex;align-items:center;justify-content:center'><img src='{I['cl_logo']}' style='height:46px'></div>"
def srow(i, n):
    return f"<div class='a row' style='left:{PX+48}px;top:{PY+262+i*67}px;width:344px;height:60px;gap:16px;padding:0 14px;font-size:23px'><div style='width:24px;height:24px;border-radius:50%;border:2.5px solid #9ca3af;background:#fff'></div><span style='color:#f5b400;letter-spacing:4px;font-size:24px'>{'★'*n}</span><span style='color:#374151'>({n} Star{'s' if n > 1 else ''})</span></div>"
form = f"<div class='a' style='left:{PX+35}px;top:{PY+105}px;width:370px;height:505px;background:#fff;border-radius:18px;box-shadow:0 4px 18px rgba(0,0,0,.08);padding:26px 0'>{LOGO}<div style='font-size:27px;font-weight:800;margin:30px 0 0 26px'>How did we do? *</div></div>"
s.l(46.97, phone_shell(PX, PY).replace("background:#fff;color:#111", "background:#f3f4f6;color:#111"), sfx='whoosh')
s.l(46.97, form, sfx=False)
for i in range(5): s.l(46.97, srow(i, 5 - i), sfx=False)
hl = lambda rows, col: ''.join(f"<div class='a' style='left:{PX+48}px;top:{PY+262+i*67}px;width:344px;height:60px;border-radius:10px;background:{col}'></div>" for i in rows)
dot = lambda i: f"<div class='a' style='left:{PX+67}px;top:{PY+284+i*67}px;width:16px;height:16px;border-radius:50%;background:#16a34a'></div>"
s.l(47.65, hl([0, 1], '#dcf5e3') + ''.join(srow(i, 5 - i) for i in (0, 1)) + dot(0), out=49.9, anim='fade', sfx=False)
s.l(48.35, f"<svg class='a' style='left:{PX+420}px;top:{PY+250}px' width='160' height='80'><path d='M5 40 C 50 20, 90 20, 150 34' stroke='#16a34a' stroke-width='5' fill='none' stroke-linecap='round'/></svg>", out=49.9, anim='fade', sfx=False)
s.l(48.4, card(1290, 220, 480, 295, f"""<div style='padding:24px 30px'><span style='background:#dcf5e3;color:#15803d;font-weight:700;font-size:20px;padding:5px 14px;border-radius:999px'>4 or 5 stars</span>
<div class='row' style='gap:10px;font-size:34px;font-weight:800;margin-top:12px'>{G(36)} Google review</div><div class='mut' style='font-size:21px'>Clauser's Service Center</div>
<div style='color:#f5b400;font-size:48px;letter-spacing:6px;margin:8px 0 10px'>★★★★★</div>
<div style='background:#15924a;color:#fff;font-weight:800;font-size:24px;text-align:center;border-radius:10px;padding:12px'>✓ Posted</div></div>""", 'border-radius:22px;'), out=49.9, sfx='chime')
s.l(53.15, hl([2, 3, 4], '#fde2e2') + ''.join(srow(i, 5 - i) for i in (2, 3, 4)) + dot(3), anim='fade', sfx=False)
s.l(53.6, f"<svg class='a' style='left:{PX-260}px;top:{PY+380}px' width='270' height='140'><path d='M20 5 C 30 70, 120 115, 262 118' stroke='#e0484f' stroke-width='5' fill='none' stroke-linecap='round'/></svg>", anim='fade', sfx=False)
pf = lambda txt: card(290, 110, 400, 312, f"""<div style='padding:22px 26px'><span style='background:#fde2e2;color:#dc2626;font-weight:700;font-size:19px;padding:5px 14px;border-radius:999px'>1 to 3 stars</span>
<div style='font-size:31px;font-weight:800;margin-top:10px'>Private feedback</div><div class='mut' style='font-size:18px'>"How can we do better?"</div>
<div style='border:2px solid #e5e7eb;border-radius:10px;height:92px;margin-top:10px;padding:10px 12px;font-size:19px'>{txt}</div></div>""", 'border-radius:22px;')
s.l(53.7, pf(''), out=54.0)
s.typing(54.0, 54.85, 'Took a little longer than I expected.', pf)
s.l(54.9, "<div class='a row' style='left:316px;top:380px;gap:8px;font-size:21px;font-weight:800'>✉️ Sent to Brendan only</div>")
s.l(55.8, card(1290, 260, 480, 230, f"""<div style='padding:24px 30px'><div class='row' style='gap:10px;font-size:28px;font-weight:800'>{G(30)} Google Business Profile</div><div class='mut' style='font-size:20px'>Clauser's Service Center</div>
<div class='sk2' style='width:380px;margin-top:18px;background:#e8eaf0'></div><div class='sk2' style='width:300px;margin-top:12px;background:#e8eaf0'></div>
<div style='color:#dc2626;font-weight:800;font-size:25px;margin-top:18px'>🚫 Never posted here</div></div>""", 'border-radius:22px;'))
s.l(56.6, pill(1290, 564, "Only the good ones go public", 'g', 28), sfx='chime')
s.cursor((47.0, 1500, 960), (47.5, PX + 80, PY + 295), (49.6, PX + 80, PY + 300), (50.5, PX + 200, PY + 560), (52.9, PX + 80, PY + 495), (57.6, PX + 84, PY + 500))
s.click(47.6, 53.1)

# ============ S10 more reviews -> #1 -> calls (copied from v2's three cards)
s = Scene(57.7, 61.45)
sc = lambda x, title, inner: f"<div class='card' style='left:{x}px;top:230px;width:400px;height:430px;border-radius:18px;text-align:center;padding-top:26px'><div class='mut' style='font-size:26px;font-weight:600'>{title}</div>{inner}</div>"
s.l(57.9, sc(470, 'More reviews', f"<div style='position:relative;width:370px;margin:40px auto 0'><img src='file:///home/claude/v4/shots/g_after_crop.png' style='width:370px;display:block;border-radius:10px;box-shadow:0 6px 20px rgba(0,0,0,.25)'><div class='a' style='left:74px;top:165px;width:103px;height:25px;border:3px solid #f3b200;border-radius:8px'></div></div><div style='font-size:40px;font-weight:900;margin-top:22px'>100 <span style='font-size:26px;color:#6b7280;font-weight:600'>Google reviews</span></div><div style='color:#f5b400;font-size:34px;letter-spacing:5px'>★★★★★</div>"), sfx='chime')
ar = lambda x: f"<div class='a' style='left:{x}px;top:395px;color:#f3b200;font-size:60px;font-weight:900'>→</div>"
s.l(58.9, ar(885), sfx=False)
s.l(59.05, sc(960, 'Google ranking', "<div style='font-size:130px;font-weight:900;line-height:1.3;margin-top:24px'>#1</div><span style='background:#f3b200;font-weight:800;font-size:25px;padding:8px 24px;border-radius:999px'>Top of Google</span>"), sfx='chime')
s.l(60.0, ar(1375), sfx=False)
s.l(60.1, sc(1450, 'Phone', ''), sfx='chime')
for i, t in enumerate([60.35, 60.6, 60.85, 61.1]):
    s.l(t, f"<div class='a row' style='left:1484px;top:{290+i*62}px;width:332px;height:50px;gap:14px;padding:0 18px;background:#ecfdf3;border-radius:10px;font-size:22px;font-weight:600'>📞 New call</div>", sfx='tick')

# ============ S11 posting (v3b 50-59)
s = Scene(61.5, 70.35)
rv2 = lambda n: card(700, 60, 620, 175, f"<div style='padding:20px 26px'><div class='mut' style='font-size:19px'>New review · Rhonda Y.</div><div style='margin:6px 0'>{stars(n,40)}</div><div style='font-size:20px;color:#374151'>\"Does the job right, and fast. They got my business for life!\"</div></div>", 'border-radius:14px;')
for k in range(6):
    s.l(62.0 + k * 0.12, rv2(k), out=(62.0 + (k + 1) * 0.12 if k < 5 else 66.7), anim='up' if k == 0 else 'none')
def post(x, plat, col, img, q):
    return f"""<div class='card' style='left:{x}px;top:360px;width:420px;height:380px;overflow:hidden;border-radius:14px'>
<div class='row' style='padding:14px 16px;gap:10px;height:70px'><div style='width:42px;height:42px;border-radius:50%;background:#0f1b3d;display:flex;align-items:center;justify-content:center;overflow:hidden;flex:none'><img src='{I['cl_logo']}' style='width:36px'></div>
<div style='flex:1;min-width:0'><div style='font-size:16px;font-weight:700;white-space:nowrap'>Clauser's Service Center</div><div class='mut' style='font-size:15px'>Just now</div></div><div style='font-weight:700;font-size:18px;color:{col};flex:none'>{plat}</div></div>
<div style='position:relative;height:262px'><img src='{img}' style='width:100%;height:100%;object-fit:cover'><div class='a' style='left:0;right:0;bottom:0;height:130px;padding:0 18px 14px;background:linear-gradient(transparent,rgba(0,0,0,.85));color:#fff;display:flex;flex-direction:column;justify-content:flex-end'>
<div class='stars' style='font-size:27px'>★★★★★</div><div style='font-size:20px;font-weight:700;line-height:1.25'>{q}</div></div></div>
<div class='mut' style='padding:12px 16px;font-size:16px'>👍 Like &nbsp;💬 Comment &nbsp;↗ Share</div></div>"""
s.l(64.0, post(470, 'Facebook', '#1877f2', I['job1'], '"Great experience, very open and honest!"'))
s.l(64.9, post(940, 'Instagram', '#e1306c', I['job2'], '"Brendan is simply the best!"'))
s.l(65.6, post(1410, 'Google', '#34a853', I['job4'], '"Does the job right, and fast."'))
s.l(67.0, pill(740, 40, "📷 + job photos every day", 'y', 26), sfx='chime')
for i, (d, k, t) in enumerate([('Mon', 'job3', 67.3), ('Tue', 'job5', 67.6), ('Wed', 'job1', 68.1), ('Thu', 'job2', 68.5)]):
    s.l(t, f"<div class='a' style='left:{740+i*230}px;top:110px;width:210px;height:150px;border-radius:12px;overflow:hidden;box-shadow:0 16px 40px rgba(0,0,0,.5)'><img src='{I[k]}' style='width:100%;height:100%;object-fit:cover'><div class='a' style='left:8px;top:8px;background:#fff;font-weight:800;font-size:16px;padding:2px 10px;border-radius:6px'>{d}</div></div>")

# ============ S12 Google profile on phone (v3b 59-70)
s = Scene(70.4, 82.65)
PX, PY = 625, 40
s.l(70.4, phone_shell(PX, PY))
s.pan(70.4, f'{H}/v4/shots/feed.png', PX + 13, PY + 73, 404, 804, 0, 700, 71.2, 77.0)
s.l(70.4, f"<div class='a' style='left:{PX+30}px;top:{PY+800}px;width:370px;height:60px;border-radius:14px;background:#1a73e8;color:#fff;font-weight:700;font-size:24px;display:flex;align-items:center;justify-content:center'>📞 Call now</div>")
s.l(73.2, pill(1150, 170, "⭐ Happy customers", 'w', 29))
s.l(74.3, pill(1150, 260, "🔧 Real work", 'w', 29))
s.l(76.6, pill(1150, 350, "✅ They trust you faster", 'y', 29))
s.l(78.7, card(1150, 500, 560, 155, "<div style='padding:22px 26px'><div class='row' style='gap:16px'><div style='width:56px;height:56px;border-radius:50%;background:#d1d5db'></div><div><div style='font-size:26px;font-weight:700;color:#6b7280'>The other guy's page</div><div class='mut' style='font-size:19px'>0 reviews</div></div></div><div style='font-size:26px;font-weight:800;color:#e11d48;margin-top:12px'>🕸️ Last post: 2019</div></div>", 'border-radius:14px;'))
s.cursor((72.0, 1520, 960), (76.0, 1480, 900), (77.9, 845, 875), (80.0, 860, 885), (82.6, 1500, 950))
s.click(78.3)

# ============ S13 incoming call (v3b 70.5-78)
s = Scene(82.7, 90.65)
PX, PY = 745, 40
def callscr(missed):
    top = "<div style='text-align:center;padding-top:96px'><div style='font-size:42px;font-weight:600;color:#fff'>(570) 555-0187</div><div style='font-size:19px;color:#9ca3af'>mobile</div></div>"
    if missed:
        mid = "<div class='a' style='left:50%;top:330px;margin-left:-70px;width:140px;height:140px;border-radius:50%;border:4px solid #ef5350;display:flex;align-items:center;justify-content:center;font-size:66px'>✖️</div><div class='a' style='left:0;right:0;top:500px;text-align:center;color:#ff6b5e;font-size:36px;font-weight:800'>Missed call</div>"
        btn = ''
    else:
        mid = "<div class='a' style='left:50%;top:320px;margin-left:-50px;width:100px;height:100px;border-radius:50%;background:#3b4558;display:flex;align-items:center;justify-content:center;font-size:46px'>👤</div>"
        btn = "<div class='a' style='left:58px;bottom:110px;width:96px;height:96px;border-radius:50%;background:#ef5350;display:flex;align-items:center;justify-content:center;font-size:40px'>📵</div><div class='a' style='right:58px;bottom:110px;width:96px;height:96px;border-radius:50%;background:#22c55e;display:flex;align-items:center;justify-content:center;font-size:40px'>📞</div>"
    return phone_shell(PX, PY, top + mid + btn, dark=True)
rings = lambda d, o: f"<div class='a' style='left:{PX+215-d//2}px;top:{PY+383-d//2}px;width:{d}px;height:{d}px;border-radius:50%;border:3px solid rgba(255,255,255,{o})'></div>"
s.l(82.75, callscr(False), out=88.4)
for k, (d, o) in enumerate([(160, .55), (240, .35), (320, .2)]):
    s.l(82.9, rings(d, o), out=88.4, anim='fade', sfx=False, pulse=(1.4, -k * 0.9))
s.l(88.4, callscr(True), anim='pop', sfx='bloop')
s.l(83.0, '<div></div>', sfx='ring'); s.l(85.7, '<div></div>', sfx='ring')
s.l(84.9, pill(1270, 200, "💼 With a customer?", 'dk', 26))
s.l(86.0, pill(1270, 290, "🚗 Driving?", 'dk', 26))
s.l(87.3, pill(1270, 380, "🚽 On the toilet?", 'dk', 26))

# ============ S14 text back (v3b 78-86)
s = Scene(90.7, 98.05)
PX, PY = 760, 50
s.l(90.75, phone_shell(PX, PY, header="Clauser's Service Center"))
s.l(91.1, f"<div class='a' style='left:{PX}px;width:430px;top:{PY+178}px;text-align:center;color:#dc2626;font-size:16px;font-weight:600'>📵 Missed call · 2:14 PM</div>")
s.l(91.9, f"<div class='a bub gin' style='left:{PX+28}px;top:{PY+210}px;font-size:26px;letter-spacing:3px'>• • •</div>", out=92.6)
s.l(92.6, sfx='chime', html=f"<div class='a bub gin' style='left:{PX+28}px;top:{PY+210}px;width:300px'>Hey, it's Brendan at Clauser's 👋 Sorry I missed you, I'm with a customer. What can I help with?</div>")
s.l(92.6, pill(1260, 250, "⚡ Sent automatically", 'y', 29))
s.l(93.0, pill(1260, 340, "⏱️ Within seconds", 'w', 29))
inp = lambda tx: f"<div class='a' style='left:{PX+28}px;top:{PY+810}px;width:374px;height:48px;border-radius:24px;border:2px solid #e5e7eb;background:#fff;font-size:19px;padding:11px 18px;color:#111'>{tx}</div>"
s.typing(94.2, 95.3, 'My brakes are grinding 😩', inp, out=95.5)
s.l(95.5, f"<div class='a bub blu' style='left:{PX+170}px;top:{PY+375}px;width:232px'>My brakes are grinding 😩</div>")
s.l(96.3, pill(1260, 470, "✓ Lead saved", 'g', 29), sfx='chime')

# ============ S15 missed calls board (v3b 86-90)
s = Scene(98.1, 102.05)
calls = [("(570) 555-0187", "Mon 9:14 AM"), ("(570) 555-0123", "Tue 12:40 PM"), ("(570) 555-0199", "Wed 3:05 PM"), ("(570) 555-0145", "Thu 8:22 AM"), ("(570) 555-0160", "Sat 11:51 AM")]
s.l(98.15, card(520, 120, 820, 470, "<div style='padding:24px 28px;font-size:30px;font-weight:800;border-bottom:1px solid #eef0f4'>This week's missed calls</div>", 'border-radius:16px;'))
for i, (n, d) in enumerate(calls):
    y = 205 + i * 77
    s.l(98.3 + i * 0.1, sfx=False, html=f"<div class='a row' style='left:548px;top:{y}px;width:770px;height:77px;gap:18px;border-bottom:1px solid #f1f3f7'><span style='font-size:22px'>📵</span><b style='font-size:27px'>{n}</b><span class='mut' style='font-size:20px'>{d}</span></div>")
    st = lambda txt, bg, c: f"<div class='a' style='left:1210px;top:{y+20}px;background:{bg};color:{c};font-weight:700;font-size:20px;padding:5px 16px;border-radius:999px'>{txt}</div>"
    tb = 99.4 + i * 0.22
    s.l(98.3 + i * 0.1, st('Lost', '#fee2e2', '#dc2626'), out=tb, sfx=False)
    s.l(tb, st('Booked ✓', '#dcfce7', '#15803d'), anim='pop', sfx='tick')
s.l(100.5, sfx='chime', html="<div class='a' style='left:1390px;top:200px;width:380px;height:320px;border-radius:18px;background:#14213f;border:1.5px solid rgba(255,255,255,.12);text-align:center;padding-top:40px'><div style='color:#cbd5e1;font-size:26px;font-weight:600'>Jobs won back</div><div style='color:#f3b200;font-size:150px;font-weight:900;line-height:1.2'>+5</div></div>")

# ============ S16 website (v3b 90-99)
s = Scene(102.1, 121.0)
BW = lambda img: browser(470, 40, 1390, 840, 'clauserservicecenter.com', img, 1390)
s.l(102.15, BW(I['cl_home']), out=114.0)
s.l(114.0, BW(I['cl_brake']), anim='fade')
svc = ["/brake-repair", "/pa-state-inspection", "/oil-change", "/suspension-repair", "/check-engine-light", "/exhaust-muffler"]
s.l(107.0, card(1300, 150, 500, 520, "<div style='padding:22px 26px 10px;font-size:28px;font-weight:800'>A page for every service</div>", 'border-radius:16px;'), out=110.7)
for i, u in enumerate(svc):
    s.l(108.1 + i * 0.25, sfx='tick', html=f"<div class='a row' style='left:1326px;top:{218+i*70}px;width:450px;height:60px;gap:14px;background:#f5f7fb;border-radius:10px;padding:0 18px;font-size:22px'><span style='color:#16a34a;font-weight:800'>✓</span>{u}</div>", out=110.7)
sq = lambda q: f"<div class='card' style='left:500px;top:524px;width:600px;height:70px;border-radius:14px;display:flex;align-items:center;gap:12px;padding:0 22px;font-size:24px'>{G(26)} {q}</div>"
s.typing(110.8, 113.0, 'brake repair in Auburn', sq, out=114.0)
s.l(114.0, f"<div class='card' style='left:500px;top:524px;width:600px;height:130px;border-radius:14px;padding:16px 22px'><div class='row' style='gap:12px;font-size:22px'>{G(24)} brake repair in Auburn</div><div class='row' style='gap:12px;margin-top:14px'><span style='background:#f3b200;font-weight:800;font-size:20px;padding:3px 12px;border-radius:999px'>#1</span><b style='font-size:26px;color:#1f1fa3'>Clauser's · Brake Repair in Auburn, PA</b></div></div>", anim='fade', sfx='chime')
def qform(f):
    v = ["Sarah M.", "(570) 555-0142", "Brakes grinding"] if f else ["", "", ""]
    fl = ''.join(f"<div style='font-size:17px;font-weight:700;margin:10px 0 4px'>{l} *</div><div style='background:#fff;color:#111;border-radius:6px;height:40px;padding:8px 12px;font-size:19px'>{x}</div>" for l, x in zip(["Full Name", "Phone", "What do you need?"], v))
    return f"<div class='a' style='left:1290px;top:250px;width:420px;padding:22px 26px;background:#2563eb;color:#fff;border-radius:10px;box-shadow:0 24px 60px rgba(0,0,0,.5)'><div style='font-size:28px;font-weight:900;text-align:center'>GET A FREE QUOTE</div>{fl}<div style='margin-top:16px;background:#f59e0b;border-radius:8px;text-align:center;font-weight:800;font-size:22px;padding:10px'>SEND</div></div>"
s.l(118.4, qform(False), out=119.2)
s.l(119.2, qform(True), anim='none', sfx='chime')
s.l(120.0, "<div class='card' style='left:1480px;top:740px;width:350px;height:80px;border-radius:16px;padding:12px 18px'><div style='font-size:21px;font-weight:700'>💬 Hi! Need a quote?</div><div class='mut' style='font-size:16px'>Text us here, we reply fast.</div></div>")

# ============ S17 straight to phone, not inbox (v3b 99-108)
s = Scene(121.0, 131.2)
PX, PY = 1255, 55
lead = f"""<div style='text-align:center;padding-top:6px'><div style='width:60px;height:60px;border-radius:50%;background:#f3b200;margin:0 auto;font-size:30px;line-height:60px'>🔔</div><div style='font-size:17px;font-weight:600;margin-top:8px'>New lead alert</div></div>
<div style='margin:22px 16px;background:#f1f2f6;border-radius:16px;padding:16px;font-size:18px;line-height:1.4'><b>Hey!</b> Someone is requesting a free quote. Call them <b>ASAP</b>:
<div style='background:#fff;border-radius:10px;padding:12px;margin-top:10px;font-size:17px'>Name <b>Sarah M.</b><br>Phone <b>(570) 555-0142</b><br>Message <b>Brakes grinding</b></div></div>
<div class='a' style='left:14px;right:14px;bottom:70px;display:flex;gap:12px'><div style='flex:1;background:#22c55e;color:#fff;border-radius:12px;text-align:center;font-weight:700;font-size:22px;padding:14px'>📞 Call</div><div style='flex:1;background:#2563eb;color:#fff;border-radius:12px;text-align:center;font-weight:700;font-size:22px;padding:14px'>💬 Text</div></div>"""
s.l(121.0, phone_shell(PX, PY, lead), sfx='chime')
s.l(121.9, pill(880, 90, "⚡ Straight to your phone", 'y', 29))
s.l(123.9, pill(470, 190, "✉️ Not an email inbox", 'r', 28))
inbox_rows = ''.join(f"<div class='a' style='left:26px;top:{90+i*53}px;width:650px;height:53px;border-top:1px solid #f1f3f7;display:flex;align-items:center;gap:16px'><div style='width:18px;height:18px;border:2px solid #d1d5db;border-radius:4px'></div><div class='sk2' style='width:140px'></div><div class='sk2' style='width:260px'></div></div>" for i in range(6))
s.l(124.4, card(470, 280, 700, 460, f"<div class='row' style='justify-content:space-between;padding:22px 26px'><b style='font-size:26px'>✉️ Inbox</b><span class='mut' style='font-size:18px'>1,311 unread</span></div>{inbox_rows}", 'border-radius:16px;'))
s.l(124.6, sfx='tick', html="<div class='a' style='left:470px;top:478px;width:700px;height:53px;background:#fdf3d6;display:flex;align-items:center;padding:0 26px;font-size:19px'><b>Website quote request</b>&nbsp;<span class='mut'>Sarah M. · Brakes grinding</span></div>", out=125.9)
s.l(125.9, pill(830, 572, "Buried 🪦", 'r', 30))
s.l(130.25, pill(560, 790, "📞 Called in 2 minutes", 'g', 28), sfx='chime')
s.cursor((127.0, 1500, 980), (129.6, 1355, 810), (131.2, 1360, 815))
s.click(130.1)

# ============ S18 mobile app (v4 only)
s = Scene(131.24, 145.35)
PX, PY = 760, 50
s.l(131.3, phone_shell(PX, PY, "<div style='padding:6px 26px 14px;font-size:34px;font-weight:800'>Conversations</div><div style='margin:0 22px 8px;background:#f1f2f6;border-radius:12px;padding:10px 16px;font-size:18px;color:#9ca3af'>🔍 Search</div>"))
apps = [("📞", "Missed call", "(570) 555-0187", "#ef4444", 137.3), ("💬", "Text", "Mike: brakes grinding", "#0a84ff", 138.0), ("f", "Facebook message", "Sarah: open Saturday?", "#1877f2", 138.8), ("📝", "Website form", "Dave: inspection quote", "#16a34a", 140.0)]
for i, (ic, t, sub, c, tt) in enumerate(apps):
    s.l(tt, f"<div class='a row' style='left:{PX+13}px;top:{PY+200+i*96}px;width:404px;height:96px;gap:16px;padding:0 22px;border-bottom:1px solid #eef0f4;background:#fff'><div style='width:58px;height:58px;border-radius:50%;background:{c};color:#fff;font-weight:900;font-size:26px;display:flex;align-items:center;justify-content:center'>{ic}</div><div><div style='font-size:21px;font-weight:700'>{t}</div><div class='mut' style='font-size:18px'>{sub}</div></div><div class='a mut' style='right:22px;top:20px;font-size:15px'>now</div></div>")
s.l(134.1, pill(1260, 250, "📲 Every new lead, saved", 'w', 29))
s.l(141.2, pill(1260, 340, "📥 Every lead in one place", 'y', 29), sfx='chime')
s.l(143.5, pill(1260, 430, "✓ Nothing slips through the cracks", 'g', 27))

# ============ S19 full year (v3b 108-123)
s = Scene(145.4, 158.75)
s.l(145.45, "<div class='h' style='top:48px;font-size:54px'>A full <b>year</b> of follow-up after every job</div>")
s.l(146.0, sfx=False, html="<div class='a' style='left:520px;top:190px;width:1140px;height:5px;background:#f3b200;border-radius:3px'></div>")
nodes = [("✓", "Job done", 146.1), ("3m", "Check-in", 146.4), ("6m", "Tune-up reminder", 146.8), ("12m", "Yearly service", 147.2)]
for i, (n, lab, t) in enumerate(nodes):
    x = 480 + i * 380; last = i == 3
    s.l(t, f"<div class='a' style='left:{x}px;top:151px;width:82px;height:82px;border-radius:50%;background:{'#f3b200' if last else '#0f1b3d'};border:4px solid #f3b200;color:{'#1b1400' if last else '#fff'};font-weight:800;font-size:28px;display:flex;align-items:center;justify-content:center'>{n}</div><div class='a' style='left:{x-80}px;top:245px;width:242px;text-align:center;color:#fff;font-weight:600;font-size:22px'>{lab}</div>")
s.l(148.2, card(500, 390, 560, 312, "<div style='padding:20px 24px'><div class='mut' style='font-size:17px'>Text from Clauser's · 6 months later</div><div class='bub gin' style='margin-top:10px;font-size:20px'>Hey Mike, it's Brendan 👋 Time for your PA state inspection. Reply YES and we'll book you in.</div></div>", 'border-radius:16px;'))
s.l(150.8, sfx='chime', html="<div class='a bub blu' style='left:800px;top:560px;width:240px;text-align:center;font-size:20px'>YES please! 🙌</div>")
s.l(151.0, pill(524, 628, "🔁 Repeat job booked", 'g', 19), sfx=False)
s.l(151.7, sfx='chime', html=card(1110, 390, 560, 175, "<div style='padding:20px 24px'><div class='mut' style='font-size:17px'>New referral</div><div style='font-size:26px;font-weight:800;margin:4px 0'>Mike sent his neighbour 🏡</div><div style='font-size:20px;color:#374151'>Jessica R. · \"Mike said you're the guy. My brakes are squeaking.\"</div></div>", 'border-radius:16px;'))
s.l(155.0, pill(1110, 640, "+ more jobs", 'y', 30), sfx='twinkle')
s.l(156.7, pill(1340, 640, "$0 on new leads", 'g', 28), sfx='chime')

# ============ S20 Google Ads switch (v3b 123-128)
s = Scene(158.8, 165.25)
for i, (lab, t) in enumerate([("✓ Reviews", 159.3), ("✓ Posting", 159.75), ("✓ Website", 160.2)]):
    s.l(t, pill(560 + i * 270, 70, lab, 'g', 27), sfx='tick')
def tog(on):
    knob = "right:8px;" if on else "left:8px;"
    sub = "<div style='color:#16a34a;font-size:22px;font-weight:600'>Live in your area</div>" if on else "<div class='mut' style='font-size:22px'>Off</div>"
    return card(560, 250, 820, 230, f"""<div class='row' style='padding:50px 50px;gap:30px'><div style='width:90px;height:90px;border-radius:18px;background:#eef2ff;font-size:48px;display:flex;align-items:center;justify-content:center'>📢</div>
<div style='flex:1'><div style='font-size:46px;font-weight:900;line-height:1.05'>Local Google Ads</div>{sub}</div>
<div style='position:relative;width:170px;height:88px;border-radius:44px;background:{'#22c55e' if on else '#d1d5db'}'><div class='a' style='top:8px;{knob}width:72px;height:72px;border-radius:50%;background:#fff'></div></div></div>""", 'border-radius:18px;')
s.l(160.6, tog(False), out=161.75)
s.l(161.75, tog(True), anim='none', sfx='chime')
s.l(162.2, pill(820, 540, "🚀 Ads switched on", 'y', 30), sfx='twinkle')
s.l(163.6, pill(780, 630, "📈 Revenue even higher", 'g', 30), sfx='chime')
s.cursor((160.4, 1500, 980), (161.55, 1250, 375), (165.25, 1260, 380))
s.click(161.7)

# ============ S21 sponsored (v3b 128-133)
s = Scene(165.25, 169.75)
sa = lambda q: f"<div class='card' style='left:470px;top:150px;width:1000px;height:640px;border-radius:20px'><div class='row' style='padding:24px 32px;gap:16px;font-size:28px;border-bottom:1px solid #eef0f4'>{G(32)} {q}</div></div>"
s.typing(165.3, 165.8, 'auto repair near me', sa)
s.l(165.9, f"""<div class='a' style='left:494px;top:250px;width:952px;height:200px;background:#fdf6dc;border:4px solid #f3b200;border-radius:12px;padding:20px 26px'>
<div style='font-size:19px;font-weight:800'>Sponsored</div><div class='row' style='gap:18px;margin-top:10px'><div style='width:150px;height:56px;border-radius:8px;background:#0f1b3d;display:flex;align-items:center;justify-content:center'><img src='{I['cl_logo']}' style='height:46px'></div>
<div style='font-size:34px;font-weight:700;color:#1f1fa3'>Clauser's Service Center</div></div><div style='font-size:22px;margin-top:10px'>{stars(5,22)} 5.0 (100) · Open now · Auburn, PA</div>
<div class='a' style='right:26px;top:40px;background:#22c55e;color:#fff;font-weight:800;font-size:26px;padding:14px 30px;border-radius:12px'>📞 Call</div></div>""")
for i in range(3):
    s.l(166.15 + i * 0.15, sfx=False, html=f"<div class='a' style='left:500px;top:{490+i*95}px;width:940px;height:95px'><div class='a' style='left:30px;top:22px;width:48px;height:48px;border-radius:50%;background:#e5e7eb'></div><div class='a sk1' style='left:110px;top:26px;width:330px'></div><div class='a sk2' style='left:110px;top:54px;width:520px'></div></div>")
s.l(166.6, pill(1500, 230, "📍 Nearby customer", 'w', 28), sfx='chime')
s.l(168.2, pill(1500, 330, "📞 They call you", 'g', 28), sfx='chime')
s.cursor((166.3, 1600, 980), (167.6, 1380, 310), (169.7, 1385, 315))
s.click(167.9)

# ============ S22 US map (v3b 133-150)
s = Scene(169.8, 186.45)
M = json.load(open(f'{H}/v4/usmap.json'))
MS, MX, MY = 0.86, 640, 250
def mapsvg(ids=None, base=False):
    paths = ''
    for k, v in M['states'].items():
        if base: paths += f"<path d='{v['d']}' fill='#1f3a75' stroke='#4a68a8' stroke-width='1.2'/>"
        elif k in ids: paths += f"<path d='{v['d']}' fill='#e6b022' stroke='#f3b200' stroke-width='1.5'/>"
    return f"<svg class='a' style='left:{MX}px;top:{MY}px' width='{M['W']*MS}' height='{M['H']*MS}' viewBox='0 0 {M['W']} {M['H']}'>{paths}</svg>"
def cen(k): c = M['states'][k]['c']; return MX + c[0] * MS, MY + c[1] * MS
s.l(169.9, "<div class='h' style='top:40px;font-size:56px'>It's not just <b>Brendan</b></div>")
s.l(170.0, mapsvg(base=True), anim='fade', sfx=False)
s.l(171.5, sfx=False, html="<div class='a' style='left:0;width:1920px;top:122px;text-align:center;color:#a5b4d8;font-size:22px;font-weight:500'>The same system, running for local businesses across the US</div>", out=182.9)
s.l(182.9, "<div class='a' style='left:0;width:1920px;top:112px;text-align:center'><span class='pill y' style='position:static;font-size:30px'>Different trades · Same problem · Same fix</span></div>", anim='fade', sfx='twinkle')
cl = [('42', I['cl_logo'], 'Auto repair shop', 'Pennsylvania', 170.9, (70, -10)), ('06', I['lg_at'], 'HVAC', 'California', 173.1, (-200, -235)),
      ('36', I['lg_oc'], 'Oil change', 'New York', 176.0, (-60, -250)), ('39', I['lg_bb'], 'Handyman', 'Ohio', 177.7, (-300, -230)),
      ('13', I['lg_a1'], 'Mobile mechanic', 'Georgia', 179.8, (70, 40)), ('01', I['lg_pw'], 'Mobile detailer', 'Alabama', 181.7, (-310, 40))]
for sid, lg, tr, stn, t, (ox, oy) in cl:
    cx, cy = cen(sid)
    s.l(t, sfx='bloop', anim='fade', html=mapsvg([sid]) + f"<div class='a' style='left:{cx-11}px;top:{cy-11}px;width:22px;height:22px;border-radius:50%;background:#fff;border:5px solid #e0364f'></div>")
    s.l(t, f"<div class='a' style='left:{cx-40}px;top:{cy-40}px;width:80px;height:80px;border-radius:50%;border:3px solid rgba(255,255,255,.7)'></div>", out=t + 1.2, anim='fade', sfx=False)
    s.l(t + 0.25, sfx='ping', html=f"<div class='a' style='left:{cx+ox}px;top:{cy+oy}px;width:230px;height:140px;border-radius:12px;background:#14213f;border:2px solid #3a5797;box-shadow:0 14px 40px rgba(0,0,0,.5);text-align:center;padding-top:12px'><img src='{lg}' style='height:58px;max-width:200px;object-fit:contain'><div style='color:#fff;font-weight:800;font-size:21px;margin-top:4px'>{tr}</div><div style='color:#8fb0ff;font-size:18px'>📍 {stn}</div></div>")

# ============ S23 nutshell + offer (v3b 150-159)
s = Scene(186.5, 196.6)
s.l(186.6, "<div class='h' style='top:120px;font-size:48px'>In a nutshell</div>")
tiles = [("📈", "Rank higher", 187.2), ("📞", "More calls", 188.3), ("📥", "More leads", 189.3), ("💰", "More jobs", 190.3)]
for i, (e, lab, t) in enumerate(tiles):
    s.l(t, sfx='chime', html=f"<div class='card' style='left:{468+i*348}px;top:252px;width:330px;height:296px;border-radius:14px;border:5px solid #f3b200;text-align:center;padding-top:62px'><div style='font-size:96px;line-height:1'>{e}</div><div style='font-size:32px;font-weight:800;margin-top:22px'>{lab}</div></div>")
s.l(191.7, pill(560, 640, "🎁 2-week free trial", 'y', 28), sfx='chime')
s.l(193.4, pill(930, 640, "✓ No contract", 'dk', 28))
s.l(194.6, pill(1200, 640, "✓ Cancel anytime", 'dk', 28))

# ============ S24 testimonials (the site's client reviews section, "Check out our testimonials.")
s = Scene(196.6, 199.7)
s.l(196.65, "<img class='a' src='file:///home/claude/v4/testi/head.png' style='left:487px;top:82px;width:918px'>", sfx='bloop')
s.l(196.95, "<img class='a' src='file:///home/claude/v4/testi/card0.png' style='left:484px;top:289px;width:212px'>", anim='pop', sfx='bloop')
s.l(197.12, "<img class='a' src='file:///home/claude/v4/testi/card1.png' style='left:714px;top:339px;width:212px'>", anim='pop', sfx='bloop')
s.l(197.29, "<img class='a' src='file:///home/claude/v4/testi/card2.png' style='left:944px;top:289px;width:212px'>", anim='pop', sfx='bloop')
s.l(197.46, "<img class='a' src='file:///home/claude/v4/testi/card3.png' style='left:1173px;top:339px;width:212px'>", anim='pop', sfx='bloop')
s.l(197.63, "<img class='a' src='file:///home/claude/v4/testi/card4.png' style='left:1403px;top:289px;width:212px'>", anim='pop', sfx='bloop')
s.l(197.80, "<img class='a' src='file:///home/claude/v4/testi/card5.png' style='left:1632px;top:339px;width:212px'>", anim='pop', sfx='bloop')

# ============ S25 book a call (v3b 159-end)
s = Scene(199.7, 206.4)
K = 1420 / 1440
s.l(199.75, browser(430, 44, 1420, 852, 'serviceflowsystems.cloud', I['sfs_home'], 1420))
bx, by, bw, bh = 430 + 265 * K, 90 + 681 * K, 277 * K, 57 * K
s.l(201.0, sfx=False, html=f"<div class='a' style='left:{bx-40}px;top:{by-24}px;width:{bw+80}px;height:{bh+48}px;border:3px solid rgba(255,255,255,.75);border-radius:999px'></div>")
s.l(201.2, sfx='twinkle', html=f"<div class='pill y' style='left:{bx+bw+70}px;top:{by-28}px;font-size:44px;padding:18px 40px'>👇 Book a quick call below</div>")
s.cursor((199.8, 1500, 980), (200.8, bx + bw * .6, by + bh * .6), (206.4, bx + bw * .6 + 4, by + bh * .6 + 3))
s.click(200.95)


def build_feed():
    """Tall Google-profile feed image for the phone in S12."""
    html = f"""<html><head><meta charset='utf-8'><style>{CSS} body{{width:404px;height:auto;background:#fff}}</style></head><body style='width:404px'>
<img src='{I['hero']}' style='width:404px;height:200px;object-fit:cover;display:block'>
<div style='padding:16px 18px;border-bottom:8px solid #f1f5f9'><div class='row' style='gap:12px'><div style='width:58px;height:58px;border-radius:50%;background:#0f1b3d;display:flex;align-items:center;justify-content:center;overflow:hidden'><img src='{I['cl_logo']}' style='width:50px'></div>
<div><div style='font-size:22px;font-weight:800'>Clauser's Service Center</div><div class='mut' style='font-size:15px'>Auto repair shop · Auburn, PA</div><div style='font-size:16px'>{stars(5,16)} 5.0 · 100 reviews</div></div></div></div>"""
    posts = [("2d", "Brake job done ✅ Pads and rotors, back on the road.", 'job1'), (None, "★★★★★ \"Brendan is simply the best! He's honest and cares about his customers.\"", None),
             ("4d", "Rust repair and welding done right 🔧", 'job3'), (None, "★★★★★ \"Great experience, very open and honest about pricing!\"", None), ("5d", "Suspension work finished today", 'job4'), (None, "★★★★★ \"Does the job right, and fast.\"", None)]
    for d, tx, im in posts:
        if im:
            html += f"<div style='padding:12px 18px 8px'><div class='row' style='gap:10px'><div style='width:34px;height:34px;border-radius:50%;background:#0f1b3d;display:flex;align-items:center;justify-content:center;overflow:hidden'><img src='{I['cl_logo']}' style='width:30px'></div><div><div style='font-size:15px;font-weight:700'>Clauser's Service Center</div><div class='mut' style='font-size:12px'>{d}</div></div></div><div style='font-size:15px;margin-top:8px'>{tx}</div></div><img src='{I[im]}' style='width:404px;height:230px;object-fit:cover;display:block'>"
        else:
            html += f"<div style='padding:14px 18px;font-size:15px;border-bottom:1px solid #eee'><span class='stars'>{tx[:5]}</span>{tx[5:]}</div>"
    html += "</body></html>"
    return html


if __name__ == '__main__':
    from playwright.sync_api import sync_playwright
    only = set(sys.argv[1:])
    os.makedirs(f'{H}/v4/png2', exist_ok=True)
    meta = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--allow-file-access-from-files'])
        pg = b.new_page(viewport={'width': 1920, 'height': 1080})
        if not only or 'feed' in only:
            fp = b.new_page(viewport={'width': 404, 'height': 900})
            open('/tmp/feed.html', 'w').write(build_feed()); fp.goto('file:///tmp/feed.html'); fp.wait_for_timeout(400)
            fp.screenshot(path=f'{H}/v4/shots/feed.png', full_page=True)
            from PIL import Image as _I; _im=_I.open(f'{H}/v4/shots/feed.png'); _im.crop((0,0,404,_im.height)).save(f'{H}/v4/shots/feed.png')
        for si, sc in enumerate(SCENES):
            ls = []
            for li, L in enumerate(sc.L):
                d = {k: v for k, v in L.items() if k != 'html'}
                if 'html' in L:
                    fn = f'{H}/v4/png2/s{si:02d}_{li:03d}.png'
                    if not only or str(si) in only:
                        open('/tmp/l.html', 'w').write(L['html'])
                        pg.goto('file:///tmp/l.html'); pg.wait_for_timeout(60)
                        pg.screenshot(path=fn, omit_background=True)
                    d['png'] = fn
                ls.append(d)
            meta.append(dict(a=sc.a, e=sc.e, layers=ls, cursor=sc.cur, clicks=sc.clicks))
        b.close()
    json.dump(meta, open(f'{H}/v4/scenes2.json', 'w'))
    print(len(meta), 'scenes', sum(len(m['layers']) for m in meta), 'layers')
