#!/usr/bin/env python3
"""A patient robot child: plays every activity with real touch events and checks the rules.

Checks: correct answers advance, wrong ones do not, progression follows the didactic
contract, the right answer moves around, no JavaScript errors, no DOM/timer build-up.
"""
import argparse, collections, json, sys, time, traceback
from pathlib import Path
from common import *  # noqa


class Failure(AssertionError):
    pass


def check(condition, message):
    if not condition:
        raise Failure(message)


def centre(b, expression):
    point = b.js("(function(){var e=(%s);if(!e)return null;var r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,"
                 "(function(h){return !!h&&(h===e||e.contains(h))})(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))]})()" % expression)
    check(point is not None, "manca il bersaglio: " + expression[:90])
    check(point[2], "il bersaglio e' coperto: " + expression[:90])
    return point[0], point[1]


def tap(b, expression):
    b.tap(*centre(b, expression))


def dom_size(b):
    return b.js("document.getElementsByTagName('*').length")


def q(selector):
    return "document.querySelector(%s)" % json.dumps(selector)


# Every sound the page actually starts, to check that the end-of-exercise cue is not dropped.
SOUND_JS = ("window.__played=[];(function(){var p=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){"
            "__played.push(this.src.split('/').pop());return p.apply(this,arguments)}})()")


def finale(b, game):
    played_ok = b.wait("typeof __played!='undefined'&&__played.indexOf('fantastico.wav')>=0", 2)
    recent = b.js("typeof __played!='undefined'?__played.slice(-4).join():'n/d'")
    check(played_ok, "%s: nessun suono di fine esercizio (%s)" % (game, recent))
    b.js("if(typeof __played!='undefined')__played.length=0")


# --- games hosted by index.html -----------------------------------------------------------
def lesson(b, rounds, answer_js, wrong_js, done_js, positions=None, choices_css=None):
    """Generic 'choose the right card' loop."""
    for i in range(rounds):
        check(b.wait("!document.querySelector('.good') && (%s)" % answer_js, 6), "turno %d: nessuna nuova scheda" % i)
        if positions is not None:
            positions.append(b.js("Array.prototype.indexOf.call(document.querySelectorAll(%s),(%s))" % (json.dumps(choices_css), answer_js)))
        if wrong_js and i % 4 == 1:
            tap(b, wrong_js)
            b.settle(60)
            check(not b.js("!!document.querySelector('.good')"), "turno %d: una risposta sbagliata e' stata accettata" % i)
        tap(b, answer_js)
        check(b.wait(done_js, 2), "turno %d: risposta giusta non accettata" % i)


def play_match(b, t, rounds):
    b.go(t.url("index.html?game=match"))
    answer = "Array.prototype.filter.call(document.querySelectorAll('.match-photo'),function(e){return e.getAttribute('aria-label')==='Figura: '+document.querySelector('.match-word').textContent})[0]"
    wrong = "Array.prototype.filter.call(document.querySelectorAll('.match-photo'),function(e){return e.getAttribute('aria-label')!=='Figura: '+document.querySelector('.match-word').textContent})[0]"
    positions = []
    lesson(b, rounds, answer, wrong, "!!document.querySelector('.match-photo.good')", positions, ".match-photo")
    return positions, 2


def play_same(b, t, rounds):
    b.go(t.url("index.html?game=same"))
    answer = "document.querySelector('.sameanswers .answer[data-a=\"'+document.querySelector('.sameexample').getAttribute('data-figure')+'\"]')"
    wrong = "Array.prototype.filter.call(document.querySelectorAll('.sameanswers .answer'),function(e){return e.getAttribute('data-a')!==document.querySelector('.sameexample').getAttribute('data-figure')})[0]"
    positions = []
    lesson(b, rounds, answer, wrong, "!!document.querySelector('.answer.good')", positions, ".sameanswers .answer")
    return positions, 3


def play_memory(b, t, rounds):
    b.go(t.url("index.html?game=memory"))
    check(b.js("document.getElementById('status').textContent") == "Ricorda", "ricorda: la barra non mostra il nome del gioco")
    sizes = []
    for i in range(rounds):
        check(b.wait("document.querySelector('.mem.closed') && !document.querySelector('.mem.done')", 6), "mazzo %d assente" % i)
        cards = b.js("Array.prototype.map.call(document.querySelectorAll('.mem'),function(e){return e.dataset.v})")
        sizes.append(len(cards) // 2)
        for value in sorted(set(cards)):
            for index in [k for k, v in enumerate(cards) if v == value]:
                check(b.wait("document.querySelectorAll('.mem')[%d].classList.contains('closed')" % index, 3), "carta non coperta")
                tap(b, "document.querySelectorAll('.mem')[%d]" % index)
            check(b.wait("document.querySelectorAll('.mem.done').length>=2 || !document.querySelector('.mem.done')", 3), "coppia non riconosciuta")
            b.settle(380)
    check(sizes == [min(4, 2 + i // 2) for i in range(rounds)], "progressione Ricorda inattesa: %s" % sizes)


def play_habitat(b, t, rounds):
    b.go(t.url("index.html?game=habitat1"))
    answer = ("(function(){var n=document.querySelector('.habitat-name').textContent;var a=habitatAnimals.concat(habitatAnimals2).filter(function(x){return x.name===n})[0];"
              "return document.querySelector('.habitat-zone[data-env=\"'+a.env+'\"]')})()")
    zones = []
    for i in range(12):
        check(b.wait("document.querySelector('.habitatboard') && !document.querySelector('.habitat-zone.good')", 6), "scheda habitat %d assente" % i)
        zones.append(b.js("document.querySelectorAll('.habitat-zone').length"))
        tap(b, answer)
        check(b.wait("!!document.querySelector('.habitat-zone.good')", 2), "habitat: risposta non accettata")
    check(zones == [2] * 6 + [3] * 6, "habitat: livelli inattesi %s" % zones)
    check(b.wait("!!document.querySelector('.colori-choice')", 6), "dopo 12 animali non si passa a Colori")


def play_colori(b, t, rounds):
    b.go(t.url("index.html?game=colori"))
    answer = ("(function(){var n=document.querySelector('.colori-figure img').alt;var a=coloriAnimals.filter(function(x){return x.name===n})[0];"
              "return Array.prototype.filter.call(document.querySelectorAll('.colori-choice'),function(e){return e.getAttribute('aria-label')===a.answer.join(' e ')})[0]})()")
    dots, positions = [], []
    for i in range(rounds):
        check(b.wait("document.querySelector('.colori-choice') && !document.querySelector('.colori-choice.good')", 6), "colori: scheda %d assente" % i)
        dots.append(b.js("(%s).querySelectorAll('.colori-dot').length" % answer))
        positions.append(b.js("Array.prototype.indexOf.call(document.querySelectorAll('.colori-choice'),%s)" % answer))
        tap(b, answer)
        check(b.wait("!!document.querySelector('.colori-choice.good')", 2), "colori: risposta non accettata")
    check(dots == [1] * 3 + [2] * (rounds - 3), "colori: passaggio a due colori errato %s" % dots[:8])
    return positions, 3


def play_count(b, t, rounds):
    b.go(t.url("conta-flip-v4.html"))
    answer = "Array.prototype.filter.call(document.querySelectorAll('.number'),function(e){return e.textContent===document.getElementById('art').getAttribute('data-n')})[0]"
    positions, seen = [], []
    for i in range(rounds):
        check(b.wait("!document.querySelector('.number.good')", 4), "conta: turno %d bloccato" % i)
        state = b.js("({n:+document.getElementById('art').getAttribute('data-n'),o:Array.prototype.map.call(document.querySelectorAll('.number'),function(e){return +e.textContent}),f:document.querySelectorAll('.figure').length})")
        cap = 3 if i < 4 else 5 if i < 10 else 8
        check(2 <= state["n"] <= cap, "conta: quantita' %d fuori fascia al turno %d" % (state["n"], i))
        check(state["f"] == state["n"], "conta: figure %d per quantita' %d" % (state["f"], state["n"]))
        check(b.wait("Array.prototype.every.call(document.querySelectorAll('#art img'),function(e){var r=e.getBoundingClientRect(),s=getComputedStyle(e);return e.complete&&e.naturalWidth>0&&r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'&&+s.opacity>0&&e.parentNode.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2));})", 4), "conta: figure non visibili o risorsa non caricata al turno %d" % i)
        check(len(set(state["o"])) == 3 and state["n"] in state["o"] and min(state["o"]) >= 2, "conta: alternative errate %s" % state["o"])
        seen.append(state["n"])
        positions.append(state["o"].index(state["n"]))
        if i % 5 == 0:  # touching the objects counts them, once each
            tap(b, "document.querySelector('.figure')")
            tap(b, "document.querySelector('.figure')")
            check(b.js("document.querySelectorAll('.figure.done').length") == 1, "conta: la stessa figura contata due volte")
        tap(b, answer)
        check(b.wait("!!document.querySelector('.number.good')", 2), "conta: risposta non accettata")
    check(all(a != c for a, c in zip(seen[10:], seen[11:])), "conta: stessa quantita' due volte di fila")
    return positions, 3


# --- standalone pages ---------------------------------------------------------------------
def play_parole(b, t, rounds):
    spell(b, t, "parole.html", rounds)
    spell(b, t, "parole.html?serie=2", 4)  # the second series, chosen by the educator


def spell(b, t, page, rounds):
    b.go(t.url(page))
    b.js("localStorage.clear()")
    b.go(t.url(page))
    for i in range(rounds):
        check(b.wait("document.querySelector('.tile') && document.getElementById('tiles').className.indexOf('locked')<0 && !document.getElementById('tiles').hidden", 6), "parole: tessere bloccate al turno %d" % i)
        slots = b.js("document.querySelectorAll('.slot').length")
        for position in range(slots):
            placed = False
            for index in range(slots):
                if not b.js("!!document.querySelectorAll('.tile')[%d] && !document.querySelectorAll('.tile')[%d].disabled" % (index, index)):
                    continue
                tap(b, "document.querySelectorAll('.tile')[%d]" % index)
                if b.wait("document.querySelectorAll('.slot.filled').length>%d" % position, .4):
                    placed = True
                    break
            check(placed, "parole: nessuna tessera accettata al posto %d" % position)
        check(b.wait("!document.getElementById('reward').hidden", 3), "parole: nessun premio")
        if i == 0:
            check(b.wait("document.getElementById('reward').hidden", 9), "parole: il premio non avanza da solo")
        else:
            tap(b, q("#next"))


def play_scacchi(b, t, rounds):
    b.go(t.url("scacchi-stelle.html?flow=1&stage=0"))
    visited = set()
    cell = "document.querySelector('.sq[data-r=\"%d\"][data-c=\"%d\"]')"
    for i in range(rounds):
        check(b.wait("!locked && step<totalStars()", 6), "scacchi: tappa %d bloccata" % i)
        stage = b.js("flowIndex")
        visited.add(stage)
        for move in range(30):
            if b.js("step>=totalStars() || flowIndex!==%d" % stage):
                break
            check(b.wait("!locked", 3), "scacchi: scacchiera bloccata")
            dest = b.js("(function(){var s=availableStars();for(var i=0;i<s.length;i++)if(allowed(position,s[i]))return s[i];return moveCloser()})()")
            check(dest, "scacchi: tappa %d senza mossa possibile" % (stage + 1))
            before = b.js("JSON.stringify([position,step])")
            tap(b, cell % (dest[0], dest[1]))
            check(b.wait("JSON.stringify([position,step])!==%s || flowIndex!==%d" % (json.dumps(before), stage), 2), "scacchi: mossa ignorata alla tappa %d" % (stage + 1))
        check(b.wait("!!document.querySelector('.diego-premio-oggetto') || flowIndex!==%d || step===0" % stage, 4), "scacchi: nessun premio alla tappa %d" % (stage + 1))
        if b.js("!!document.querySelector('.diego-premio-oggetto')"):
            tap(b, q("#diego-salta"))
    total = b.js("flowSteps.length")
    if rounds >= total:
        check(len(visited) == total, "scacchi: provate %d tappe su %d" % (len(visited), total))
    print("        scacchi: %d tappe provate su %d" % (len(visited), total))


def play_bolle(b, t, rounds):
    b.go(t.url("trova-il-numero.html"))
    b.js(SOUND_JS)
    sizes = []
    for i in range(rounds):
        check(b.wait("target!==null && found===0 && document.querySelector('.number')", 8), "bolle: scheda %d assente" % i)
        digit = b.js("target")
        sizes.append(b.js("document.querySelectorAll('.number').length"))
        wrong = "Array.prototype.filter.call(document.querySelectorAll('.number'),function(e){return e.getAttribute('data-number')!=='%d'})[0].querySelector('circle')" % digit
        tap(b, wrong)
        check(b.js("found") == 0, "bolle: bolla sbagliata accettata")
        for index in range(b.js("total")):
            tap(b, "document.querySelectorAll('.number[data-number=\"%d\"]:not(.found) circle')[0]" % digit)
            check(b.wait("found===%d" % (index + 1), 2), "bolle: tocco ignorato (capitolo %d, %d/%d)" % (digit, index, sizes[-1]))
        finale(b, "bolle")
        check(b.wait("!!document.querySelector('.diego-premio-oggetto')", 5), "bolle: nessun premio")
        tap(b, q("#next"))
    if rounds == 10:  # after the last chapter the game moves on to Unisci
        check(b.wait("location.pathname.indexOf('unisci-quantita.html')>=0", 8), "bolle: dopo il capitolo 0 non si passa a Unisci")
    expected = [[6, 9, 12, 16, 28][min(4, i // 2)] for i in range(rounds)]
    check(sizes == expected, "bolle: densita' %s attesa %s" % (sizes, expected))


def play_unisci(b, t, rounds):
    b.go(t.url("unisci-quantita.html"))
    b.js("localStorage.clear()")
    b.go(t.url("unisci-quantita.html"))
    b.js(SOUND_JS)
    levels = []
    for i in range(rounds):
        check(b.wait("document.querySelectorAll('.pair-tile.matched').length===0 && document.querySelector('.number-tile')", 6), "unisci: scheda %d assente" % i)
        values = b.js("Array.prototype.map.call(document.querySelectorAll('.number-tile'),function(e){return +e.getAttribute('data-value')})")
        levels.append(len(values))
        for n in values:
            tap(b, q('.number-tile[data-value="%d"]' % n))
            tap(b, q('.quantity-tile[data-value="%d"]' % n))
            check(b.wait("document.querySelector('.number-tile[data-value=\"%d\"]').classList.contains('matched')" % n, 2), "unisci: coppia %d non accettata" % n)
        check(b.js("document.querySelectorAll('#lines line').length") == len(values), "unisci: linee mancanti")
        finale(b, "unisci")
        check(b.wait("!!document.querySelector('.diego-premio-oggetto')", 4), "unisci: nessun premio")
        tap(b, q("#diego-salta"))
    check(levels[:2] == [3, 3] and max(levels) <= 5, "unisci: livelli inattesi %s" % levels)


def trace_level(b):
    """Finger along every stroke of the open pregrafismo exercise."""
    client = ("(function(){var P=PregrafismoTest,m=document.getElementById('board').getScreenCTM();"
              "return P.state.samples.map(function(p){return [p.x*m.a+p.y*m.c+m.e,p.x*m.b+p.y*m.d+m.f]})})()")
    for stroke in range(b.js("PregrafismoTest.state.parts.length")):
        points = b.js(client)
        b.touch("touchStart", *points[0])
        for x, y in points[1::2] + [points[-1]]:
            b.touch("touchMove", x, y)
            if b.js("PregrafismoTest.state.done || PregrafismoTest.state.stroke>%d" % stroke):
                break
        b.touch("touchEnd")
        if not b.wait("PregrafismoTest.state.done || PregrafismoTest.state.stroke>%d" % stroke, 1.5):
            raise Failure("tratto %d non completato (arrivato a %s/%s)" % (stroke, b.js("PregrafismoTest.state.index"), b.js("PregrafismoTest.state.samples.length")))


def play_pregrafismo(b, t, rounds, entry="", levels=None):
    b.go(t.url("pregrafismo.html" + entry))
    b.js("localStorage.clear()")
    b.go(t.url("pregrafismo.html" + entry))
    for i in range(levels or rounds):
        check(b.wait("!PregrafismoTest.state.done && !document.getElementById('play').hidden && PregrafismoTest.state.parts.length", 6), "segni: esercizio %d assente" % i)
        label = b.js("document.getElementById('ex-title').getAttribute('aria-label')")
        try:
            trace_level(b)
        except Failure as failure:
            raise Failure("'%s': %s" % (label, failure))
        check(b.wait("PregrafismoTest.state.done", 3), "'%s': esercizio non concluso" % label)
        check(b.js("PregrafismoTest.fxStats().starts>0 && PregrafismoTest.fxStats().count<=16"), "'%s': premio locale fuori budget o assente" % label)
        if i + 1 < (levels or rounds):
            tap(b, q("#next"))
    if not entry and rounds >= 96:
        total = b.js("PregrafismoTest.learningPath.length")
        check(rounds >= total, "segni: %d percorsi, provati %d" % (total, rounds))


def play_scrivi(b, t, rounds):
    play_pregrafismo(b, t, rounds, "?raccolta=scrivi", min(rounds, 36))
    check(b.js("document.title") == "Diego · Caratteri", "caratteri: titolo inatteso")
    check(b.js("document.querySelector('.pregra-brand').textContent.trim()") == "CARATTERI", "caratteri: intestazione inattesa")
    check(b.js("document.getElementById('deckScrivi').textContent") == "CARATTERI", "caratteri: nome raccolta inatteso")


def play_nome(b, t, rounds):
    play_pregrafismo(b, t, rounds, "?raccolta=diego", 1)


def acqua_senza_pesca(b, where):
    """La pesca ha un gioco suo: in Acqua non restano ne' pulsante ne' parole ne' identificatori."""
    found = b.js(r"""(function(){var re=/pesca|lenza|fish/i,hits=[],t=document.body.innerText;
      if(re.test(t))hits.push('testo: '+t.match(re)[0]);
      Array.prototype.forEach.call(document.querySelectorAll('[aria-label],[title],[alt],[id]'),function(e){
        ['aria-label','title','alt','id'].forEach(function(a){var v=e.getAttribute(a);if(v&&re.test(v))hits.push(a+': '+v)})});
      return hits})()""")
    check(not found, "acqua (%s): la pesca e' ancora presente %s" % (where, found))


def nomi_visibili(b, where):
    """Testo che si vede, etichette accessibili, titoli e testi alternativi: nessun nome vecchio."""
    found = b.js(r"""(function(){var re=/\b(memoria|diverso)\b/i,hits=[],t=document.body.innerText;
      if(re.test(t))hits.push('testo: '+t.match(re)[0]);
      if(re.test(document.title))hits.push('titolo: '+document.title);
      Array.prototype.forEach.call(document.querySelectorAll('[aria-label],[title],[alt]'),function(e){
        ['aria-label','title','alt'].forEach(function(a){var v=e.getAttribute(a);if(v&&re.test(v))hits.push(a+': '+v)})});
      return hits})()""")
    check(not found, "%s: nome vecchio visibile %s" % (where, found))


def play_acqua(b, t, rounds):
    b.go(t.url("acqua.html"))
    acqua_senza_pesca(b, "acqua.html")
    w, h = b.js("[innerWidth,innerHeight]")
    for i in range(rounds):
        b.tap(w * (.2 + .6 * ((i * 37) % 100) / 100), h * (.3 + .4 * ((i * 53) % 100) / 100))
    check(b.js("waves.length<=22 && droplets.length<=56"), "acqua: effetti senza limite")
    check(b.wait("seaFrame===0", 4), "acqua: l'animazione non si ferma a mare calmo")
    check(b.js("!document.getElementById('fishBtn') && splashExtra.state().mode==='water'"), "acqua: pesca ancora presente")
    b.go(t.url("acqua.html?game=pool"))
    # Tizen: pointer first, the finger then arrives as touch and a stale pointerup follows: keep filling
    b.js("(function(){var el=document.getElementById('tapwater'),o={bubbles:true,cancelable:true,pointerId:7,pointerType:'touch',button:0};"
         "window.__finger=function(type){var e=new Event(type,{bubbles:true,cancelable:true});Object.defineProperty(e,'changedTouches',{value:[{identifier:3,clientX:5,clientY:5}]});el.dispatchEvent(e)};"
         "el.dispatchEvent(new PointerEvent('pointerdown',o));__finger('touchstart');window.dispatchEvent(new PointerEvent('pointerup',o))})()")
    time.sleep(.4)
    check(b.js("hold&&poolLevel>0"), "piscina: un pointerup spurio interrompe il dito che tiene premuto")
    b.js("__finger('touchend')")
    check(b.js("!hold"), "piscina: alzando il dito l'acqua non si ferma")
    b.go(t.url("acqua.html?game=pool"))
    x, y = centre(b, q("#tapwater"))
    b.touch("touchStart", x, y)
    check(b.wait("poolLevel>=100", 10), "piscina: non si riempie tenendo premuto (%s)" % b.js("poolLevel"))
    b.touch("touchEnd")
    check(b.wait("!!document.querySelector('.diego-premio-oggetto')", 3), "piscina: nessun premio")


def play_pesca(b, t, rounds):
    b.go(t.url("pesca.html"))
    check(b.wait("splashExtra.state().mode==='fish' && frameId===0", 5), "pesca: non apre direttamente la lenza o il canvas non si ferma")
    check(b.js("!document.getElementById('fishBtn')"), "pesca: commutatore acqua ancora presente")
    catches=[]
    for attempt in range(min(rounds,4)):
        check(b.wait("splashExtra.state().phase==='trace'", 6), "pesca: non riparte")
        rect = b.js("(function(){var r=document.getElementById('sea').getBoundingClientRect();return [r.left,r.top]})()")
        points = b.js("(function(){var a=[];for(var i=0;i<=40;i++){var p=splashExtra.point(i/40);a.push([p.x,p.y])}return a})()")
        b.touch("touchStart", points[0][0] + rect[0], points[0][1] + rect[1])
        for x, y in points[1:]:
            b.touch("touchMove", x + rect[0], y + rect[1])
        b.touch("touchEnd")
        check(b.wait("splashExtra.state().catches===%d" % (attempt + 1), 3), "pesca: la linea seguita non fa abboccare (%s)" % b.js("JSON.stringify(splashExtra.state())"))
        catches.append(b.js("splashExtra.state().catchName"))
    check(all(a and c and a!=c for a,c in zip(catches,catches[1:])), "pesca: premio ripetuto o mancante")
    tap(b, q("#next"))
    check(b.wait("splashExtra.state().phase==='trace' && splashExtra.state().progress===0 && frameId===0", 4), "pesca: avanti non ripristina la lenza")
    tap(b, q("#home"))
    check(b.wait("!!document.querySelector('[data-game=pesca]') && !document.querySelector('[data-game=odd]')", 5), "pesca: menu non aggiornato")
    b.go(t.url("index.html?game=odd"))
    check(b.wait("location.pathname.endsWith('/pesca.html') && splashExtra.state().mode==='fish'", 5), "pesca: vecchio link Diverso non reindirizzato")


# Le quindici tessere della home, nell'ordine in cui compaiono.
ETICHETTE = ["Segni", "Diego", "Caratteri", "Parole", "Scacchi", "Abbina", "Conta", "Unisci", "Bolle", "Uguale",
             "Ricorda", "Pesca", "Animali", "Colori", "Acqua"]


def play_menu(b, t, rounds):
    b.go(t.url("index.html"))
    ids = b.js("Array.prototype.map.call(document.querySelectorAll('.diego-menu-card'),function(e){return e.dataset.game})")
    check(len(ids) == 15 and "pesca" in ids and "odd" not in ids, "menu: attesi 15 esercizi, Pesca al posto di Diverso")
    labels = b.js("Array.prototype.map.call(document.querySelectorAll('.diego-menu-card h2'),function(e){return e.textContent})")
    check(labels == ETICHETTE, "menu: etichette o ordine inattesi %s" % labels)
    check(labels.index("Pesca") == 11 and ids[10] == "memory", "menu: Pesca non occupa il posto che era di Diverso")
    pesca = b.js("(function(){var s=document.querySelector('.diego-menu-card[data-game=pesca] img').getAttribute('src');"
                 "return [s,Array.prototype.filter.call(document.querySelectorAll('.diego-menu-card img'),function(i){return i.getAttribute('src')===s}).length,"
                 "DiegoBestiario.cards().some(function(c){return s.slice(-(c.file.length+5))==='/'+c.file+'.png'})]})()")
    check(pesca[0].endswith("/pesce-luna-01.png") and pesca[1] == 1 and pesca[2], "menu: l'illustrazione di Pesca non e' canonica o e' condivisa %s" % pesca)
    check(b.js("document.querySelector('.diego-menu-card[data-game=memory] img').getAttribute('src').slice(-11)==='/memory.png'"), "menu: Ricorda ha cambiato illustrazione")
    check(not b.js(r"/[\u{1F300}-\u{1FAFF}\u2600-\u27BF]/u.test(document.body.innerText)"), "menu: emoji visibile")
    nomi_visibili(b, "index.html")
    for game in ids:
        check(b.wait("!!document.querySelector('.diego-menu-card')", 5), "menu non tornato prima di " + game)
        card = q('.diego-menu-card[data-game="%s"]' % game)
        b.js(card + '.scrollIntoView({block:"nearest"})')
        tap(b, card)
        check(b.wait("!document.querySelector('.diego-menu-card') && document.readyState==='complete' && !!document.querySelector('[data-diego-nav=home]')", 8), "menu: %s non si apre o non ha HOME" % game)
        b.settle(200)
        tap(b, q("[data-diego-nav=home]"))
        check(b.wait("!!document.querySelector('.diego-menu-card')", 8), "HOME da %s non torna al menu" % game)
        b.settle(100)


def play_nomi(b, t, rounds):
    """Ricorda e Pesca hanno preso il posto di Memoria e Diverso: nessuna schermata usa piu' i nomi vecchi."""
    b.go(t.url("index.html"))
    topics = b.js("topics.map(function(x){return x.id})")
    check("memoria" in topics and "pesca" in topics, "argomenti: attesi Ricorda (id memoria) e Pesca %s" % topics)
    pages = ["pesca.html", "acqua.html", "acqua.html?game=splash", "acqua.html?game=pool"]
    pages += ["index.html?topic=" + x for x in topics] + ["index.html?game=" + g for g in ("match", "same", "memory", "habitat1", "colori")]
    for page in pages:
        b.go(t.url(page))
        nomi_visibili(b, page)
        if page.startswith("acqua"):
            acqua_senza_pesca(b, page)
    b.go(t.url("index.html?topic=memoria"))
    check(b.js("document.querySelector('h1').textContent") == "Ricorda", "argomento Ricorda: titolo inatteso")
    b.go(t.url("index.html?game=odd"))
    check(b.wait("location.pathname.endsWith('/pesca.html')", 5), "il vecchio indirizzo di Diverso non porta a Pesca")
    nomi_visibili(b, "index.html?game=odd")


def play_casualita(b, t, rounds):
    """Where does the right answer end up? Thousands of cards dealt by the game code itself."""
    checks = [
        ("uguale", "index.html?game=same", "renderSame", 3,
         "Array.prototype.indexOf.call(document.querySelectorAll('.sameanswers .answer'),document.querySelector('.sameanswers .answer[data-a=\"'+document.querySelector('.sameexample').getAttribute('data-figure')+'\"]'))"),
        ("abbina", "index.html?game=match", "renderMatch", 2,
         "Array.prototype.map.call(document.querySelectorAll('.match-photo'),function(e){return e.getAttribute('aria-label')}).indexOf('Figura: '+document.querySelector('.match-word').textContent)"),
        ("colori", "index.html?game=colori", "renderColori", 3,
         "(function(){var n=document.querySelector('.colori-figure img').alt,a=coloriAnimals.filter(function(x){return x.name===n})[0];return Array.prototype.map.call(document.querySelectorAll('.colori-choice'),function(e){return e.getAttribute('aria-label')}).indexOf(a.answer.join(' e '))})()"),
        ("conta", "conta-flip-v4.html", None, 3,
         "Array.prototype.map.call(document.querySelectorAll('.number'),function(e){return e.textContent}).indexOf(document.getElementById('art').getAttribute('data-n'))"),
    ]
    spread = {}
    for name, page, render, slots, position in checks:
        b.go(t.url(page))
        deal = "%s()" % render if render else "document.getElementById('next').click()"
        counts = b.js("(function(){var c=[];for(var k=0;k<%d;k++)c.push(0);for(var i=0;i<1200;i++){%s;c[%s]++}return c})()" % (slots, deal, position))
        spread[name] = counts
        expected = 1200.0 / slots
        check(all(abs(x - expected) < 5 * (expected * (1 - 1.0 / slots)) ** .5 for x in counts), "%s: posizione della risposta non uniforme %s" % (name, counts))
    print("       ", spread)


def play_sessione(b, t, rounds):
    """A whole afternoon: hundreds of new cards without reloading. Nothing may pile up."""
    b.call("HeapProfiler.enable")

    def footprint():
        b.settle(1200)
        b.call("HeapProfiler.collectGarbage")
        return b.js("({nodes:document.getElementsByTagName('*').length,heap:performance.memory.usedJSHeapSize,"
                    "timers:window.DiegoRuntime?DiegoRuntime.diagnostics().pendingTimers:0})")

    found = {}
    for name, page, deal in (("uguale", "index.html?game=same", "renderSame()"), ("abbina", "index.html?game=match", "renderMatch()"),
                             ("ricorda", "index.html?game=memory", "renderMemory()"), ("animali", "index.html?game=habitat2", "renderHabitat()"),
                             ("conta", "conta-flip-v4.html", "document.getElementById('next').click()"), ("bolle", "trova-il-numero.html", "draw()"),
                             ("unisci", "unisci-quantita.html", "document.getElementById('again').click()"),
                             ("scacchi", "scacchi-stelle.html", "reset()"), ("segni", "pregrafismo.html", "PregrafismoTest.openAt(Math.floor(Math.random()*60))")):
        b.go(t.url(page))
        many = "for(var i=0;i<%d;i++){%s}" % (rounds, deal)
        b.js("(function(){%s})()" % many)
        start = footprint()
        for _ in range(4):
            b.js("(function(){%s})()" % many)
        end = footprint()
        check(b.js("location.pathname").endswith(page.split("?")[0]), name + ": la prova e' finita su un'altra pagina")
        grown = (end["heap"] - start["heap"]) / 1e6
        found[name] = (end["nodes"] - start["nodes"], round(grown, 1), end["timers"])
        check(abs(end["nodes"] - start["nodes"]) <= 40 and grown < 8 and end["timers"] <= 4,
              "%s: dopo %d schede nodi %+d, memoria %+.1f MB, timer %d" % (name, rounds * 5, end["nodes"] - start["nodes"], grown, end["timers"]))
    print("        (nodi, MB, timer) dopo %d schede:" % (rounds * 5), found)


GAMES = collections.OrderedDict([("casualita", (play_casualita, 1)), ("sessione", (play_sessione, 300)),
    ("menu", (play_menu, 1)), ("nomi", (play_nomi, 1)), ("abbina", (play_match, 24)), ("uguale", (play_same, 30)), ("pesca", (play_pesca, 4)),
    ("ricorda", (play_memory, 7)), ("animali", (play_habitat, 12)), ("colori", (play_colori, 18)), ("conta", (play_count, 36)),
    ("parole", (play_parole, 10)), ("scacchi", (play_scacchi, 66)), ("bolle", (play_bolle, 10)), ("unisci", (play_unisci, 8)),
    ("segni", (play_pregrafismo, 96)), ("lettere", (play_scrivi, 36)), ("nome", (play_nome, 1)), ("acqua", (play_acqua, 40)),
])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", default="flip,modern")
    parser.add_argument("--game", default="")
    parser.add_argument("--viewport", default="lim-1080")
    parser.add_argument("--rounds", type=float, default=1.0, help="multiply the default number of rounds")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--out", default=str(ROOT / ".lab" / "out" / "play"))
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    wanted = [g for g in args.game.split(",") if g] or list(GAMES)
    failures, report = 0, []
    for engine in args.engine.split(","):
        if not engine_binary(engine)[0]:
            print("SALTATO motore %s (non disponibile)" % engine)
            continue
        target = Target(engine, args.root)
        for viewport in args.viewport.split(","):
            for name in wanted:
                function, rounds = GAMES[name]
                if args.rounds != 1:
                    rounds = max(12 if name == "animali" else 4, int(rounds * args.rounds))
                browser = Browser(engine, *VIEWPORTS[viewport])
                browser.on_new_document(NO_WORKER)
                started, result = time.time(), {"engine": engine, "viewport": viewport, "game": name, "rounds": rounds, "errors": []}
                try:
                    outcome = function(browser, target, rounds)
                    if outcome:
                        positions, slots = outcome
                        spread = [positions.count(k) for k in range(slots)]
                        result["positions"] = spread
                        check(len(positions) < 24 or min(spread) >= len(positions) // (slots * 3), "posizione della risposta poco casuale %s" % spread)
                except Failure as failure:
                    result["errors"].append(str(failure))
                except Exception as error:
                    result["errors"].append("LABORATORIO %s" % " ".join(traceback.format_exception_only(type(error), error))[:300])
                result["errors"] += sorted(set("ERRORE-JS " + e for e in browser.errors))[:6]
                result["seconds"] = round(time.time() - started, 1)
                if result["errors"]:
                    failures += 1
                    try:
                        browser.screenshot(out / ("%s-%s-%s.png" % (engine, viewport, name)))
                    except Exception:
                        pass
                browser.close()
                report.append(result)
                print("%-6s %-10s %-8s %5.1fs %s %s" % (engine, viewport, name, result["seconds"], "FAIL" if result["errors"] else "ok  ", " | ".join(result["errors"]) or result.get("positions", "")), flush=True)
        target.close()
    (out / "play.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print("GIOCHI: %d prove, %d fallite" % (len(report), failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
