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
                assert not errors, errors
                print('PASS upgrade: old worker controls fresh Bolle and Conta; all bubbles generated, tap works')
    finally:
        server.shutdown()
        server.server_close()

if __name__ == '__main__':
    main()
