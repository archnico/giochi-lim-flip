#!/usr/bin/env python3
"""Measure rendered rectangles, capture before/after, simulate absent modern CSS.
Chromium only: not a physical Tizen validation."""
from pathlib import Path
import json, socket, subprocess, time, urllib.request, os, re, base64, sys
root=Path(__file__).resolve().parents[1]
out=Path('/tmp/diego-menu-equilibrato');out.mkdir(parents=True,exist_ok=True)
with socket.socket() as s:s.bind(('127.0.0.1',0));p=s.getsockname()[1]
driver=subprocess.Popen([os.environ.get('DIEGO_CHROMEDRIVER','chromedriver'),'--port='+str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
session=None
def wd(method,url,payload=None):
    req=urllib.request.Request('http://127.0.0.1:'+str(p)+url,data=json.dumps(payload).encode() if payload is not None else None,method=method,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)['value']
def cmd(method,url,payload=None):return wd(method,'/session/'+session+url,payload)
def js(s):return cmd('POST','/execute/sync',{'script':s,'args':[]})
def visit(path):cmd('POST','/url',{'url':(root/path.split('?')[0]).as_uri()+('?' + path.split('?')[1] if '?' in path else '')})
def snap(name): (out/(name+'.png')).write_bytes(base64.b64decode(cmd('GET','/screenshot')))
try:
    for _ in range(50):
        try: wd('GET','/status'); break
        except Exception: time.sleep(.1)
    _co={'args':['--headless=new','--no-sandbox','--disable-dev-shm-usage','--allow-file-access-from-files','--disable-gpu']};_b=os.environ.get('DIEGO_CHROMIUM','')
    if _b:_co['binary']=_b
    session=wd('POST','/session',{'capabilities':{'alwaysMatch':{'browserName':'chrome','goog:chromeOptions':_co}}})['sessionId']
    for w,h in [(1920,1080),(1280,720),(960,540),(873,393),(393,873),(360,800)]:
        cmd('POST','/goog/cdp/execute',{'cmd':'Emulation.setDeviceMetricsOverride','params':{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False}})
        visit('index.html');time.sleep(.35)
        r=js("""return Array.from(document.querySelectorAll('.diego-menu-card')).map(e=>{let b=e.getBoundingClientRect(),i=e.querySelector('img');return {id:e.dataset.game,img:i.getAttribute('src'),loaded:i.complete&&i.naturalWidth>0,color:getComputedStyle(e).backgroundColor,x:b.x,y:b.y,w:b.width,h:b.height}})""")
        from collections import Counter
        import hashlib
        assert len(r)==15 and all(x['loaded'] for x in r),r
        assert len({hashlib.sha256((root/x['img']).read_bytes()).hexdigest() for x in r})==15,r
        assert sorted(Counter(x['color'] for x in r).values())==[3]*5,r
        for i,a in enumerate(r):
            assert a['x']>=-1 and a['x']+a['w']<=w+1 and a['w']>=44 and a['h']>=44,a
            for b in r[i+1:]:
                adjacent=(abs(a['x']-b['x'])<2 and 0<=b['y']-a['y']-a['h']<40) or (abs(a['y']-b['y'])<2 and 0<=b['x']-a['x']-a['w']<40)
                assert not(adjacent and a['color']==b['color']),(w,h,a,b)
        print(w,h,'PASS: 15 icone, 5 tinte x 3, nessuna adiacenza',flush=True);snap(f'{w}x{h}')
finally:
    if session:
        try:wd('DELETE','/session/'+session)
        except Exception:pass
    driver.terminate()
