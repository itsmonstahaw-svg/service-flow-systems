from playwright.sync_api import sync_playwright
H='file:///home/claude'
def html(label, n, after):
    lab_bg = '#f3b200' if after else '#2f3440'; lab_c = '#1b1400' if after else '#fff'
    return f"""<html><head><meta charset='utf-8'><style>
*{{margin:0;padding:0;box-sizing:border-box}} body{{width:600px;height:576px;background:#171c27;font-family:Roboto,Arial,sans-serif;position:relative;overflow:hidden}}
.a{{position:absolute}}
</style></head><body>
<div class='a' style='left:0;width:600px;top:16px;text-align:center'><span style='display:inline-block;background:{lab_bg};color:{lab_c};font-weight:800;font-size:31px;letter-spacing:1.5px;padding:6px 30px;border-radius:999px'>{label}</span></div>
<div class='a' style='left:28px;top:86px;width:550px;height:472px;border:7px solid #f3b200;background:#202124;overflow:hidden'>
 <div class='a' style='left:0;top:0;width:370px;height:282px;overflow:hidden'><img src='{H}/clausers-service-center/public/images/van.jpg' style='width:100%;height:100%;object-fit:cover;object-position:50% 55%'>
  <div class='a' style='left:0;right:0;bottom:0;height:90px;background:linear-gradient(transparent,rgba(0,0,0,.55))'></div>
  <div class='a' style='left:0;width:370px;bottom:18px;text-align:center;color:#fff;font-size:26px;font-weight:500;text-shadow:0 1px 4px rgba(0,0,0,.8)'>See photos</div></div>
 <div class='a' style='left:372px;top:0;width:164px;height:282px;overflow:hidden'><img src='{H}/v4/gbp/map.png' style='height:282px;margin-left:-180px'></div>
 <div class='a' style='left:6px;top:296px;color:#fff;font-size:37px;font-weight:500;white-space:nowrap'>Clauser's Service Center</div>
 <div class='a' style='left:6px;top:358px;color:#bdc1c6;font-size:27px;white-space:nowrap;display:flex;align-items:center;gap:6px'>5.0 <span style='color:#fbbc04;letter-spacing:1px;font-size:25px'>★★★★★</span>
   <span style='color:#8ab4f8;margin-left:6px;position:relative;z-index:2'>{n} Google reviews</span><span style='margin-left:12px;font-size:24px;border:2px solid #bdc1c6;border-radius:50%;width:24px;height:24px;display:inline-flex;align-items:center;justify-content:center;font-size:16px;font-weight:700'>i</span></div>
 <div class='a' style='right:18px;top:356px;color:#e8eaed;font-size:30px;font-weight:700'>⋮</div>
 <div class='a' style='left:6px;top:408px;color:#bdc1c6;font-size:23px;white-space:nowrap'>Vehicle repair shop in Pennsylvania</div>
 <div class='a' id='outer' style='border:3px solid rgba(214,170,40,.55);border-radius:14px'></div>
 <div class='a' id='inner' style='border:4px solid #f3b200;border-radius:12px;background:#1d2a47;z-index:1'></div>
</div>
<script>
const link=[...document.querySelectorAll('span')].find(s=>/Google reviews/.test(s.textContent)).getBoundingClientRect();
const box=document.querySelector('[style*="top:86px"]').getBoundingClientRect();
const inner=document.getElementById('inner'), outer=document.getElementById('outer');
const ox=box.left+7, oy=box.top+7;
Object.assign(inner.style,{{left:(link.left-ox-10)+'px',top:(link.top-oy-6)+'px',width:(link.width+20)+'px',height:(link.height+12)+'px'}});
const st=[...document.querySelectorAll('span')].find(s=>/★/.test(s.textContent)).getBoundingClientRect();
Object.assign(outer.style,{{left:(st.left+st.width*0.55-ox)+'px',top:(link.top-oy-16)+'px',width:(link.right-st.left-st.width*0.55+82)+'px',height:(link.height+32)+'px'}});
</script></body></html>"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--allow-file-access-from-files'])
    pg=b.new_page(viewport={'width':600,'height':576},device_scale_factor=2)
    for lab,n,after,fn in [('BEFORE',34,False,'Clausers_BEFORE_34.png'),('AFTER',100,True,'Clausers_AFTER_100.png')]:
        open('/tmp/g.html','w').write(html(lab,n,after)); pg.goto('file:///tmp/g.html'); pg.wait_for_timeout(500)
        pg.screenshot(path=f'/home/claude/v4/gbp/{fn}')
    b.close()
