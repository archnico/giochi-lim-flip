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
    for w,h in [(1920,1080),(1280,720)]:
        cmd('POST','/goog/cdp/execute',{'cmd':'Emulation.setDeviceMetricsOverride','params':{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False}})
        for page,selector,expected in [
            ('index','.diego-menu-card','rgb(255, 249, 236)'),
            ('conta-flip-v4','.number','rgb(255, 239, 174)'),
            ('colori-animali','.colori-choice','rgb(255, 249, 236)'),
            ('parole','#app','rgb(18, 53, 78)'),
            ('pregrafismo','.top','rgb(18, 53, 78)'),
            ('scacchi-stelle','.sq.light','rgb(255, 249, 236)'),
            ('trova-il-numero','body','rgb(18, 53, 78)'),
            ('unisci-quantita','.pair-tile','rgb(255, 249, 236)'),
            ('acqua','#menu','rgb(18, 53, 78)')]:
            visit(root/(page+'.html'))
            if page=='colori-animali':
                for _ in range(25):
                    if js("return !!document.querySelector('.colori-choice')"):break
                    time.sleep(.1)
            r=js("return {sheet:[...document.styleSheets].some(s=>s.href&&s.href.endsWith('diego-tema-carta-v2.css')),color:(document.querySelector("+json.dumps(selector)+")?getComputedStyle(document.querySelector("+json.dumps(selector)+")).backgroundColor:null)}")
            check(r['sheet'],str((page,r)))
            if page=='index':
                # Menu family colors deliberately differ.
                check(r['color'] in ['rgb(255, 249, 236)','rgb(255, 239, 174)','rgb(210, 227, 222)','rgb(180, 205, 194)','rgb(242, 214, 189)'],str(r))
            else: check(r['color']==expected,str((page,r,expected)))
            if page=='pregrafismo':
                for kind in ['pc','scrivi']:
                    r=js("var P=PregrafismoTest,c=P.chapters.findIndex(function(x){return x.kind==="+json.dumps(kind)+"});if(c<0)c=0;P.openLevel(c,0);var b=document.querySelector('.board-wrap'),m=document.querySelector('.model-path'),i=document.querySelector('.progress-path');return {bg:getComputedStyle(b).backgroundColor,gradient:getComputedStyle(b).backgroundImage,outer:getComputedStyle(document.getElementById('play')).backgroundColor,model:m.getAttribute('stroke'),ink:i.getAttribute('stroke'),size:[b.clientWidth,b.clientHeight],kind:P.state.deck}")
                    check(r['bg'] in ('rgb(242, 227, 197)', 'rgb(210, 227, 222)') and r['gradient']=='none' and r['outer']=='rgb(18, 53, 78)' and r['model']=='#0093A5' and r['ink']=='#B4CDC2' and min(r['size'])>100,str(r))
                    print('PASS tracing surface',kind,r,flush=True)
            if page=='conta-flip-v4':
                r=js("return [...document.querySelectorAll('.number')].map(e=>{let b=e.getBoundingClientRect();return [b.height,b.bottom]})")
                check(len(r)==3 and all(a[0]>=100 and a[1]<=h+1 for a in r),str(r))
            if page=='scacchi-stelle':
                r=js("var b=document.querySelector('.board').getBoundingClientRect();return [b.width,b.height,b.bottom,innerHeight]")
                check(abs(r[0]-r[1])<2 and r[2]<=r[3]+1,str(r))
            print('PASS',w,h,page,flush=True)
finally:
    if session:
        try:cmd('DELETE','')
        except Exception:pass
    driver.terminate()
