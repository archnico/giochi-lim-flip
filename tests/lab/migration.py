#!/usr/bin/env python3
"""Fresh HTML while the previous, network-first service worker still controls a client."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from common import ROOT, engine_binary

# Old Diego served fresh navigation HTML, but cached the runtime by its URL.
# Hold that state throughout the test: the replacement worker cannot install yet.
LEGACY = """
self.addEventListener('install', e => e.waitUntil(self.skipWaiting()));
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  if (new URL(e.request.url).pathname === '/diego-runtime.js') {
    e.respondWith(new Response('window.__legacyRuntime=true;window.DiegoRuntime={};',
      {headers:{'Content-Type':'application/javascript'}}));
  }
  if (new URL(e.request.url).pathname === '/diego-audio.js') {
    e.respondWith(new Response('window.__legacyAudio=true;window.DiegoAudio={play:function(){},isEnabled:function(){return true}};',
      {headers:{'Content-Type':'application/javascript'}}));
  }
});
"""

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def reply(self, body, mime, status=200):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body.encode())
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/__migration.html':
            return self.reply('<!doctype html><title>Legacy client</title>', 'text/html')
        if path == '/__legacy_worker.js':
            return self.reply(LEGACY, 'application/javascript')
        if path == '/sw.js':
            return self.reply('Update not yet available', 'text/plain', 503)
        return super().do_GET()

def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%s/' % server.server_port
    try:
        with sync_playwright() as pw:
            binary, _ = engine_binary('modern')
            with pw.chromium.launch(executable_path=binary, headless=True, args=['--no-sandbox','--disable-dev-shm-usage']) as browser:
                ctx = browser.new_context(viewport={'width':390,'height':844}, has_touch=True, is_mobile=True)
                page = ctx.new_page()
                page.goto(base+'__migration.html')
                page.evaluate("navigator.serviceWorker.register('/__legacy_worker.js')")
                page.wait_for_function("navigator.serviceWorker.controller")
                assert page.evaluate("fetch('/diego-runtime.js').then(r=>r.text()).then(s=>s.includes('__legacyRuntime'))"), 'legacy worker not controlling'
                assert page.evaluate("fetch('/diego-audio.js').then(r=>r.text()).then(s=>s.includes('__legacyAudio'))"), 'legacy audio cache not controlling'
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(base+'trova-il-numero.html?numero=1')
                assert page.evaluate("typeof DiegoRuntime.stage==='function' && !window.__legacyRuntime"), errors
                assert page.evaluate("navigator.serviceWorker.controller.scriptURL.endsWith('__legacy_worker.js')")
                assert page.locator('#circles .number').count()==6, errors
                assert page.evaluate("""Array.from(document.querySelectorAll('#circles .number circle:first-child')).every(c=>+c.getAttribute('r')>1)""")
                assert page.evaluate("""new Set(Array.from(document.querySelectorAll('#circles .number circle:first-child'),c=>c.getAttribute('cx')+','+c.getAttribute('cy'))).size===6""")
                page.locator('#circles .number[data-number="1"]').first.click()
                assert page.locator('#progress').inner_text()=='TROVATI: 1 / 3'
                page.goto(base+'conta-flip-v4.html')
                assert page.evaluate("typeof DiegoRuntime.stage==='function' && !window.__legacyRuntime"), errors
                assert page.locator('#art').get_attribute('data-n') in ('2','3')
                assert page.evaluate("typeof DiegoAudio.stopSpeech==='function' && !window.__legacyAudio")
                page.wait_for_function("""() => {
                  const art=document.querySelector('#art'), imgs=[...art.querySelectorAll('img')];
                  return imgs.length===+art.dataset.n && imgs.length>0 && imgs.every(img=>{
                    const r=img.getBoundingClientRect(), s=getComputedStyle(img);
                    return img.complete && img.naturalWidth>0 && r.width>0 && r.height>0 &&
                      s.display!=='none' && s.visibility!=='hidden' && +s.opacity>0 &&
                      img.parentNode.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2));
                  });
                }""")
                old=page.locator('#art').get_attribute('data-n')
                page.locator('#art .figure').first.click()
                page.locator('.number[data-n="'+old+'"]').click()
                page.wait_for_function("(old)=>document.querySelector('#art').dataset.n!==old",arg=old)
                page.wait_for_function("() => [...document.querySelectorAll('#art img')].every(i=>i.complete&&i.naturalWidth>0&&i.getBoundingClientRect().width>0)")
                assert not errors, errors
                # An unavailable illustration must not leave a playable empty exercise.
                broken_ctx = browser.new_context(viewport={'width':393,'height':873}, has_touch=True, is_mobile=True, service_workers='block')
                broken = broken_ctx.new_page()
                broken.route('**/assets/diegoland/menu-canonico-v2/acqua.png', lambda route: route.abort())
                broken.goto(base+'conta-flip-v4.html')
                broken.locator('#art .art-error').wait_for(state='visible')
                assert broken.locator('.number:disabled').count()==3
                assert broken.locator('#next').is_enabled()
                broken.locator('#next').click()
                broken.wait_for_function("() => !document.querySelector('#art').hasAttribute('data-art-error') && document.querySelectorAll('#art img').length>0 && [...document.querySelectorAll('#art img')].every(i=>i.complete&&i.naturalWidth>0)")
                assert broken.locator('.number:enabled').count()==3
                broken_ctx.close()
                print('PASS upgrade: old worker controls fresh Bolle and Conta; visible figures, correct answer advances, missing artwork recoverable')
    finally:
        server.shutdown()
        server.server_close()

if __name__ == '__main__':
    main()
