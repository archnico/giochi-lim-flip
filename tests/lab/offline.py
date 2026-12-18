#!/usr/bin/env python3
"""Installazione, aggiornamento interrotto, riuso, vecchia release e avvio senza rete."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

from common import Browser, ROOT, engine_binary, site_module

PAGES = ('index.html', 'index.html?game=match', 'index.html?game=habitat2', 'index.html?game=memory',
         'conta-flip-v4.html', 'pregrafismo.html', 'scacchi-stelle.html', 'parole.html',
         'trova-il-numero.html', 'unisci-quantita.html', 'acqua.html', 'pesca.html', 'docs/bestiario.html')


def copy(source, target):
    shutil.copytree(source, target, ignore=shutil.ignore_patterns('.git', '.lab', '__pycache__'), dirs_exist_ok=True)


def stamp(tree):
    return json.loads((tree / 'versione.json').read_text())


def active(browser, version):
    return browser.wait("navigator.serviceWorker.controller && caches.keys().then(function(names){"
                        "return names.length===1 && names[0].endsWith(%s)})" % json.dumps(version), 35)


def wait_install(browser):
    assert browser.wait('navigator.serviceWorker.controller', 40), 'Installazione non riuscita'


def patch(tree):
    page = tree / 'index.html'
    page.write_text(page.read_text().replace('<title>', '<meta name="fitness-release"><title>', 1))
    css = tree / 'diego-spaziatura.css'
    css.write_text(css.read_text() + '\nbody{--fitness-release:nuova}\n')
    subprocess.run([sys.executable, str(tree / 'scripts/rilascia.py')], check=True)
    return css


def versioned_downloads(handler):
    return {p.path for request in handler.requests if (p := urlsplit(request)).query.startswith('v=')}


def test(engine, root, previous):
    with tempfile.TemporaryDirectory(prefix='diego-offline-') as tmp:
        tree = Path(tmp) / 'site'
        copy(previous or root, tree)
        server, handler, base = site_module.serve(tree)
        handler.max_age = 2  # simula il termine dell’attesa della cache HTTP di Pages
        profile = Path(tmp) / 'profile'
        browser = Browser(engine, 1280, 720, profile=profile)
        try:
            browser.go(base)
            wait_install(browser)
            if previous:
                time.sleep(2.1)
                shutil.rmtree(tree)
                copy(root, tree)
                browser.js('navigator.serviceWorker.getRegistration().then(function(r){return r.update()})')
            first = stamp(tree)['versione']
            assert active(browser, first), 'La release preesistente non viene sostituita'
            browser.go(base)
            cached = browser.js("caches.open('diego-flip-/-'+%s).then(function(c){return c.keys()}).then(function(k){return k.length})" % json.dumps(first))
            assert cached == stamp(tree)['file'] + 1, (cached, stamp(tree))
            time.sleep(2.1)
            css = patch(tree)
            updated = stamp(tree)['versione']
            content = css.read_bytes()
            handler.requests.clear()
            css.write_text('body{--fitness-release:obsoleta}\n')  # CDN con byte vecchi e HTTP 200
            browser.js("navigator.serviceWorker.getRegistration().then(function(r){return r.update()})")
            assert browser.wait("navigator.serviceWorker.getRegistration().then(function(r){return !r.installing})", 30)
            assert '/diego-spaziatura.css' in versioned_downloads(handler), handler.requests[-20:]
            assert active(browser, first), 'Una release incompleta ha rimpiazzato la cache valida'
            browser.go(base)
            assert not browser.js("!!document.querySelector('[name=fitness-release]')")
            css.write_bytes(content)
            time.sleep(2.1)
            browser.js('navigator.serviceWorker.getRegistration().then(function(r){return r.update()})')
            assert active(browser, updated), ('Retry dell’aggiornamento non riuscito', handler.requests[-20:])
            assert versioned_downloads(handler) == {'/index.html', '/diego-spaziatura.css'}, versioned_downloads(handler)
            before = len(handler.requests)
            browser.go(base)
            assert browser.js("!!document.querySelector('[name=fitness-release]') && getComputedStyle(document.body).getPropertyValue('--fitness-release').trim()==='nuova'")
            assert not versioned_downloads(handler).difference({'/index.html', '/diego-spaziatura.css'}), handler.requests[before:]
            # Server spento e browser riavviato sullo stesso profilo: la cache deve sopravvivere.
            server.shutdown()
            server.server_close()
            browser.close()
            browser = None
            browser = Browser(engine, 1280, 720, profile=profile)
            browser.call('Network.setCacheDisabled', cacheDisabled=True)
            for page in PAGES:
                browser.go(base + page, 20)
                assert browser.js("!!document.querySelector('button,img') && Array.prototype.every.call(document.images,function(i){return !i.getBoundingClientRect().width || i.naturalWidth>0})"), page
                assert browser.js("!document.querySelector('.diego-image-fallback')"), page
            result = browser.js("fetch('/assets/suoni/bravo.wav',{headers:{Range:'bytes=0-63'}}).then(function(r){return r.arrayBuffer().then(function(b){return [r.status,b.byteLength]})})")
            assert result == [206, 64], result
            print(f'PASS {engine}: {cached-1} risorse, aggiornamento interrotto e ripreso, 2 file riscaricati, {len(PAGES)} ingressi offline dopo riavvio e audio Range')
        finally:
            if browser:
                browser.close()
            server.shutdown()
            server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--from', dest='previous', type=Path)
    parser.add_argument('--engine', default='modern')
    args = parser.parse_args()
    for engine in args.engine.split(','):
        if not engine_binary(engine)[0]:
            parser.error(f'Motore assente: {engine}')
        test(engine, args.root, args.previous)


if __name__ == '__main__':
    main()
