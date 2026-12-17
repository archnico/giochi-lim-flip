#!/usr/bin/env python3
"""Measure rendered rectangles, capture before/after, simulate absent modern CSS.
Chromium only: not a physical Tizen validation."""
from pathlib import Path
import json, socket, subprocess, time, urllib.request, os, re, base64, sys
root=Path(__file__).resolve().parents[1]
out=Path('/tmp/diego-spaziatura')/sys.argv[1];out.mkdir(parents=True,exist_ok=True)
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
measure="""return (function(){
var els=[...document.querySelectorAll('.diego-menu-card')], rect=e=>e.getBoundingClientRect(), a=els.map(rect), hx=[],vy=[],inside=[],bad=[];
a.forEach((r,i)=>{let art=rect(els[i].querySelector('.diego-menu-art')),title=rect(els[i].querySelector('.diego-menu-copy'));inside.push(Math.round(title.top-art.bottom));if(r.left<-1||r.right>innerWidth+1||r.width<44||r.height<44||title.bottom>r.bottom||title.top<art.bottom-1||title.width>r.width||els[i].querySelector('h2').scrollWidth>title.width+2)bad.push(i);
a.slice(i+1).forEach(s=>{if(Math.min(r.bottom,s.bottom)-Math.max(r.top,s.top)>2)hx.push(s.left-r.right);if(Math.min(r.right,s.right)-Math.max(r.left,s.left)>2)vy.push(s.top-r.bottom);});});
let g=document.querySelector('.diego-menu-grid'), c=getComputedStyle(g);
return {count:a.length,columns:c.gridTemplateColumns,rows:c.gridTemplateRows,gap:c.gap,x:Math.round(Math.min(...hx)),y:Math.round(Math.min(...vy)),inner:Math.min(...inside),minW:Math.round(Math.min(...a.map(r=>r.width))),minH:Math.round(Math.min(...a.map(r=>r.height))),bad,overflow:document.documentElement.scrollWidth>innerWidth+1||g.scrollWidth>g.clientWidth+1};})();"""
legacy="""for (const sheet of document.styleSheets){try{const walk=rules=>{for(const r of rules){if(r.cssRules)walk(r.cssRules);if(!r.style)continue;for(const k of [...r.style]){let v=r.style.getPropertyValue(k);if(/\\b(?:clamp|min|max)\\(/.test(v)||k==='aspect-ratio')r.style.removeProperty(k);}if(r.selectorText&&/toolbar|controls|wordside|slots|tiles|chapter|settings/.test(r.selectorText)&&r.style.display==='flex'){r.style.removeProperty('gap');r.style.removeProperty('row-gap');r.style.removeProperty('column-gap');}}};walk(sheet.cssRules);}catch(e){}}"""
try:
    for _ in range(50):
        try:wd('GET','/status');break
        except Exception:time.sleep(.1)
    _co={'args':['--headless=new','--no-sandbox','--disable-dev-shm-usage','--allow-file-access-from-files','--disable-gpu']};_b=os.environ.get('DIEGO_CHROMIUM','')
    if _b:_co['binary']=_b
    session=wd('POST','/session',{'capabilities':{'alwaysMatch':{'browserName':'chrome','goog:chromeOptions':_co}}})['sessionId']
    failures=[]
    for w,h in [(1920,1080),(1280,720),(960,540),(873,393),(393,873),(360,800)]:
        cmd('POST','/goog/cdp/execute',{'cmd':'Emulation.setDeviceMetricsOverride','params':{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False}})
        visit('index.html');time.sleep(.15)
        for mode in ('normal','legacy'):
            if mode=='legacy':js(legacy)
            r=js(measure);print(w,h,mode,json.dumps(r),flush=True);snap(f'{w}x{h}-{mode}-menu')
            if sys.argv[1]!='before' and (r['count']!=15 or r['x']<8 or r['y']<8 or r['inner']<5 or r['bad'] or r['overflow']):failures.append((w,h,mode,r))
        if sys.argv[1]!='before':
            for game,sel in [('count','.number'),('diego','#board'),('scrivi','#board'),('scacchi','.sq'),('same','.answer'),('memory','.mem'),('odd','.sortitem'),('habitat1','.habitat-zone'),('colori','.colori-choice'),('parole','.tile'),('numeri','#sheet'),('unisci','.pair-tile'),('acqua','#fishBtn'),('pregrafismo','#board'),('match','.match-photo')]:
                visit('index.html');js("document.querySelector('[data-game="+game+"]').click()");time.sleep(.25)
                rr=js("return {url:location.pathname.split('/').pop(),n:[...document.querySelectorAll("+json.dumps(sel)+")].filter(e=>e.getBoundingClientRect().width>0&&e.getBoundingClientRect().height>0).length,overflow:document.documentElement.scrollWidth>innerWidth+1}")
                print('NAV',w,h,game,rr,flush=True)
                if rr['overflow'] or not rr['n']:failures.append((w,h,game,rr))
                if game in ('count','scrivi','scacchi','parole','same','colori'):snap(f'{w}x{h}-{game}')
    if failures:print('FAILURES',json.dumps(failures),flush=True);sys.exit(1)
finally:
    if session:
        try:wd('DELETE','/session/'+session)
        except Exception:pass
    driver.terminate()
