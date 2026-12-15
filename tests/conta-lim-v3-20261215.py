#!/usr/bin/env python3
"""LIM desktop and simulated old-Tizen CSS regression (not a physical Flip)."""
from pathlib import Path
import json, socket, subprocess, time, urllib.request, tempfile, re, shutil
root=Path(__file__).resolve().parents[1]
def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); return s.getsockname()[1]
p=port(); driver=subprocess.Popen(['chromedriver','--port='+str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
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
    session=wd('POST','/session',{'capabilities':{'alwaysMatch':{'browserName':'chrome','goog:chromeOptions':{'args':['--headless=new','--no-sandbox','--disable-dev-shm-usage','--allow-file-access-from-files','--disable-gpu']}}}})['sessionId']
    with tempfile.TemporaryDirectory() as td:
        old=Path(td)
        for f in root.iterdir():
            if f.suffix=='.css':(old/f.name).write_text(legacy_css(f.read_text()))
            elif f.suffix=='.html':(old/f.name).write_text(re.sub(r'<style>(.*?)</style>',lambda m:'<style>'+legacy_css(m[1])+'</style>',f.read_text(),flags=re.S))
            elif f.suffix in ('.js','.webmanifest') or f.name=='assets':(old/f.name).symlink_to(f)
        for base in (root,old):
            mode='modern' if base==root else 'legacy-css'
            for w,h in [(1920,1080),(1280,720),(960,540),(873,393)]:
                cmd('POST','/goog/cdp/execute',{'cmd':'Emulation.setDeviceMetricsOverride','params':{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False}})
                visit(base/'index.html')
                js("start('count')")
                if mode=='legacy-css': js("var st=document.createElement('style');st.textContent='html.count-is-open .count-wide .stage,html.count-is-open .count-board,html.count-is-open .count-objects,html.count-is-open .count-choices{display:block!important;flex:none!important;grid-template:none!important}';document.head.appendChild(st)")
                sequence=[]; positions=set()
                for i in range(28):
                    if i: js("document.getElementById('nextBtn').click()")
                    r=js("""var o=Array.from(document.querySelectorAll('.count-option')),r=o.map(e=>{var b=e.getBoundingClientRect();return [Number(e.dataset.n),b.width,b.height,b.bottom,b.left,b.right,b.top]});var q=document.querySelector('.count-objects').getBoundingClientRect(),c=document.querySelector('.count-choices').getBoundingClientRect(),a=document.querySelector('#nextBtn').getBoundingClientRect(),s=document.querySelector('.stage').getBoundingClientRect();return {n:+document.querySelector('.count-objects').dataset.n,items:document.querySelectorAll('.count-item').length,r:r,objects:q.height,noOverlap:q.bottom<=c.top+1,visible:r.every(b=>b[3]<=innerHeight+1&&b[4]>=0&&b[5]<=innerWidth+1),nextClear:r.every(b=>b[5]<=a.left||b[3]<=a.top),ratio:c.height/s.height,hit:o.every(e=>{var b=e.getBoundingClientRect();return document.elementFromPoint(b.left+b.width/2,b.top+b.height/2)===e}),nextHit:document.elementFromPoint(a.left+a.width/2,a.top+a.height/2)===document.querySelector('#nextBtn'),cells:Array.from(document.querySelectorAll('.count-item')).every(e=>{var b=e.getBoundingClientRect();return b.height>20&&b.width>20&&b.bottom<=q.bottom+1&&b.right<=q.right+1})}""")
                    n=r['n'];sequence.append(n);positions.add([b[0] for b in r['r']].index(n))
                    check(2<=n<=8 and r['items']==n and len(r['r'])==3 and len(set(b[0] for b in r['r']))==3 and all(2<=b[0]<=8 for b in r['r']),str(r))
                    check(r['visible'] and r['noOverlap'] and r['nextClear'] and r['hit'] and r['nextHit'] and r['cells'] and .25<=r['ratio']<=.30 and min(b[2] for b in r['r'])>= (60 if h<=520 else 90),str((mode,w,h,r)))
                check(all(a!=b for a,b in zip(sequence,sequence[1:])),str(sequence))
                check(all(set(sequence[i:i+7])==set(range(2,9)) for i in range(0,28,7)),str(sequence))
                check(len(positions)==3,str(positions))
                print('PASS',mode,w,h,'Conta 28 salti, 4 mazzi', 'risposta px',r['r'][0][2], 'fascia',round(r['ratio'],3),flush=True)
                oldn=js("return +document.querySelector('.count-objects').dataset.n")
                js("document.querySelector('.count-option[data-n=\"'+document.querySelector('.count-objects').dataset.n+'\"]').click()")
                time.sleep(1.0)
                check(js("return +document.querySelector('.count-objects').dataset.n")!=oldn,'correct answer did not advance')
                if h>=540:
                    visit(base/'scacchi-stelle.html')
                    r=js("var b=document.querySelector('.board').getBoundingClientRect();return [b.width,b.height,document.querySelectorAll('.sq').length,b.bottom,innerHeight]")
                    check(abs(r[0]-r[1])<2 and r[2]==64 and r[3]<=r[4]+1,str(r))
                    print('PASS',mode,w,h,'scacchi',r,flush=True)
finally:
    if session:
        try:cmd('DELETE','')
        except Exception:pass
    driver.terminate()

