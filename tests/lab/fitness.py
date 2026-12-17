#!/usr/bin/env python3
"""Regressioni mirate: diagnosi opt-in, interruzione audio, premi e salti ripetuti."""
import argparse
import json
from common import Browser, NO_WORKER, Target, engine_binary
from play import q, tap, trace_level


def diagnostic(browser, target):
    browser.go(target.url('diagnostica-flip.html'))
    assert browser.js("!DiegoRuntime.measurement().enabled")
    tap(browser, q('#measure'))
    assert browser.wait('DiegoRuntime.measurement().enabled', 1)
    browser.go(target.url('conta-flip-v4.html'))
    tap(browser, q('#next'))
    tap(browser, "document.querySelector('.number[data-n=\"'+document.querySelector('#art').dataset.n+'\"]')")
    tap(browser, q('#next'))
    browser.js("DiegoRuntime.record('javascript','Questo messaggio non deve essere salvato')")
    browser.go(target.url('diagnostica-flip.html'))
    report = browser.js('DiegoRuntime.measurement()')['measures']
    assert report['esito:conta:ok'] == 1 and report['esito:conta:salta'] == 1, report
    assert report['error:javascript'] == 1 and report['input'] and report['frame'] and report['load'], report
    assert 'messaggio' not in json.dumps(report)
    tap(browser, q('#clear-metrics'))
    assert browser.wait("!DiegoRuntime.measurement().measures['error:javascript']", 1)
    tap(browser, q('#measure'))
    assert browser.wait('!DiegoRuntime.measurement().enabled', 1)


def audio(browser, target):
    browser.go(target.url('parole.html'))
    browser.js("""window.__played=[]; window.__original=HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play=function(){__played.push(this.src);return Promise.reject({name:'NotSupportedError'})};
    document.getElementById('listen').click();""")
    assert browser.wait("!document.getElementById('tiles').classList.contains('locked')", 2)
    assert browser.js("DiegoRuntime.diagnostics().errors.some(function(e){return e.kind==='audio'})")
    browser.js("HTMLMediaElement.prototype.play=function(){__played.push(this.src);return Promise.reject({name:'AbortError'})};document.getElementById('listen').click();document.getElementById('next').click();")
    assert browser.wait("!document.getElementById('tiles').classList.contains('locked')", 2)
    browser.js("HTMLMediaElement.prototype.play=function(){__played.push(this.src);return Promise.resolve()};document.getElementById('listen').click()")
    assert browser.js("__played.length>=3")
    assert browser.wait("!document.getElementById('tiles').classList.contains('locked')", 2)


def skip_and_prizes(browser, target):
    browser.go(target.url('scacchi-stelle.html?stage=0'))
    planned = browser.js('({count:flowSteps.length,pieces:Object.keys(plans),routes:flowSteps.map(function(a){return a.route})})')
    assert planned['count'] == 35 and len(planned['pieces']) == 6 and max(planned['routes']) == 5
    browser.js('window.__first=document.querySelector(".sq")')
    tap(browser, q('.sq[data-r="1"][data-c="0"]'))
    assert browser.wait("step===totalStars()&&document.querySelector('.diego-premio-oggetto')", 2)
    for _ in range(8):
        tap(browser, q('.diego-premio-oggetto'))
    tap(browser, q('#diego-salta'))
    assert browser.js("flowIndex===1 && __first===document.querySelector('.sq') && !document.querySelector('.diego-flusso-premio')")
    for stage in range(2, 20):
        tap(browser, q('#diego-salta'))
        assert browser.wait('flowIndex===%d' % stage, 1), ('Salto non elaborato', stage, browser.js('flowIndex'))
    assert browser.js("chessFlow.stats().svolti===1 && chessFlow.stats().saltati===18 && DiegoRuntime.diagnostics().pendingTimers===0")
    browser.go(target.url('pregrafismo.html'))
    trace_level(browser)
    assert browser.js('PregrafismoTest.fxStats().starts===1 && PregrafismoTest.fxStats().count<=16')
    tap(browser, q('#next'))
    assert browser.js('!PregrafismoTest.fxStats().active && !PregrafismoTest.fxStats().timer')
    browser.go(target.url('unisci-quantita.html'))
    for expected in [3, 3, 4]:
        assert browser.js("document.querySelectorAll('.number-tile').length") == expected
        for number in range(1, expected+1):
            tap(browser, q(f'.number-tile[data-value="{number}"]'))
            tap(browser, q(f'.quantity-tile[data-value="{number}"]'))
        tap(browser, q('#diego-salta'))
        if expected == 3:
            tap(browser, q('#diego-salta'))
    assert browser.js("!document.querySelector('.diego-flusso-premio')")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', default='modern')
    args = parser.parse_args()
    for engine in args.engine.split(','):
        if not engine_binary(engine)[0]:
            parser.error('Motore richiesto non disponibile: ' + engine)
        target = Target(engine)
        for test in (diagnostic, audio, skip_and_prizes):
            browser = Browser(engine)
            browser.on_new_document(NO_WORKER)
            try:
                test(browser, target)
                errors = [e for e in browser.errors if 'exception:' in e]
                assert not errors, errors
                print(f'PASS {engine}: {test.__name__}', flush=True)
            finally:
                browser.close()
        target.close()


if __name__ == '__main__':
    main()
