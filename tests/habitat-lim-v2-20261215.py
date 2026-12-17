#!/usr/bin/env python3
"""Habitat explicit geometry checks, modern and simulated legacy CSS."""
from pathlib import Path
import json, socket, subprocess, time, urllib.request, tempfile, re, os
root=Path(__file__).resolve().parents[1]
# Reuse the local WebDriver helpers from the layout regression.
src=(root/'tests/lim-layout-20261215.py').read_text()
exec(src[src.index('def port():'):src.index('\ntry:\n    for _ in range(50)')])
try:
    for _ in range(50):
        try: wd('GET','/status');break
        except Exception:time.sleep(.1)
    _co={'args':['--headless=new','--no-sandbox','--disable-dev-shm-usage','--allow-file-access-from-files','--disable-gpu']};_b=os.environ.get('DIEGO_CHROMIUM','')
    if _b:_co['binary']=_b
    session=wd('POST','/session',{'capabilities':{'alwaysMatch':{'browserName':'chrome','goog:chromeOptions':_co}}})['sessionId']
    with tempfile.TemporaryDirectory() as td:
        old=Path(td)
        for f in root.iterdir():
            if f.suffix=='.css':(old/f.name).write_text(legacy_css(f.read_text()))
            elif f.suffix=='.html':(old/f.name).write_text(re.sub(r'<style([^>]*)>(.*?)</style>',lambda m:'<style'+m[1]+'>'+legacy_css(m[2])+'</style>',f.read_text(),flags=re.S))
            elif f.suffix in ('.js','.webmanifest') or f.name=='assets':(old/f.name).symlink_to(f)
        for base in (root,old):
            for w,h in [(1920,1080),(1280,720),(960,540),(873,393)]:
                cmd('POST','/goog/cdp/execute',{'cmd':'Emulation.setDeviceMetricsOverride','params':{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False}})
                visit(base/'index.html')
                for level in (1,2):
                    js("start('habitat%d')"%level)
                    time.sleep(.20)
                    r=js("""var q=s=>document.querySelector(s), b=e=>e.getBoundingClientRect(),a=b(q('.habitat-animal')),c=b(q('.habitat-choices')),t=b(q('.habitatboard')),next=b(q('#nextBtn')),ims=Array.from(document.querySelectorAll('.habitat-animal>img,.habitat-zone>img')),zs=Array.from(document.querySelectorAll('.habitat-zone'));return {animal:a.height,lower:c.height,board:t.height,images:ims.map(e=>{var p=b(e);return [p.width,p.height,e.naturalWidth,e.naturalHeight,Math.abs(p.width/p.height-e.naturalWidth/e.naturalHeight)]}),zones:zs.map(e=>{var p=b(e);return [p.width,p.height,p.left,p.right,p.bottom,document.elementFromPoint(p.left+p.width/2,p.top+p.height/2)===e]}),separate:a.bottom<=c.top&&next.left>=a.right,visible:t.bottom<=innerHeight+1&&t.right<=innerWidth+1,nextHit:document.elementFromPoint(next.left+next.width/2,next.top+next.height/2)===q('#nextBtn')}""")
                    check(len(r['zones'])==level+1 and r['separate'] and r['visible'] and r['nextHit'],str(r))
                    check(r['animal']>=r['board']*.47 and r['lower']>=r['board']*.47 and all(z[0]>=100 and z[1]>=100 and z[5] for z in r['zones']),str(r))
                    check(all(i[0]>=90 and i[1]>=90 and i[2]>0 and i[4]<.03 for i in r['images']),str(r))
                    print('PASS',base==root,w,h,'level',level,r,flush=True)
                js("home()")
                check(js("return !document.querySelector('.habitat-wide')"),'home failed')
finally:
    if session:
        try:cmd('DELETE','')
        except Exception:pass
    driver.terminate()

