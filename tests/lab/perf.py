#!/usr/bin/env python3
"""Confronto ripetibile: carico pagina, mutazioni Scacchi, immagini Acqua, tocco/frame Segni."""
import argparse
import json
from pathlib import Path
import statistics
from urllib.parse import urlsplit

from common import Browser, ROOT, Target, engine_binary

PAGES = ('index.html', 'index.html?game=memory', 'pregrafismo.html', 'scacchi-stelle.html',
         'parole.html', 'trova-il-numero.html', 'unisci-quantita.html', 'acqua.html')
NO_WORKER = "if(navigator.serviceWorker)navigator.serviceWorker.register=function(){return new Promise(function(){})}"
TRACE_METER = '''(function(){
 var output={latency:[],frame:[]}, pending=-1;
 function capture(e){
  if(pending>=0)return;
  pending=performance.now();
  requestAnimationFrame(function(){requestAnimationFrame(function(){
   output.latency.push(performance.now()-pending);pending=-1;
  })});
 }
 document.addEventListener('touchstart',capture,true);
 document.addEventListener('touchmove',capture,true);
 var previous=0;
 function frame(t){if(previous)output.frame.push(t-previous);previous=t;if(output.frame.length<400)requestAnimationFrame(frame)}
 requestAnimationFrame(frame);
 return output;
})()'''
CHESS = '''(function(){
 var observer=new MutationObserver(function(){}),start=performance.now();
 observer.observe(board,{childList:true,subtree:true});
 for(var i=0;i<120;i++){position=[Math.floor(i/8)%8,i%8];draw()}
 var elapsed=performance.now()-start;
 var changes=observer.takeRecords(),adds=0;
 changes.forEach(function(change){adds+=change.addedNodes.length});
 observer.disconnect();
 return {ms:elapsed,nodesAdded:adds};
})()'''


def percentile(values, proportion):
    return round(sorted(values)[min(len(values) - 1, int(proportion * len(values)))], 1) if values else None


def run(engine, root, repeats, throttle):
    target = Target(engine, root)
    browser = Browser(engine, 1920, 1080)
    try:
        browser.on_new_document(NO_WORKER)
        browser.call('Emulation.setCPUThrottlingRate', rate=throttle)
        result = {'engine': engine, 'throttle': throttle, 'load_ms': {}}
        for page in PAGES:
            samples = []
            for _ in range(repeats):
                browser.go(target.url(page), 15)
                samples.append(browser.js('performance.timing.loadEventEnd-performance.timing.navigationStart'))
            result['load_ms'][page] = statistics.median(samples)
        result['acqua_img_requests'] = browser.js("performance.getEntriesByType('resource').filter(function(e){return e.initiatorType==='img'}).length")
        result['acqua_img_urls'] = browser.js("performance.getEntriesByType('resource').filter(function(e){return e.initiatorType==='img'}).map(function(e){return e.name})")
        result['acqua_img_urls'] = [urlsplit(url).path for url in result['acqua_img_urls']]
        browser.go(target.url('scacchi-stelle.html'))
        chess = [browser.js(CHESS) for _ in range(repeats)]
        result['chess_120_draws'] = {key: round(statistics.median(row[key] for row in chess), 1) for key in chess[0]}
        browser.go(target.url('pregrafismo.html'))
        browser.js('window.__trace = ' + TRACE_METER)
        coords = browser.js("(function(){var m=document.getElementById('board').getScreenCTM();return PregrafismoTest.state.samples.slice(0,30).map(function(p){return [p.x*m.a+p.y*m.c+m.e,p.x*m.b+p.y*m.d+m.f]})})()")
        for points in (coords, coords[::-1], coords, coords[::-1]):
            browser.touch('touchStart', *points[0])
            for point in points[1:]:
                browser.touch('touchMove', *point)
            browser.touch('touchEnd')
        browser.settle(100)
        trace = browser.js('__trace')
        result['trace'] = {key: {'p50': percentile(values, .50), 'p95': percentile(values, .95), 'n': len(values)} for key, values in trace.items()}
        return result
    finally:
        browser.close()
        target.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--engine', default='flip')
    parser.add_argument('--throttle', type=float, default=3)
    parser.add_argument('--repeat', type=int, default=5)
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    if not engine_binary(args.engine)[0]:
        parser.error('Motore richiesto non disponibile')
    data = json.dumps(run(args.engine, args.root, args.repeat, args.throttle), indent=2)
    if args.json:
        args.json.write_text(data + '\n')
    print(data)


if __name__ == '__main__':
    main()
