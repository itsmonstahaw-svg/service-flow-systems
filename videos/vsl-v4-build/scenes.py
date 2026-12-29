"""VSL v4 scene builder. Each scene = list of states (time, html). Rendered to transparent 1920x1080 PNGs."""
import json, os, sys
H = '/home/claude'
U = lambda p: 'file://' + p
IMG = {
 'sfs_home': f'{H}/v4/shots/sfs_home.jpg', 'sfs_book': f'{H}/v4/shots/sfs_book.jpg',
 'cl_home': f'{H}/v4/shots/cl_home.jpg', 'cl_brake': f'{H}/v4/shots/cl_brake.jpg', 'cl_contact': f'{H}/v4/shots/cl_contact.jpg', 'form': f'{H}/v4/shots/form.jpg',
 'brendan': '/mnt/user-data/outputs/Clauser_Review_Photo.jpg', 'dad': '/mnt/user-data/uploads/9e53e436-image.png',
 'award': "/mnt/user-data/uploads/Downloads/BusinessRate Award for Clauser’s Service Center (1).png",
 'cl_logo': f'{H}/clausers-service-center/public/images/logo.png', 'hero': f'{H}/clausers-service-center/public/images/hero-800.jpg',
 'rv1': f'{H}/clausers-social/reviews/review-01-dakota-brendle.jpg', 'rv3': f'{H}/clausers-social/reviews/review-03-trisha-dewitt.jpg',
 'rv5': f'{H}/clausers-social/reviews/review-05-rhonda-yost.jpg',
 'job1': f'{H}/clausers-service-center/public/images/brake-repair.jpg', 'job2': f'{H}/clausers-service-center/public/images/engine-repair.jpg',
 'job3': f'{H}/clausers-service-center/public/images/welding-rust-repair.jpg', 'job4': f'{H}/clausers-service-center/public/images/suspension-repair.jpg',
 'job5': f'{H}/clausers-service-center/public/images/exhaust-muffler-repair.jpg',
 'lg_a1': f'{H}/a1-auto-mobile-repair/public/images/logo.png', 'lg_at': f'{H}/air-time-mechanical/public/images/logo.png',
 'lg_pw': f'{H}/powers-mobile-auto-detailing/public/images/logo.png', 'lg_bb': f'{H}/big-brother-company/public/images/logo.png',
 'lg_oc': f'{H}/oil-change-on-wheels/public/images/logo.png', 'sfs_logo': f'{H}/service-flow-systems/images/logo.png',
 't4': f'{H}/service-flow-systems/images/testimonials/testimonial-4-poster.jpg', 't5': f'{H}/service-flow-systems/images/testimonials/testimonial-5-poster.jpg',
 't6': f'{H}/service-flow-systems/images/testimonials/testimonial-6-poster.jpg', 'ta': f'{H}/service-flow-systems/images/testimonials/armando-thumb.webp',
 'tb': f'{H}/service-flow-systems/images/testimonials/blair-thumb.webp', 'tm': f'{H}/service-flow-systems/images/testimonials/matt-thumb.webp',
}
I = {k: U(v) for k, v in IMG.items()}

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:1080px;background:transparent;font-family:Inter,'Inter Display',sans-serif;color:#0f172a;overflow:hidden}
.abs{position:absolute}
.card{background:#fff;border-radius:26px;box-shadow:0 30px 80px rgba(0,0,0,.45)}
.chip{position:absolute;display:inline-flex;align-items:center;gap:10px;padding:14px 26px;border-radius:999px;font-weight:800;font-size:28px;background:#f6c343;color:#1b1400;box-shadow:0 12px 30px rgba(0,0,0,.35);white-space:nowrap}
.chip.dark{background:rgba(255,255,255,.12);color:#fff;border:2px solid rgba(255,255,255,.28);box-shadow:none}
.chip.green{background:#22c55e;color:#03210e}
.chip.red{background:#ef4444;color:#fff}
.chip.blue{background:#2563eb;color:#fff}
.title{position:absolute;left:0;width:1920px;text-align:center;color:#fff;font-weight:900;font-size:58px;letter-spacing:-1px}
.title b{color:#f6c343}
.browser{position:absolute;background:#fff;border-radius:18px;overflow:hidden;box-shadow:0 30px 90px rgba(0,0,0,.5)}
.browser .bar{height:46px;background:#eef1f5;display:flex;align-items:center;padding:0 18px;gap:9px}
.browser .bar i{width:13px;height:13px;border-radius:50%;background:#f87171;display:inline-block}
.browser .bar i:nth-child(2){background:#fbbf24}.browser .bar i:nth-child(3){background:#34d399}
.browser .bar span{margin-left:18px;background:#fff;border-radius:8px;padding:6px 16px;font-size:17px;color:#475569;width:60%}
.browser img{display:block;width:100%}
.phone{position:absolute;width:420px;height:830px;border-radius:64px;background:#0b0b0f;padding:14px;box-shadow:0 40px 100px rgba(0,0,0,.55)}
.screen{position:relative;width:100%;height:100%;background:#fff;border-radius:54px;overflow:hidden}
.notch{position:absolute;top:14px;left:50%;transform:translateX(-50%);width:126px;height:36px;background:#0b0b0f;border-radius:20px;z-index:5}
.sb{display:flex;justify-content:space-between;padding:22px 36px 0;font-weight:700;font-size:19px;height:60px}
.stars{color:#f5b400;letter-spacing:2px}
.muted{color:#64748b}
.row{display:flex;align-items:center;gap:16px}
.bub{border-radius:22px;padding:14px 18px;font-size:20px;line-height:1.35;max-width:300px}
.in{background:#e9e9ee;color:#111;align-self:flex-start}
.out{background:#0a84ff;color:#fff;align-self:flex-end}
"""

def page(body):
    return f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"

def browser(x, y, w, img, url, h=None, extra=''):
    hs = f'height:{h}px;' if h else ''
    return f"<div class='browser' style='left:{x}px;top:{y}px;width:{w}px;{hs}'><div class='bar'><i></i><i></i><i></i><span>{url}</span></div><img src='{img}' {extra}></div>"

def phone(x, y, inner, dark=False):
    bg = '#111' if dark else '#fff'
    col = '#fff' if dark else '#111'
    return f"<div class='phone' style='left:{x}px;top:{y}px'><div class='screen' style='background:{bg};color:{col}'><div class='notch'></div><div class='sb'><span>9:41</span><span>●●● ▮</span></div>{inner}</div></div>"

def chip(x, y, text, cls=''):
    return f"<div class='chip {cls}' style='left:{x}px;top:{y}px'>{text}</div>"

def gsearch(x, y, w, query, rows, ad=None, hi=None):
    r = ''
    if ad:
        r += f"""<div style='padding:20px 26px;border-bottom:1px solid #e5e7eb;background:#fffbea'>
<div style='font-size:16px;font-weight:800;color:#111'>Sponsored</div>
<div class='row' style='justify-content:space-between'><div><div style='font-size:26px;color:#1a0dab;font-weight:700'>{ad[0]}</div>
<div style='font-size:19px' class='muted'>{ad[1]}</div><div style='font-size:20px'><span class='stars'>★★★★★</span> 5.0 (100) · Open now</div></div>
<div style='background:#1a73e8;color:#fff;font-weight:800;font-size:22px;padding:14px 26px;border-radius:999px'>📞 Call</div></div></div>"""
    for i, (name, rating, n, note) in enumerate(rows):
        st = 'background:#fff8e1;outline:4px solid #f6c343;outline-offset:-4px;' if hi == i else ''
        op = '' if hi is None or hi == i else 'opacity:.55;'
        full = int(round(rating))
        r += f"""<div style='padding:20px 26px;border-bottom:1px solid #eef0f3;{st}{op}'>
<div class='row' style='justify-content:space-between'><div><div style='font-size:26px;font-weight:700;color:#1a0dab'>{name}</div>
<div style='font-size:21px'>{rating:.1f} <span class='stars'>{'★'*full}{'☆'*(5-full)}</span> <span class='muted'>({n})</span></div>
<div class='muted' style='font-size:18px'>Auto repair shop · Auburn, PA</div></div><div style='font-size:20px;font-weight:700'>{note}</div></div></div>"""
    return f"""<div class='card abs' style='left:{x}px;top:{y}px;width:{w}px;overflow:hidden'>
<div style='padding:22px 26px;border-bottom:1px solid #e5e7eb' class='row'><span style='font-size:30px;font-weight:900'><span style='color:#4285f4'>G</span><span style='color:#ea4335'>o</span><span style='color:#fbbc05'>o</span><span style='color:#4285f4'>g</span><span style='color:#34a853'>l</span><span style='color:#ea4335'>e</span></span>
<div style='flex:1;border:2px solid #dfe1e5;border-radius:999px;padding:12px 22px;font-size:22px'>🔍 {query}</div></div>{r}</div>"""

S = []   # (start, end, [(t, html)])
def scene(a, b, states):
    S.append((a, b, states))

# ---------- S1 intro: SFS site + name tag
nt = chip(58, 600, "Michael · Owner, Service Flow Systems", 'dark')
scene(0.0, 6.9, [(0.0, page(browser(520, 70, 1250, I['sfs_home'], 'serviceflowsystems.cloud') + nt))])
# S1b local pack: other guy with 80
rows = [("The other shop", 4.8, 80, "<span style='color:#16a34a'>📞 Calling…</span>"), ("Your shop", 4.0, 9, "")]
b1 = gsearch(640, 160, 900, 'auto repair near me', rows, hi=0)
scene(6.9, 11.6, [(6.9, page(b1)), (8.1, page(b1 + chip(700, 640, "❌ Losing jobs every week", 'red')))])
# S2 Brendan
bp = f"""<div class='card abs' style='left:640px;top:90px;width:470px;height:600px;overflow:hidden;border:5px solid #fff'><img src='{I['brendan']}' style='width:100%;height:100%;object-fit:cover;object-position:50% 30%'></div>
<div class='card abs' style='left:1150px;top:250px;padding:26px 32px;width:520px'><div style='font-size:40px;font-weight:900'>Brendan</div><div style='font-size:24px' class='muted'>Owner, Clauser's Service Center</div><div style='font-size:22px' class='muted'>Auburn, PA · family-owned 54 years</div></div>"""
st34 = f"<div class='card abs' style='left:1150px;top:470px;padding:22px 30px'><div style='font-size:22px' class='muted'>When he started with us</div><div style='font-size:44px;font-weight:900'>34 <span style='font-size:30px'>Google reviews</span></div></div>"
scene(11.7, 17.2, [(11.7, page(bp)), (15.6, page(bp + st34))])
# S3 award
aw = f"<img class='abs' src='{I['award']}' style='left:{960-337+150}px;top:40px;height:900px;border-radius:14px;box-shadow:0 30px 90px rgba(0,0,0,.6)'>"
scene(17.3, 21.8, [(17.3, page(aw)), (19.2, page(aw + chip(1380, 470, "🏆 Best Auto Repair Shop<br>in Auburn, PA", '').replace("white-space:nowrap", "")))])
# S4 timer
tm = """<div class='abs' style='left:870px;top:230px;width:360px;height:360px;border-radius:50%;border:18px solid rgba(255,255,255,.15)'></div>
<div class='abs' style='left:870px;top:230px;width:360px;height:360px;border-radius:50%;border:18px solid #f6c343;border-right-color:transparent;transform:rotate(45deg)'></div>
<div class='abs' style='left:870px;top:345px;width:360px;text-align:center;color:#fff;font-size:110px;font-weight:900'>2:00</div>
<div class='title' style='top:650px;left:150px'>Here's <b>exactly</b> how we did it</div>"""
scene(21.8, 25.6, [(21.8, page(tm))])
# S5 google ranks reviews first
rows5 = [("Clauser's Service Center", 5.0, 100, "⭐ Top"), ("Other auto shop", 4.6, 23, ""), ("Another garage", 4.3, 11, "")]
g5 = gsearch(620, 140, 920, 'auto repair auburn pa', rows5, hi=0)
scene(25.7, 31.6, [(25.7, page(g5)), (27.9, page(g5 + chip(700, 640, "Google ranks the most-reviewed first")))])
# S6 past customer list
names = ["Dakota", "Brad", "Trisha", "Shelby", "Rhonda", "Amanda"]
def plist(sent):
    rr = ''
    for i, n in enumerate(names):
        c = "<span style='background:#dcfce7;color:#15803d;font-weight:800;padding:6px 14px;border-radius:999px;font-size:18px'>Texted ✓</span>" if sent else "<span class='muted' style='font-size:18px'>Not asked yet</span>"
        rr += f"<div class='row' style='justify-content:space-between;padding:14px 0;border-bottom:1px solid #eef0f3'><div style='font-size:24px;font-weight:700'>{n} {'ABCDEFG'[i]}.</div>{c}</div>"
    return f"<div class='card abs' style='left:700px;top:110px;width:620px;padding:26px 34px'><div style='font-size:30px;font-weight:900;margin-bottom:8px'>Brendan's past customers</div>{rr}</div>"
scene(32.3, 36.0, [(32.3, page(plist(False))), (34.4, page(plist(True) + chip(1360, 300, "Every single one")))])
# S7 SMS with card photo
sms = f"""<div style='padding:10px 20px;text-align:center;font-weight:700;font-size:20px;border-bottom:1px solid #eee'>Clauser's Service Center</div>
<div style='display:flex;flex-direction:column;gap:12px;padding:18px'>
<div class='in' style='border-radius:22px;overflow:hidden;width:300px'><img src='{I['dad']}' style='width:300px;display:block'></div>
<div class='bub in'>Hey Dad, this is Brendan! I hope you had a great experience with Clauser's 🙏 Would you leave us a quick review?</div></div>"""
p7 = phone(740, 60, sms)
scene(36.0, 40.8, [(36.0, page(p7)), (37.9, page(p7 + chip(1220, 330, "📸 Their name on the card")))])
# S8 34 -> 100
def ba(after):
    s = f"""<div class='card abs' style='left:560px;top:200px;width:420px;padding:34px;text-align:center;opacity:.85'><div class='muted' style='font-size:24px;font-weight:800'>BEFORE</div><div style='font-size:120px;font-weight:900'>34</div><div style='font-size:28px'>Google reviews</div></div>"""
    if after:
        s += """<div class='abs' style='left:1010px;top:330px;color:#f6c343;font-size:90px;font-weight:900'>→</div>
<div class='card abs' style='left:1130px;top:170px;width:460px;padding:34px;text-align:center;outline:6px solid #f6c343'><div style='font-size:24px;font-weight:800;color:#b45309'>AFTER</div><div style='font-size:150px;font-weight:900'>100</div><div style='font-size:28px'><span class='stars'>★★★★★</span> 5.0</div></div>"""
    return s
scene(40.8, 46.9, [(40.8, page(ba(False))), (44.9, page(ba(True))), (45.6, page(ba(True) + chip(880, 620, "34 → 100 in 4 weeks")))])
# S9 gate
g1 = """<div class='card abs' style='left:560px;top:150px;width:420px;padding:28px;text-align:center'><div class='stars' style='font-size:52px'>★★★★★</div><div style='font-size:26px;font-weight:700'>4–5 stars</div></div>
<div class='abs' style='left:1010px;top:190px;color:#fff;font-size:70px;font-weight:900'>→</div>
<div class='card abs' style='left:1110px;top:150px;width:460px;padding:28px;text-align:center'><div style='font-size:44px;font-weight:900'><span style='color:#4285f4'>G</span><span style='color:#ea4335'>o</span><span style='color:#fbbc05'>o</span><span style='color:#4285f4'>g</span><span style='color:#34a853'>l</span><span style='color:#ea4335'>e</span></div><div style='font-size:24px;font-weight:700'>Posted publicly</div></div>"""
g2 = """<div class='card abs' style='left:560px;top:420px;width:420px;padding:28px;text-align:center'><div style='font-size:52px;color:#f5b400'>★<span style='color:#d1d5db'>★★★★</span></div><div style='font-size:26px;font-weight:700'>1–3 stars</div></div>
<div class='abs' style='left:1010px;top:460px;color:#fff;font-size:70px;font-weight:900'>→</div>
<div class='card abs' style='left:1110px;top:420px;width:460px;padding:28px;text-align:center'><div style='font-size:44px'>🔒</div><div style='font-size:24px;font-weight:700'>Private feedback<br>only he sees it</div></div>"""
scene(46.9, 57.6, [(46.9, page(g1)), (52.8, page(g1 + g2))])
# S10 chain
def chain(n):
    items = ["⭐ More reviews", "📈 Rank higher", "📞 More calls"]
    s = ''
    for i in range(n):
        s += chip(560 + i * 400, 380, items[i], '' if i == n - 1 else 'dark')
        if i < n - 1: s += f"<div class='abs' style='left:{560+i*400+330}px;top:372px;color:#fff;font-size:56px;font-weight:900'>→</div>"
    return page(s)
scene(57.6, 61.4, [(57.6, chain(1)), (59.0, chain(2)), (60.2, chain(3))])
# S11 social posts
def post(x, plat, img):
    hdr = {'fb': "<span style='background:#1877f2;color:#fff;border-radius:50%;width:38px;height:38px;display:inline-flex;align-items:center;justify-content:center;font-weight:900;font-size:24px'>f</span> Facebook",
           'ig': "<span style='background:linear-gradient(45deg,#f58529,#dd2a7b,#8134af);color:#fff;border-radius:10px;width:38px;height:38px;display:inline-flex;align-items:center;justify-content:center;font-weight:900;font-size:20px'>◎</span> Instagram",
           'g': "<span style='font-weight:900;font-size:30px;color:#4285f4'>G</span> Google"}[plat]
    return f"<div class='card abs' style='left:{x}px;top:120px;width:400px;overflow:hidden'><div class='row' style='padding:16px 20px;font-weight:800;font-size:22px'>{hdr}</div><img src='{img}' style='width:400px;display:block'></div>"
p1, p2, p3 = post(470, 'fb', I['rv1']), post(900, 'ig', I['rv3']), post(1330, 'g', I['rv5'])
strip = "".join(f"<img class='abs' src='{I[k]}' style='left:{560+i*250}px;top:690px;width:230px;height:150px;object-fit:cover;border-radius:14px;border:4px solid #fff'>" for i, k in enumerate(['job1', 'job2', 'job3', 'job4', 'job5']))
scene(61.4, 70.3, [(61.4, page(p1)), (64.8, page(p1 + p2)), (65.6, page(p1 + p2 + p3)), (66.9, page(p1 + p2 + p3 + strip + chip(820, 600, "+ job photos every single day")))])
# S12 google profile phone
gp = f"""<img src='{I['hero']}' style='width:100%;height:190px;object-fit:cover;display:block'>
<div style='padding:16px 22px'><div class='row'><img src='{I['cl_logo']}' style='width:70px;height:70px;border-radius:50%;background:#111;object-fit:contain'><div><div style='font-size:24px;font-weight:900'>Clauser's Service Center</div><div class='muted' style='font-size:17px'>Auto repair shop · Auburn, PA</div></div></div>
<div style='font-size:20px;margin-top:8px'><span class='stars'>★★★★★</span> 5.0 · 100 reviews</div></div>
<div style='border-top:8px solid #f1f5f9;padding:16px 22px'><div style='font-size:19px'><span class='stars'>★★★★★</span> "Brendan is simply the best! He's honest and cares about his customers."</div>
<img src='{I['job1']}' style='width:100%;height:230px;object-fit:cover;border-radius:12px;margin-top:10px'></div>
<div style='position:absolute;bottom:30px;left:22px;right:22px;background:#1a73e8;color:#fff;text-align:center;font-weight:800;font-size:24px;padding:16px;border-radius:16px'>📞 Call now</div>"""
p12 = phone(760, 60, gp)
other = """<div class='card abs' style='left:1260px;top:500px;width:420px;padding:24px;filter:grayscale(1);opacity:.85'><div style='font-size:24px;font-weight:800'>The other guy's page</div><div class='muted' style='font-size:20px'>★★★★☆ 4.1 · 12 reviews</div><div style='font-size:20px;margin-top:8px'>Last post: <b>2019</b></div></div>"""
c1, c2, c3 = chip(1250, 170, "😊 Happy customers"), chip(1250, 250, "🔧 Real work"), chip(1250, 330, "🤝 They trust you faster", 'green')
scene(70.3, 82.6, [(70.3, page(p12)), (73.2, page(p12 + c1)), (74.3, page(p12 + c1 + c2)), (76.4, page(p12 + c1 + c2 + c3)), (78.6, page(p12 + c1 + c2 + c3 + other))])
# S13 incoming / missed call
def callscr(missed):
    if not missed:
        inner = """<div style='text-align:center;padding-top:150px'><div style='font-size:24px;opacity:.7'>Incoming call…</div><div style='font-size:42px;font-weight:800;margin-top:10px'>(570) 555-0148</div></div>
<div style='position:absolute;bottom:110px;left:0;right:0;display:flex;justify-content:space-around'><div style='width:90px;height:90px;border-radius:50%;background:#ef4444'></div><div style='width:90px;height:90px;border-radius:50%;background:#22c55e'></div></div>"""
    else:
        inner = """<div style='text-align:center;padding-top:150px'><div style='font-size:42px;font-weight:800'>(570) 555-0148</div><div style='width:110px;height:110px;border-radius:50%;border:5px solid #ef4444;color:#ef4444;font-size:64px;line-height:96px;margin:60px auto 16px'>✕</div><div style='font-size:30px;font-weight:800;color:#ef4444'>Missed call</div></div>"""
    return phone(740, 60, inner, dark=True)
k1, k2, k3 = chip(1240, 260, "🔧 With a customer?", 'dark'), chip(1240, 350, "🚗 Driving?", 'dark'), chip(1240, 440, "🚽 On the toilet?", 'dark')
scene(82.6, 90.6, [(82.6, page(callscr(False))), (84.6, page(callscr(False) + k1)), (85.9, page(callscr(False) + k1 + k2)), (87.0, page(callscr(False) + k1 + k2 + k3)), (88.4, page(callscr(True) + k1 + k2 + k3))])
# S14 text back
def tb(n):
    m = ["<div class='bub out'>Hey! Sorry I missed your call 🙏 What can we help you with? – Brendan, Clauser's</div>",
         "<div class='bub in'>Hi! My brakes are grinding. Can I bring it in tomorrow?</div>"]
    inner = "<div style='padding:10px 20px;text-align:center;font-weight:700;font-size:20px;border-bottom:1px solid #eee'>(570) 555-0148</div><div style='display:flex;flex-direction:column;gap:14px;padding:22px 18px'>" + ''.join(m[:n]) + "</div>"
    return phone(740, 60, inner)
scene(90.6, 101.9, [(90.6, page(tb(1) + chip(1230, 250, "⚡ Sent automatically, within seconds"))), (94.3, page(tb(2) + chip(1230, 250, "⚡ Sent automatically, within seconds"))),
                    (98.4, page(tb(2) + chip(1230, 250, "⚡ Sent automatically, within seconds") + chip(1230, 340, "✅ Lost lead → booked job", 'green')))])
# S15 website
svc = ["PA State Inspection", "Oil & Fluid Changes", "Tune-Ups", "Brake Repair", "Suspension Repair", "Exhaust & Muffler", "Welding & Rust Repair", "Check Engine Light", "Vehicle Diagnostics", "A/C & Heating", "Engine Repair"]
svl = "".join(f"<div style='font-size:21px;padding:7px 0;border-bottom:1px solid #eef0f3'>✓ {s}</div>" for s in svc)
svcard = f"<div class='card abs' style='left:1350px;top:120px;width:420px;padding:22px 28px'><div style='font-size:26px;font-weight:900;margin-bottom:6px'>A page for every service</div>{svl}</div>"
w15 = browser(470, 90, 1020, I['cl_home'], 'clauserservicecenter.com')
scene(101.9, 110.6, [(101.9, page(w15)), (105.4, page(w15 + svcard))])
# S16 search -> brake page
sb = """<div class='card abs' style='left:560px;top:380px;width:900px;padding:26px 32px' ><div class='row'><span style='font-size:40px;font-weight:900'><span style='color:#4285f4'>G</span><span style='color:#ea4335'>o</span><span style='color:#fbbc05'>o</span><span style='color:#4285f4'>g</span><span style='color:#34a853'>l</span><span style='color:#ea4335'>e</span></span><div style='flex:1;border:2px solid #dfe1e5;border-radius:999px;padding:16px 26px;font-size:30px'>🔍 brake repair in Auburn</div></div></div>"""
w16 = browser(470, 90, 1100, I['cl_brake'], 'clauserservicecenter.com/services/.../brake-repair')
scene(110.6, 117.9, [(110.6, page(sb)), (114.0, page(w16 + chip(1180, 700, "Brendan's brake repair page")))])
# S17 quote form + chat -> phone, not inbox
form = f"<div class='card abs' style='left:560px;top:90px;width:460px;overflow:hidden;padding:0'><img src='{I['form']}' style='width:460px;display:block'></div>"
lead = """<div style='padding:20px 18px'><div style='background:#f1f5f9;border-radius:20px;padding:18px'><div class='row' style='justify-content:space-between;font-size:16px' ><b>LEADCONNECTOR</b><span class='muted'>now</span></div>
<div style='font-weight:800;font-size:22px;margin-top:6px'>New lead: Mike</div><div style='font-size:19px'>\"Brake noise, can you look at it this week?\"</div></div></div>"""
p17 = phone(1100, 60, lead)
inbox = "<div class='card abs' style='left:1150px;top:620px;z-index:9;width:420px;padding:20px 26px;opacity:.9'><div style='font-size:22px;font-weight:800'>📧 Email inbox</div><div class='muted' style='font-size:19px'>1,284 unread</div><div class='abs' style='right:-20px;top:-24px;font-size:80px;color:#ef4444;font-weight:900'>✕</div></div>"
scene(117.9, 126.8, [(117.9, page(form)), (119.9, page(form + chip(600, 720, "💬 Chat widget", 'blue'))), (121.0, page(form + chip(600, 720, "💬 Chat widget", 'blue') + p17 + chip(1570, 420, "→ Straight to<br>your phone").replace('white-space:nowrap',''))),
                     (123.8, page(form + chip(600, 720, "💬 Chat widget", 'blue') + p17 + inbox))])
# S18
def three(n):
    it = ["🔎 More people find you", "📲 More people reach you", "🏁 You get to them first"]
    return page(''.join(chip(780, 230 + i * 110, it[i], '' if i == n - 1 else 'dark') for i in range(n)))
scene(126.8, 131.2, [(126.8, three(1)), (128.3, three(2)), (129.6, three(3))])
# S19 app
def app(n, done=False):
    rows = [("📞", "Missed call", "(570) 555-0148", "#ef4444"), ("💬", "Text", "Mike: brakes grinding", "#0a84ff"), ("f", "Facebook message", "Sarah: open Saturday?", "#1877f2"), ("📝", "Website form", "Dave: inspection quote", "#16a34a"), ("💭", "Chat widget", "Jen: check engine light", "#7c3aed")]
    rr = ''
    for i in range(n):
        ic, t, s, c = rows[i]
        rr += f"<div class='row' style='padding:16px 20px;border-bottom:1px solid #eef0f3'><div style='width:54px;height:54px;border-radius:50%;background:{c};color:#fff;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:24px'>{ic}</div><div><div style='font-weight:800;font-size:21px'>{t}</div><div class='muted' style='font-size:18px'>{s}</div></div></div>"
    inner = f"<div style='padding:8px 22px 14px;font-size:30px;font-weight:900'>Conversations</div>{rr}"
    s = phone(760, 60, inner)
    if done: s += chip(1250, 400, "✅ Every lead in one place", 'green')
    return page(s)
scene(131.2, 145.3, [(131.2, app(1)), (137.3, app(2)), (138.6, app(3)), (139.9, app(4)), (140.6, app(5)), (141.3, app(5, True))])
# S20 year follow-up
def year(n):
    nodes = ["Job done", "3 months", "6 months", "12 months"]
    s = "<div class='title' style='top:90px'>A full <b>year</b> of follow-up after every job</div><div class='abs' style='left:620px;top:262px;width:780px;height:6px;background:rgba(255,255,255,.25)'></div>"
    for i, nn in enumerate(nodes):
        s += f"<div class='abs' style='left:{600+i*260}px;top:240px;width:50px;height:50px;border-radius:50%;background:#f6c343;border:5px solid #fff'></div><div class='abs' style='left:{560+i*260}px;top:305px;width:130px;text-align:center;color:#fff;font-weight:700;font-size:22px'>{nn}</div>"
    s += "<div class='card abs' style='left:640px;top:390px;width:640px;padding:24px 28px;font-size:23px;line-height:1.4'><b>Clauser's Service Center</b><br>Hey Mike! Thanks again for choosing us. Here's a discount on your next visit, and the same for any friend you send our way 🙌</div>"
    ch = [chip(600, 640, "🔁 They come back"), chip(960, 640, "👨‍👩‍👧 Friends & family"), chip(780, 730, "💵 $0 on new leads", 'green')]
    return page(s + ''.join(ch[:n]))
scene(145.3, 158.7, [(145.3, year(0)), (150.7, year(1)), (151.7, year(2)), (154.9, year(3))])
# S21 google ads
rows21 = [("Other auto shop", 4.6, 23, ""), ("Another garage", 4.3, 11, "")]
g21 = gsearch(620, 120, 920, 'auto repair near me', rows21, ad=("Clauser's Service Center", "clauserservicecenter.com · Auburn, PA"))
scene(158.7, 169.7, [(158.7, page(g21)), (163.3, page(g21 + chip(700, 700, "⬆ Top of Google"))), (165.3, page(g21 + chip(700, 700, "⬆ Top of Google") + chip(1050, 700, "📞 Nearby customers call you", 'green')))])
# S22 clients
cl = [(I['cl_logo'], "Auto repair", "Pennsylvania"), (I['lg_at'], "HVAC", "California"), (I['lg_oc'], "Oil change", "New York"), (I['lg_bb'], "Handyman", "Ohio"), (I['lg_a1'], "Mobile mechanic", "Georgia"), (I['lg_pw'], "Mobile detailer", "Alabama")]
def clients(n, fix=False):
    s = "<div class='title' style='top:70px;left:130px'>It's not just <b>Brendan</b></div>"
    for i in range(n):
        lg, tr, stt = cl[i]
        x = 560 + (i % 3) * 400; y = 200 + (i // 3) * 270
        s += f"<div class='card abs' style='left:{x}px;top:{y}px;width:370px;height:240px;padding:20px;text-align:center'><img src='{lg}' style='height:110px;max-width:300px;object-fit:contain;background:#0f172a;border-radius:14px;padding:8px'><div style='font-size:26px;font-weight:900;margin-top:10px'>{tr}</div><div class='muted' style='font-size:21px'>{stt}</div></div>"
    if fix: s += chip(640, 770, "Different trades · Same problem · Same fix")
    return page(s)
scene(169.7, 186.4, [(169.7, clients(1)), (172.9, clients(2)), (175.1, clients(3)), (177.1, clients(4)), (178.9, clients(5)), (180.8, clients(6)), (182.9, clients(6, True))])
# S23 tiles
def tiles(n):
    t = [("📈", "Rank higher"), ("📞", "More calls"), ("📥", "More leads"), ("💰", "More jobs")]
    s = "<div class='title' style='top:150px;left:130px'>In a nutshell</div>"
    for i in range(n):
        s += f"<div class='card abs' style='left:{520+i*300}px;top:300px;width:270px;height:270px;text-align:center;padding-top:50px;outline:5px solid #f6c343'><div style='font-size:90px'>{t[i][0]}</div><div style='font-size:30px;font-weight:900'>{t[i][1]}</div></div>"
    return page(s)
scene(186.4, 191.3, [(186.4, tiles(1)), (188.2, tiles(2)), (189.2, tiles(3)), (190.2, tiles(4))])
# S24 offer
def offer(n):
    it = [("🎁 2-week free trial", ''), ("✍️ No contract", 'dark'), ("❌ Cancel anytime", 'dark')]
    return page(''.join(chip(800, 260 + i * 120, it[i][0], it[i][1]) for i in range(n)))
scene(191.3, 196.5, [(191.3, offer(1)), (193.3, offer(2)), (194.4, offer(3))])
# S25 testimonials
ts = ['t6', 't5', 't4', 'ta', 'tb', 'tm']
tg = "<div class='title' style='top:70px;left:130px'>Check out our <b>testimonials</b></div>" + "".join(
    f"<div class='abs' style='left:{560+(i%3)*400}px;top:{190+(i//3)*290}px;width:370px;height:260px;border-radius:20px;overflow:hidden;border:4px solid #fff;box-shadow:0 20px 50px rgba(0,0,0,.5)'><img src='{I[k]}' style='width:100%;height:100%;object-fit:cover'><div style='position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:76px;height:76px;border-radius:50%;background:rgba(0,0,0,.55);color:#fff;font-size:34px;text-align:center;line-height:76px'>▶</div></div>"
    for i, k in enumerate(ts))
scene(196.5, 199.6, [(196.5, page(tg))])
# S26 book a call
w26 = browser(520, 70, 1250, I['sfs_home'], 'serviceflowsystems.cloud')
scene(199.6, 206.4, [(199.6, page(w26 + chip(980, 760, "📅 Book a quick call below ↓")))])

if __name__ == '__main__':
    from playwright.sync_api import sync_playwright
    only = set(sys.argv[1:])
    os.makedirs('/home/claude/v4/png', exist_ok=True)
    meta = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--allow-file-access-from-files'])
        pg = b.new_page(viewport={'width': 1920, 'height': 1080})
        for si, (a, e, sts) in enumerate(S):
            st = []
            for k, (t, html) in enumerate(sts):
                fn = f'/home/claude/v4/png/s{si:02d}_{k}.png'
                if not only or str(si) in only:
                    open('/tmp/scene.html', 'w').write(html)
                    pg.goto('file:///tmp/scene.html'); pg.wait_for_timeout(250)
                    pg.screenshot(path=fn, omit_background=True)
                st.append([t, fn])
            meta.append([a, e, st])
        b.close()
    json.dump(meta, open('/home/claude/v4/scenes.json', 'w'))
    print(len(meta), 'scenes')
