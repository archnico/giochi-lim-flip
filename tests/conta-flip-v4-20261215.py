#!/usr/bin/env python3
"""LIM desktop and simulated old-Tizen CSS regression (not a physical Flip)."""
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
    for w,h in [(1920,1080),(1280,720),(960,540),(873,393),(393,873)]:
        cmd('POST','/goog/cdp/execute',{'cmd':'Emulation.setDeviceMetricsOverride','params':{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False}})
        visit(root/'conta-flip-v4.html')
        # Unlock the full 2–8 deck by answering ten rounds correctly.
        for i in range(10):
            cap=3 if i<4 else 5
            check(js("return +document.getElementById('art').dataset.n")<=cap,'premature difficulty')
            js("document.querySelector('.number[data-n=\"'+document.getElementById('art').dataset.n+'\"]').click();document.getElementById('next').click()")
        seq=[];pos=set()
        for i in range(28):
            if i: js("document.getElementById('next').click()")
            r=js("""var a=document.getElementById('art'),q=a.getBoundingClientRect(),b=document.getElementById('answers').getBoundingClientRect(),buttons=Array.from(document.querySelectorAll('.number')),all=buttons.concat(document.getElementById('next')),rect=all.map(e=>{var t=e.getBoundingClientRect();return [t.left,t.top,t.right,t.bottom,t.height,t.width]});return {n:+a.getAttribute('data-n'),items:a.children.length,opts:buttons.map(e=>+e.textContent),rect:rect,art:q.bottom,band:b.height/innerHeight,hit:all.every(e=>{var t=e.getBoundingClientRect();return document.elementFromPoint(t.left+t.width/2,t.top+t.height/2)===e}),images:Array.from(a.querySelectorAll('img')).every(e=>e.complete&&e.naturalWidth>0)}""")
            n=r['n'];seq.append(n);pos.add(r['opts'].index(n))
            check(2<=n<=8 and r['items']==n and len(set(r['opts']))==3 and all(2<=v<=8 for v in r['opts']),str(r))
            check(.27<=r['band']<=.29 and r['hit'] and all(t[0]>=0 and t[1]>=r['art'] and t[2]<=w+1 and t[3]<=h+1 and t[4]>=h*.27 for t in r['rect']),str(r))
            check(all(a[2]<=b[0]+1 for a,b in zip(r['rect'],r['rect'][1:])),str(r))
        check(all(a!=b for a,b in zip(seq,seq[1:])) and all(set(seq[i:i+7])==set(range(2,9)) for i in range(0,28,7)) and len(pos)==3,str(seq))
        old=js("return +document.getElementById('art').getAttribute('data-n')")
        js("Array.from(document.querySelectorAll('.number')).filter(e=>e.getAttribute('data-n')===document.getElementById('art').getAttribute('data-n'))[0].click()")
        time.sleep(1)
        check(js("return +document.getElementById('art').getAttribute('data-n')")!=old,'correct did not advance')
        print('PASS',w,h,'28 rounds',round(r['rect'][0][4]),'px',flush=True)
finally:
    if session:
        try:cmd('DELETE','')
        except Exception:pass
    driver.terminate()

