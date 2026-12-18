#!/usr/bin/env python3
"""Ricorda e Pesca: LIM desktop and simulated old-Tizen CSS regression (not a physical Flip)."""
from pathlib import Path
import json, socket, subprocess, time, urllib.request, tempfile, re, shutil, os
root=Path(__file__).resolve().parents[1]
def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); return s.getsockname()[1]
p=port(); driver=subprocess.Popen([os.environ.get('DIEGO_CHROMEDRIVER','chromedriver'),'--port='+str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
session=None
def wd(method,url,payload=None):
    req=urllib.request.Request('http://127.0.0.1:'+str(p)+url,data=json.dumps(payload).encode() if payload is not None else None,method=method,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=20) as r: return json.load(r)['value']
def cmd(method,url,payload=None):return wd(method,'/session/'+session+url,payload)
def js(s):return cmd('POST','/execute/sync',{'script':s,'args':[]})
def visit(path):cmd('POST','/url',{'url':path.as_uri()})
def check(c,msg):
    if not c:raise AssertionError(msg)
def audit(label,selector='button:not([disabled]),a[href],.sq'):
    r=js("""return Array.from(document.querySelectorAll(%s)).filter(e=>{let b=e.getBoundingClientRect(),s=getComputedStyle(e);return b.width>0&&b.height>0&&s.visibility!=='hidden'&&s.display!=='none'&&b.top<innerHeight&&b.left<innerWidth}).map(e=>{let b=e.getBoundingClientRect();return {name:e.id||e.className||e.textContent.slice(0,20),w:Math.round(b.width),h:Math.round(b.height),bottom:Math.round(b.bottom)}}).filter(b=>b.w<44||b.h<44||b.bottom>innerHeight+2)"""%json.dumps(selector).replace('innerHeight+2','innerHeight+2')) # viewport checked in JS
    print('AUDIT',label,json.dumps(r,ensure_ascii=False),flush=True)
def legacy_css(s):
    # Remove modern size declarations; grid-gap fallbacks remain.
    s=re.sub(r'(?m)(?<![\w-])[-\w]+\s*:\s*[^;{}]*\b(?:clamp|min|max)\([^;{}]*(?:;|(?=\}))','',s)
    s=re.sub(r'(?<![\w-])aspect-ratio\s*:[^;{}]*(?:;|(?=\}))','',s)
    return s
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
            elif f.suffix=='.html':(old/f.name).write_text(re.sub(r'<style>(.*?)</style>',lambda m:'<style>'+legacy_css(m[1])+'</style>',f.read_text(),flags=re.S))
            elif f.suffix in ('.js','.webmanifest') or f.name=='assets':(old/f.name).symlink_to(f)
        for base in (root,old):
            for w,h in [(1920,1080),(1280,720),(960,540),(873,393)]:
                cmd('POST','/goog/cdp/execute',{'cmd':'Emulation.setDeviceMetricsOverride','params':{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False}})
                visit(base/'index.html')
                game='ricorda'
                js("start('memory')")
                time.sleep(.15)
                check(js("return document.getElementById('status').textContent")=='Ricorda','nome del gioco nella barra')
                js('''for(var i=0;i<60;i++){memoryRounds=i%6;renderMemory();var a=Array.from(document.querySelectorAll('.canonical-cards button')),keys=a.map(e=>e.dataset.v);if(a.some(e=>!e.querySelector('img')||!e.querySelector('img').src.includes('/menu-canonico-v2/')))throw Error('noncanonical');if(keys.length!==2*(Math.min(4,2+Math.floor(memoryRounds/2)))||keys.some(k=>keys.filter(v=>v===k).length!==2)||a.some(e=>getComputedStyle(e.querySelector('img')).visibility!=='hidden'))throw Error('deck');}return true''')
                time.sleep(.25)
                r=js('''return Array.from(document.querySelectorAll('.canonical-cards button,#nextBtn')).map(e=>{var b=e.getBoundingClientRect(),im=e.querySelector('img');return [!im||(im.complete&&im.naturalWidth>0),b.width,b.height,b.top,b.bottom,b.left,b.right,innerWidth,innerHeight]})''')
                check(all(x[0] and x[1]>=44 and x[2]>=44 and x[3]>=0 and x[4]<=x[8]+1 and x[5]>=0 and x[6]<=x[7]+1 for x in r),str((w,h,game,r)))
                check(js('''var a=Array.from(document.querySelectorAll('.mem'));a[0].click();return getComputedStyle(a[0].querySelector('img')).visibility==='visible'&&a[0].getAttribute('aria-label')!=='Carta coperta' '''),'reveal')
                check(js('''var a=Array.from(document.querySelectorAll('.mem'));a.find((e,i)=>i>0&&e.dataset.v===a[0].dataset.v).click();return true'''),'pair')
                time.sleep(.45)
                check(js("return document.querySelectorAll('.mem.done').length===2"),'pair feedback')
                print('PASS',game,'modern' if base==root else 'legacy-css',w,h,[(round(x[1]),round(x[2])) for x in r],flush=True)
                visit(base/'pesca.html')
                check(js("return splashExtra.state().mode==='fish' && !document.getElementById('fishBtn')"),'pesca diretta')
                check(js('''var c=document.getElementById('sea').getBoundingClientRect(),a=splashExtra.point(0),b=splashExtra.point(1);return c.width>0&&c.height>0&&a.x>0&&a.y>0&&b.x<c.width&&b.y<c.height&&document.getElementById('next').getBoundingClientRect().bottom<=innerHeight+1'''),'lenza dentro lo schermo')
                check(js('''var s=splashExtra,p=s.point(0);s.pointer(p.x,p.y,performance.now(),'start');for(var i=1;i<=40;i++){p=s.point(i/40);s.pointer(p.x,p.y,performance.now(),'move')}s.pointer(0,0,performance.now(),'end');return s.state().catches===1&&s.state().phase==='reel';'''),'cattura')
                js("document.getElementById('next').click()")
                check(js("return splashExtra.state().phase==='trace'&&splashExtra.state().progress===0"),'avanti pesca')
                print('PASS pesca','modern' if base==root else 'legacy-css',w,h,flush=True)

finally:
    if session:
        try:cmd('DELETE','')
        except Exception:pass
    driver.terminate()
