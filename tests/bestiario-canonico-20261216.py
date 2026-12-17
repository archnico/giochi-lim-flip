#!/usr/bin/env python3
"""Verify whitelist, checksums, image decode and actual browser offline cache."""
from pathlib import Path
import hashlib, json, re, threading, functools, os
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from PIL import Image
root=Path(__file__).resolve().parents[1]
cat=json.loads((root/'assets/diegoland/canonici/catalogo-runtime.json').read_text())
items={i['id']:i for i in cat['items']}
assert len(items)>=28 and set(cat['pending']).isdisjoint(items)
for pool in cat['pools'].values():
    assert len(set(pool))==len(pool) and all(i in items for i in pool)
for i in items.values():
    f=root/i.get('png',i.get('webp'))
    assert hashlib.sha256(f.read_bytes()).hexdigest()==i['sha256'],f
    with Image.open(f) as im:
        im.load()
        if 'png' in i: assert max(im.size)<=364 and im.mode=='RGBA',f
files=json.loads(re.search(r'var FILES=(\{.*?\});',(root/'sw.js').read_text(),re.S)[1])
assert len(files)==len(set(files)) and all((root/f).is_file() for f in files)
print('PASS catalogo: 28 asset,',len(files),'percorsi cache',flush=True)
src=(Path(__file__).parent/'lim-layout-20261215.py').read_text()
exec(src[:src.index('try:\n    for _ in range(50)')])
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/'
try:
    for _ in range(50):
        try: wd('GET','/status');break
        except Exception:time.sleep(.1)
    _co={'args':['--headless=new','--no-sandbox','--disable-dev-shm-usage']};_b=os.environ.get('DIEGO_CHROMIUM','')
    if _b:_co['binary']=_b
    session=wd('POST','/session',{'capabilities':{'alwaysMatch':{'browserName':'chrome','goog:chromeOptions':_co}}})['sessionId']
    cmd('POST','/url',{'url':url+'index.html'})
    for _ in range(100):
        if js('return !!navigator.serviceWorker.controller'):break
        time.sleep(.15)
    assert js('return !!navigator.serviceWorker.controller'),'SW not active'
    assets=['diego-bestiario.js','docs/bestiario.html','assets/diegoland/canonici/catalogo-runtime.json']+[items[i]['png'] for i in ['cavalluccio','granchio','barracuda','constellation-ray','rana']]
    def asyncjs(s,args):
        return cmd('POST','/execute/async',{'script':s,'args':args})
    assert asyncjs("var a=arguments[0],done=arguments[1];Promise.all(a.map(x=>caches.match(new URL(x,location.href)).then(r=>!!r))).then(x=>done(x.every(Boolean)),()=>done(false));",[assets]),'missing precache'
    cmd('POST','/goog/cdp/execute',{'cmd':'Network.enable','params':{}})
    cmd('POST','/goog/cdp/execute',{'cmd':'Network.emulateNetworkConditions','params':{'offline':True,'latency':0,'downloadThroughput':0,'uploadThroughput':0}})
    cmd('POST','/url',{'url':url+'index.html'})
    assert js('return !!window.DiegoBestiario')
    assert asyncjs("var a=arguments[0],done=arguments[1];Promise.all(a.map(x=>fetch(x).then(r=>r.ok))).then(x=>done(x.every(Boolean)),()=>done(false));",[assets]),'offline fetch failed'
    js("start('same')")
    time.sleep(.3)
    assert js("return Array.from(document.querySelectorAll('.same-art')).every(i=>i.complete&&i.naturalWidth>0)&&document.querySelectorAll('.same-art').length>0")
    cmd('POST','/url',{'url':url+'conta-flip-v4.html'})
    assert js('return !!window.DiegoBestiario && !!document.querySelector("#art")')
    cmd('POST','/url',{'url':url+'docs/bestiario.html'})
    time.sleep(.3)
    assert js('return document.images.length==='+str(len(items))+'&&Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0)')
    print('PASS offline: cache attiva, 5 PNG, Uguale, Conta, atlante 28 immagini',flush=True)
finally:
    if session:
        try:cmd('DELETE','')
        except Exception:pass
    driver.terminate();server.shutdown()
