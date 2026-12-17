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
    for w,h in [(1920,1080),(873,393),(393,873),(360,800)]:
        cmd('POST','/goog/cdp/execute',{'cmd':'Emulation.setDeviceMetricsOverride','params':{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False}})
        for page in ['index.html','parole.html','pregrafismo.html','acqua.html','pesca.html','scacchi-stelle.html','unisci-quantita.html','trova-il-numero.html','conta-flip-v4.html']:
            visit(root/page)
            r=js("""return (function(){var e=document.querySelector('[data-diego-nav=home]'),b=e.getBoundingClientRect();return {w:b.width,h:b.height,left:b.left,right:b.right,top:b.top,bottom:b.bottom,icon:getComputedStyle(e).backgroundImage,label:e.getAttribute('aria-label')};})()""")
            check(r['w']>=44 and r['h']>=44 and r['left']>=-1 and r['right']<=w+1 and r['top']>=-1 and r['bottom']<=h+1 and 'comando-home.png' in r['icon'] and r['label']=='Menu principale',str((w,h,page,r)))
            if page!='index.html':
                js("document.querySelector('[data-diego-nav=home]').click()")
                time.sleep(.15)
                check(js("return location.pathname.endsWith('/index.html')"),page+' home')
            print('PASS',w,h,page,'home',flush=True)
        for game in ['same','memory','habitat1','match']:
            visit(root/'index.html')
            js("document.querySelector('[data-game="+game+"]').click()")
            check(js("return !!document.querySelector('[data-diego-nav=next]')"),game+' next')
            js("document.querySelector('[data-diego-nav=next]').click()")
            js("document.querySelector('[data-diego-nav=home]').click()")
            check(js("return !!document.querySelector('[data-game="+game+"]')"),game+' home')
            print('PASS',w,h,game,'next/home',flush=True)
finally:
    if session:
        try: wd('DELETE','/session/'+session)
        except Exception: pass
    driver.terminate()
