#!/usr/bin/env python3
"""Chess reward geometry regression, Chromium and legacy CSS simulation."""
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
            for w,h in [(1920,1080),(1280,720),(960,540),(873,393),(393,873)]:
                cmd('POST','/goog/cdp/execute',{'cmd':'Emulation.setDeviceMetricsOverride','params':{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False}})
                visit(base/'scacchi-stelle.html')
                before=js("var b=document.querySelector('.board').getBoundingClientRect();return [b.x,b.y,b.width,b.height]")
                check(js("return document.querySelectorAll('.sq').length")==64,'64 squares')
                # Real capture via the first legal visible target.
                check(js("var s=document.querySelector('.sq .star');if(!s)return false;s.parentNode.click();return document.getElementById('starCelebrate').classList.contains('show')"),'capture did not show star')
                time.sleep(.12)
                r=js("var e=document.getElementById('starCelebrate'),b=e.getBoundingClientRect();return [b.left,b.top,b.right,b.bottom,getComputedStyle(e).position]")
                check(r[0]>=0 and r[1]>=0 and r[2]<=w+1 and r[3]<=h+1 and r[4]=='fixed',str(r))
                # Ensure end-of-exercise reward exists, even when first capture is not final.
                js("if(!document.querySelector('.diego-flusso-premio'))chessFlow.complete(function(){});")
                r=js("var e=document.querySelector('.diego-flusso-premio'),b=e.getBoundingClientRect();return {position:getComputedStyle(e).position,rect:[b.left,b.top,b.right,b.bottom],buttons:Array.from(e.querySelectorAll('button')).map(x=>{var b=x.getBoundingClientRect();return [b.left,b.top,b.right,b.bottom,b.width,b.height]})}")
                check(r['position']=='fixed' and r['rect'][0]>=0 and r['rect'][1]>=0 and r['rect'][2]<=w+1 and r['rect'][3]<=h+1,str(r))
                check(len(r['buttons'])==3 and all(b[0]>=0 and b[1]>=0 and b[2]<=w+1 and b[3]<=h+1 and b[4]>=44 and b[5]>=44 for b in r['buttons']),str(r))
                js("document.querySelector('.diego-flusso-premio button').click()")
                time.sleep(.22)
                check(js("return Array.from(document.querySelectorAll('.diego-flusso-premio button')).every(e=>{var b=e.getBoundingClientRect();return b.left>=0&&b.top>=0&&b.right<=innerWidth+1&&b.bottom<=innerHeight+1})"),'animated reward offscreen')
                after=js("var b=document.querySelector('.board').getBoundingClientRect();return [b.x,b.y,b.width,b.height]")
                check(before==after,str((before,after)))
                js("document.getElementById('diego-salta').click()")
                check(js("return !document.querySelector('.diego-flusso-premio')"),'advance did not remove reward')
                print('PASS', 'modern' if base==root else 'legacy-css',w,h,'board',before,'reward',r['rect'],flush=True)
                # Same shared reward in clipped inline hosts (Parole and Pregrafismo).
                for page,host in [('parole.html','reward'),('pregrafismo.html','celebrate')]:
                    visit(base/page)
                    check(js("var e=document.getElementById('%s');e.hidden=false;DiegoPremio.show(e,function(){});return !!document.querySelector('body > .diego-premio-portal')" % host),'portal missing '+page)
                    check(js("var p=document.querySelector('body > .diego-premio-portal');return [p].concat(Array.from(p.querySelectorAll('button'))).every(function(e){var b=e.getBoundingClientRect();return b.left>=0&&b.top>=0&&b.right<=innerWidth+1&&b.bottom<=innerHeight+1&&b.width>=44&&b.height>=44})"),'portal clipping '+page)
                    js("document.querySelector('.diego-premio-portal button').click()")
                    time.sleep(.15)
                    check(js("return Array.from(document.querySelectorAll('.diego-premio-portal button img')).every(function(e){var b=e.getBoundingClientRect();return b.left>=0&&b.top>=0&&b.right<=innerWidth+1&&b.bottom<=innerHeight+1})"),'animation clipping '+page)
                    check(js("DiegoPremio.stop(document.getElementById('%s'));return !document.querySelector('.diego-premio-portal')" % host),'portal cleanup '+page)
                print('PASS portals Parole/Pregrafismo',w,h,flush=True)

finally:
    if session:
        try:cmd('DELETE','')
        except Exception:pass
    driver.terminate()
