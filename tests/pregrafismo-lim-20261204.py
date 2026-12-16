#!/usr/bin/env python3
"""Synthetic Tizen-like mixed-event regressions for Diego pregrafismo."""
from pathlib import Path
import json, socket, subprocess, time, urllib.request
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0)); port=sock.getsockname()[1]
drv=subprocess.Popen(["geckodriver","--port",str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
session=None
def wd(method,url,payload=None):
    raw=json.dumps(payload).encode() if payload is not None else None
    req=urllib.request.Request(f"http://127.0.0.1:{port}{url}",data=raw,method=method,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=25) as resp:return json.load(resp)["value"]
def js(code):
    return wd("POST",f"/session/{session}/execute/sync",{"script":code,"args":[]})
def check(cond,msg):
    assert cond,msg
    print("PASS",msg,flush=True)
try:
    for _ in range(45):
        try:wd("GET","/status");break
        except Exception:time.sleep(.1)
    session=wd("POST","/session",{"capabilities":{"alwaysMatch":{"browserName":"firefox","moz:firefoxOptions":{"args":["-headless","--width=1920","--height=1080"]}}}})["sessionId"]
    wd("POST",f"/session/{session}/url",{"url":(Path(__file__).resolve().parents[1]/"pregrafismo.html").as_uri()})
    check(js("return !!window.PregrafismoTest && !!window.PointerEvent"),"Pagina e PointerEvent presenti")
    # Start as a PointerEvent; Tizen then provides the actual TouchEvent stream.
    check(js("""
    PregrafismoTest.openLevel(0,0);
    var P=PregrafismoTest,B=document.getElementById('board'),p=P.state.samples[0],q=B.createSVGPoint();
    q.x=p.x;q.y=p.y;var sc=q.matrixTransform(B.getScreenCTM());
    B.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,
      pointerType:'touch',pointerId:42,clientX:sc.x,clientY:sc.y,button:0}));
    var t={identifier:7,clientX:sc.x,clientY:sc.y};
    var e=new Event('touchstart',{bubbles:true,cancelable:true});
    Object.defineProperty(e,'changedTouches',{value:[t]});B.dispatchEvent(e);
    return P.state.source==='touch' && P.state.id===7 && P.state.down;
    """),"Il touch reale subentra al pointer senza perdere il contatto")
    check(js("""
    var P=PregrafismoTest,B=document.getElementById('board'),p=P.state.samples[25],q=B.createSVGPoint();
    q.x=p.x;q.y=p.y;var sc=q.matrixTransform(B.getScreenCTM());
    window.dispatchEvent(new PointerEvent('pointermove',{bubbles:true,
      pointerType:'touch',pointerId:42,clientX:sc.x,clientY:sc.y}));
    return P.state.index===0 && P.state.source==='touch';
    """),"Eventi pointer duplicati ignorati durante il tocco")
    check(js("""
    var P=PregrafismoTest,B=document.getElementById('board'),samples=P.state.samples;
    for(var i=1;i<Math.floor(samples.length*.77);i+=3){
      var q=B.createSVGPoint();q.x=samples[i].x;q.y=samples[i].y;
      var sc=q.matrixTransform(B.getScreenCTM());
      var t={identifier:7,clientX:sc.x,clientY:sc.y};
      var e=new Event('touchmove',{bubbles:true,cancelable:true});
      Object.defineProperty(e,'changedTouches',{value:[t]});window.dispatchEvent(e);
    }
    var canvas=document.getElementById('ink-canvas');
    return P.state.index>samples.length*.6 && P.state.down &&
      canvas.width>0 && P.state.strokeCaptures[0].length>5;
    """),"Il tocco segue la linea con inchiostro Canvas attivo")
    time.sleep(.25)
    check(js("""
    var P=PregrafismoTest,s=P.state;
    return s.parts[0].ink.style.strokeDashoffset!=='0' && s.down;
    """),"Durante il gesto il progresso non ridisegna l'intero percorso SVG")
    result=js("""
    var P=PregrafismoTest,B=document.getElementById('board'),samples=P.state.samples;
    var q=B.createSVGPoint(),p=samples[samples.length-1];
    q.x=p.x;q.y=p.y;var sc=q.matrixTransform(B.getScreenCTM());
    var t={identifier:7,clientX:sc.x,clientY:sc.y};
    var e=new Event('touchend',{bubbles:true,cancelable:true});
    Object.defineProperty(e,'changedTouches',{value:[t]});window.dispatchEvent(e);
    return {done:P.state.done,down:P.state.down,source:P.state.source,index:P.state.index,samples:P.state.samples.length,stroke:P.state.stroke,ink:P.state.parts[0].ink.style.strokeDashoffset};
    """)
    check(result['done'] and not result['down'] and result['source'] is None and result['ink'] in ('0','0px'),"Il rilascio del dito completa la linea anche senza l'ultimo touchmove")
    check(js("""
    PregrafismoTest.openLevel(0,0);
    var P=PregrafismoTest,B=document.getElementById('board'),p=P.state.samples[0],q=B.createSVGPoint();
    q.x=p.x;q.y=p.y;var sc=q.matrixTransform(B.getScreenCTM());
    var t={identifier:81,clientX:sc.x,clientY:sc.y};
    var e=new Event('touchstart',{bubbles:true,cancelable:true});
    Object.defineProperty(e,'changedTouches',{value:[t]});B.dispatchEvent(e);
    var e2=new Event('touchcancel',{bubbles:true,cancelable:true});
    Object.defineProperty(e2,'changedTouches',{value:[t]});window.dispatchEvent(e2);
    return !P.state.down && P.state.source===null;
    """),"Il touchcancel non lascia il disegno bloccato")
    check(js("""
    PregrafismoTest.openLevel(4,0);
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board');
    var toClient=function(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;return q.matrixTransform(B.getScreenCTM())};
    var start=toClient(S.samples[0]);
    if(!P.startGesture({clientX:start.x,clientY:start.y},901,'manual'))return false;
    var points=S.samples.slice();
    for(var i=1;i<points.length;i+=3){
       var sc=toClient(points[Math.min(i,points.length-1)]);
       P.moveGesture({clientX:sc.x,clientY:sc.y},901);
    }
    if(S.stroke!==1){var sc=toClient(points[points.length-1]);P.moveGesture({clientX:sc.x,clientY:sc.y},901)}
    if(S.stroke!==1||S.down||S.samples!==S.parts[1].samples)return false;
    var second=toClient(S.samples[0]);
    return P.startGesture({clientX:second.x,clientY:second.y},902,'manual') && S.down && S.stroke===1;
    """),"Passaggio senza attesa fra due linee nello stesso esercizio")
    check(js("""
    var P=PregrafismoTest;
    if(P.letterPath.length!==26||P.numberPath.length!==10||P.learningPath.length!==96)return false;
    P.chapterMenu();document.getElementById('deckScrivi').click();
    return document.querySelectorAll('#chapters .chapter').length===4;
    """),"Raccolta SCRIVI separata: 26 maiuscole, 10 cifre, 96 percorsi")
    result=js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board'),fail=[];
    function point(p,dx,dy){var q=B.createSVGPoint();q.x=p.x+dx;q.y=p.y+dy;
      var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    // Use real browser coordinate transforms with intentionally sparse input and 30-unit offset.
    var route=P.letterPath.concat(P.numberPath);
    for(var i=0;i<route.length;i++){
      var r=route[i]; P.openLevel(r.ci,r.li);
      for(var j=0;j<S.parts.length&&!S.done;j++){
        var points=S.samples.slice(),id=1000+j;
        if(!P.startGesture(point(points[0],26,25),id,'manual'))break;
        for(var k=1;k<points.length&&S.down;k+=3)P.moveGesture(point(points[k],26,25),id);
        if(S.down)P.moveGesture(point(points[points.length-1],26,25),id);
        P.endGesture(id);
        if(S.stroke!==j+1)break;
      }
      if(!S.done)fail.push(P.chapters[r.ci].levels[r.li][0]);
    }
    return fail;
    """)
    check(result==[],"Tutti i 36 caratteri completabili con tocco impreciso: "+str(result))
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board');
    var r=P.learningPath[0];P.openLevel(r.ci,r.li);
    function point(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    var points=S.samples.slice(),id=78;
    P.startGesture(point(points[0]),id,'manual');
    P.moveGesture(point(points[Math.floor(points.length*.4)]),id);
    P.endGesture(id);var saved=S.index;
    if(saved===0||S.done||!P.startGesture(point(points[saved]),id,'manual'))return false;
    for(var i=saved+1;i<points.length&&S.down;i+=2)P.moveGesture(point(points[i]),id);
    if(S.down)P.moveGesture(point(points[points.length-1]),id);
    return S.stroke>=1;
    """),"Ripresa del tratto dopo sollevamento del dito")
    check(js("""
    var P=PregrafismoTest,S=P.state;
    var n=P.numberPath[P.numberPath.length-1];P.openLevel(n.ci,n.li);P.nextLevel();
    return S.chapter===-1&&S.deck==='scrivi'&&!document.getElementById('menu').hidden;
    """),"La fine delle cifre torna a SCRIVI senza entrare in altri giochi")
    result=js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board'),fail=[],count=0;
    function pt(p,dx,dy){var q=B.createSVGPoint();q.x=p.x+(dx||0);q.y=p.y+(dy||0);
      var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    for(var ci=0;ci<P.chapters.length;ci++){
      for(var li=0;li<P.chapters[ci].levels.length;li++){
        P.openLevel(ci,li);count++;
        for(var j=0;j<S.parts.length&&!S.done;j++){
          var points=S.samples.slice().reverse(),id=3000+j;
          if(!P.startGesture(pt(points[0],20,18),id,'manual'))break;
          for(var k=1;k<points.length&&S.down;k+=3)P.moveGesture(pt(points[k],20,18),id);
          if(S.down)P.moveGesture(pt(points[points.length-1],20,18),id);
          P.endGesture(id);
          if(S.stroke!==j+1)break;
        }
        if(!S.done)fail.push([ci,li,P.chapters[ci].levels[li][0]]);
      }
    }
    return {count:count,fail:fail};
    """)
    check(result['fail']==[], "Tutti i %d esercizi in verso inverso, con lieve imprecisione: %s"%(result['count'],result['fail']))
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;
      var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.openLevel(0,0);
    var points=S.samples.slice(),m=Math.floor(points.length/2),id=5001;
    P.startGesture(pt(points[m]),id,'manual');P.endGesture(id);
    if(S.done||S.parts[0].coveredCount!==0)return false;
    P.startGesture(pt(points[m]),id,'manual');
    for(var i=m-1;i>=0&&S.down;i--)P.moveGesture(pt(points[i]),id);
    P.endGesture(id);
    if(S.done)return false;
    P.startGesture(pt(points[m]),id,'manual');
    for(var i=m+1;i<points.length&&S.down;i++)P.moveGesture(pt(points[i]),id);
    P.endGesture(id);
    return S.done;
    """),"Partenza centrale, ripresa in verso opposto, nessun successo al solo tocco")
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;
      var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.openLevel(0,0);
    var a=S.samples[0],id=5002;
    P.startGesture(pt(a),id,'manual');
    for(var i=0;i<60;i++)P.moveGesture(pt({x:a.x+(i%2)*12,y:a.y}),id);
    P.endGesture(id);
    return !S.done&&S.parts[0].coveredCount<S.samples.length*.5;
    """),"Uno scarabocchio locale non completa il tracciato")
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board'),C=document.getElementById('ink-canvas');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.setMarine(true);P.openLevel(0,0);
    var points=S.samples.slice(),id=6009,ctx=C.getContext('2d'),original=ctx.arc,stamps=[];
    ctx.arc=function(x,y,r,b,e){if(b===0&&e===Math.PI*2)stamps.push([x,y,r]);return original.apply(this,arguments)};
    try{
      P.startGesture(pt(points[0]),id,'manual');
      for(var i=1;i<Math.floor(points.length*.7)&&S.down;i++)P.moveGesture(pt(points[i]),id);
      P.endGesture(id);
    }finally{ctx.arc=original}
    var above=0,below=0,radii={},gaps={},line=points[0].y;
    for(var i=0;i<stamps.length;i++){
      var p=stamps[i];if(Math.abs(p[1]-line)<p[2]+7)return false;
      if(p[1]<line)above++;else below++;
      radii[p[2].toFixed(2)]=true;
      if(i)gaps[(p[0]-stamps[i-1][0]).toFixed(1)]=true;
    }
    return !S.done&&stamps.length>=5&&stamps.length===P.marineStats().count&&above>0&&below>0&&Object.keys(radii).length>=3&&Object.keys(gaps).length>=3;
    """),"Bolle intere ai lati del gesto, dimensioni e intervalli vari; non coperte dall'inchiostro")
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board'),C=document.getElementById('ink-canvas');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.setMarine(true);P.openLevel(0,0);
    var points=S.samples.slice(),id=6010;
    P.startGesture(pt(points[0]),id,'manual');
    for(var i=1;i<Math.floor(points.length*.5)&&S.down;i++)P.moveGesture(pt(points[i]),id);
    P.endGesture(id);
    var a=P.marineStats(),before=C.toDataURL();
    P.redrawInk();var after=C.toDataURL();
    return a.count>0&&a.count<=160&&a.entries>0&&!a.failed&&before===after&&!S.done;
    """),"Pennello statico: bolle visibili e replay Canvas identico")
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.setMarine(false);P.openLevel(0,0);
    var points=S.samples.slice().reverse(),id=6011;
    P.startGesture(pt(points[0]),id,'manual');
    for(var i=1;i<points.length&&S.down;i++)P.moveGesture(pt(points[i]),id);
    P.endGesture(id);
    return S.done&&P.marineStats().count===0&&!P.marineStats().enabled;
    """),"Fallback semplice: ricalco inverso senza bolle")
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board'),C=document.getElementById('ink-canvas');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.setMarine(true);P.openLevel(0,0);var a=S.samples[0],id=6012;
    P.startGesture(pt(a),id,'manual');
    for(var i=0;i<1000;i++)P.moveGesture(pt({x:a.x+(i%2)*30,y:a.y}),id);
    P.endGesture(id);
    var stats=P.marineStats(),before=C.toDataURL();P.redrawInk();
    return stats.count<=160&&stats.entries>360&&!stats.failed&&!S.done&&before===C.toDataURL();
    """),"Gesto lungo: replay oltre 360 punti, budget limitato, nessun falso successo")
    check(js("""
    var P=PregrafismoTest,S=P.state;
    P.openLevel(0,0);return P.marineStats().count===0&&P.marineStats().entries===0;
    """),"Cambio scheda: registro del pennello azzerato")
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board'),C=document.getElementById('ink-canvas');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.setMarine(true);P.openLevel(0,0);
    var points=S.samples.slice(),id=6013,ctx=C.getContext('2d'),original=ctx.arc;
    ctx.arc=function(){throw new Error('simulated bubble failure')};
    try{
      P.startGesture(pt(points[0]),id,'manual');
      for(var i=1;i<points.length&&S.down;i++)P.moveGesture(pt(points[i]),id);
      P.endGesture(id);
      return S.done&&P.marineStats().failed;
    }finally{ctx.arc=original}
    """),"Errore iniettato nel pennello: la validazione resta attiva")
    result=js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board'),fail=[],count=0;
    function pt(p){var q=B.createSVGPoint();q.x=p.x+20;q.y=p.y+18;
      var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.setMarine(true);
    for(var ci=0;ci<P.chapters.length;ci++){
      for(var li=0;li<P.chapters[ci].levels.length;li++){
        P.openLevel(ci,li);count++;
        for(var j=0;j<S.parts.length&&!S.done;j++){
          var points=S.samples.slice(),id=8000+j;
          if(!P.startGesture(pt(points[0]),id,'manual'))break;
          for(var k=1;k<points.length&&S.down;k+=3)P.moveGesture(pt(points[k]),id);
          if(S.down)P.moveGesture(pt(points[points.length-1]),id);
          P.endGesture(id);
          if(S.stroke!==j+1)break;
        }
        var stats=P.marineStats();
        if(!S.done||stats.failed||stats.count>stats.limit)fail.push([ci,li,P.chapters[ci].levels[li][0]]);
      }
    }
    return {count:count,fail:fail};
    """)
    check(result['fail']==[], "Tutti i %d esercizi in verso diretto con pennello marino: %s"%(result['count'],result['fail']))
    result=js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board'),F=document.getElementById('trace-fx');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.setMarine(true);P.openLevel(0,0);
    var points=S.samples.slice(),id=9100,starts=P.fxStats().starts;
    P.startGesture(pt(points[0]),id,'manual');
    for(var i=1;i<points.length&&S.down;i++)P.moveGesture(pt(points[i]),id);
    P.endGesture(id);
    var a=P.fxStats();
    return {done:S.done,started:a.starts===starts+1,active:a.active,timer:a.timer,count:a.count,
      width:F.width,height:F.height,overlay:document.getElementById('celebrate').hidden,pointer:getComputedStyle(F).pointerEvents};
    """)
    check(result['done'] and result['started'] and result['active'] and result['timer'] and 0<result['count']<=16 and 0<result['width']<=480 and 0<result['height']<=320 and result['overlay'] and result['pointer']=='none',"Premio locale, un ciclo, budget e nessuna sovrapposizione: "+str(result))
    time.sleep(1.05)
    check(js("""
    var P=PregrafismoTest,F=document.getElementById('trace-fx'),a=P.fxStats();
    return P.state.done&&!a.active&&!a.timer&&F.width===1&&F.height===1&&F.style.display==='none'&&a.frames<=24;
    """),"Fine premio entro il budget, canvas rilasciato, scheda ancora visibile")
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    function finish(id){
      P.openLevel(0,0);var points=S.samples.slice();
      P.startGesture(pt(points[0]),id,'manual');
      for(var i=1;i<points.length&&S.down;i++)P.moveGesture(pt(points[i]),id);
      P.endGesture(id);return P.fxStats().active;
    }
    if(!finish(9101))return false;
    P.openLevel(0,0);if(P.fxStats().active||P.fxStats().timer)return false;
    if(!finish(9102))return false;
    window.dispatchEvent(new Event('resize'));if(P.fxStats().active||P.fxStats().timer)return false;
    if(!finish(9103))return false;
    P.chapterMenu();if(P.fxStats().active||P.fxStats().timer)return false;
    return document.getElementById('trace-fx').style.display==='none';
    """),"Riprova, resize e menu cancellano gli effetti senza timer orfani")
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.setMarine(false);P.openLevel(0,0);var points=S.samples.slice(),id=9104,starts=P.fxStats().starts;
    P.startGesture(pt(points[0]),id,'manual');
    for(var i=1;i<points.length&&S.down;i++)P.moveGesture(pt(points[i]),id);
    P.endGesture(id);
    return S.done&&!P.fxStats().active&&P.fxStats().starts===starts;
    """),"Modalità semplice: successo senza animazione")
    check(js("""
    var P=PregrafismoTest,S=P.state,B=document.getElementById('board'),F=document.getElementById('trace-fx');
    function pt(p){var q=B.createSVGPoint();q.x=p.x;q.y=p.y;var c=q.matrixTransform(B.getScreenCTM());return {clientX:c.x,clientY:c.y}}
    P.setMarine(true);P.openLevel(0,0);var points=S.samples.slice(),id=9105,original=F.getContext;
    F.getContext=function(){throw new Error('simulated FX failure')};
    try{
      P.startGesture(pt(points[0]),id,'manual');
      for(var i=1;i<points.length&&S.down;i++)P.moveGesture(pt(points[i]),id);
      P.endGesture(id);
      return S.done&&P.fxStats().disabled&&!P.fxStats().active&&!P.fxStats().timer&&F.width===1;
    }finally{F.getContext=original}
    """),"Guasto del Canvas premio: esercizio completato e fallback permanente per la sessione")
    # Static scenery is fitted against *all* sampled model strokes, not the current stroke.
    result=js("""
    var P=PregrafismoTest,B=document.getElementById('board'),L=document.getElementById('marine-scenery');
    var fail=[],visible=0,variants={},dense=0,count=0;
    for(var ci=0;ci<P.chapters.length;ci++)for(var li=0;li<P.chapters[ci].levels.length;li++){
      if(P.chapters[ci].id==='diego')continue;
      P.openLevel(ci,li);count++;
      variants[document.getElementById('play').getAttribute('data-seascape')]=true;
      var m=B.getScreenCTM(),pad=Math.max(32,42*Math.max(Math.abs(m.a),Math.abs(m.d)));
      var pics=L.getElementsByTagName('img'),n=0;
      for(var i=0;i<pics.length;i++){
        var c=getComputedStyle(pics[i]),r=pics[i].getBoundingClientRect();
        if(c.visibility!=='visible'||c.display==='none')continue;
        n++;visible++;
        if(c.pointerEvents!=='none'||!r.width||!r.height)fail.push([ci,li,'paint']);
        P.state.parts.forEach(function(part){part.samples.forEach(function(p){
          var x=m.a*p.x+m.c*p.y+m.e,y=m.b*p.x+m.d*p.y+m.f;
          if(x>=r.left-pad&&x<=r.right+pad&&y>=r.top-pad&&y<=r.bottom+pad)
            fail.push([ci,li,'overlap',pics[i].className]);
        })});
      }
      if(n<5)dense++;
    }
    return {count:count,fail:fail,visible:visible,dense:dense,variants:Object.keys(variants)};
    """)
    check(result['count']==132 and result['fail']==[] and result['visible']>132 and result['dense']>0 and len(result['variants'])==3,
          "Tre fondali: nessuna illustrazione nella zona del tracciato: "+str(result))
    check(js("""
    var P=PregrafismoTest,L=document.getElementById('marine-scenery');
    P.openLevel(0,0);
    var zoom=document.getElementById('zoom-readout'),meter=document.querySelector('.meter');
    if(getComputedStyle(zoom).display!=='none'||meter.getBoundingClientRect().width<80)return false;
    P.zoomBoard(.2);
    if(getComputedStyle(zoom).display==='none')return false;
    var pics=L.getElementsByTagName('img');
    for(var i=0;i<pics.length;i++)if(getComputedStyle(pics[i]).visibility==='visible')return false;
    P.zoomBoard(-.2);
    if(getComputedStyle(zoom).display!=='none')return false;
    var visible=0;for(var i=0;i<pics.length;i++)if(getComputedStyle(pics[i]).visibility==='visible')visible++;
    if(!visible)return false;
    var n=0;while(P.chapters[n].id!=='diego')n++;P.openLevel(n,0);
    for(var i=0;i<pics.length;i++)if(pics[i].style.visibility!=='')return false;
    return document.getElementById('play').classList.contains('diego-name');
    """),"Zoom libera il gesto; tornando al nome non restano illustrazioni nascoste")
    wd("POST",f"/session/{session}/window/rect",{"width":470,"height":850})
    time.sleep(.2)
    result=js("""
    var P=PregrafismoTest,L=document.getElementById('marine-scenery'),B=document.getElementById('board');
    P.openLevel(0,0);
    var m=B.getScreenCTM(),pad=Math.max(32,42*Math.max(Math.abs(m.a),Math.abs(m.d)));
    var pics=L.getElementsByTagName('img'),n=0,fail=0;
    for(var i=0;i<pics.length;i++){
      var c=getComputedStyle(pics[i]),r=pics[i].getBoundingClientRect();
      if(c.visibility!=='visible'||c.display==='none')continue;
      n++;
      P.state.parts.forEach(function(part){part.samples.forEach(function(p){
        var x=m.a*p.x+m.c*p.y+m.e,y=m.b*p.x+m.d*p.y+m.f;
        if(x>=r.left-pad&&x<=r.right+pad&&y>=r.top-pad&&y<=r.bottom+pad)fail++;
      })});
    }
    return {visible:n,fail:fail,portrait:innerHeight>innerWidth};
    """)
    check(result['visible']>0 and result['fail']==0 and result['portrait'],"Fondale in verticale: "+str(result))
    print("OK: regressioni Tizen touch superate",flush=True)
finally:
    if session:
        try:wd("DELETE",f"/session/{session}")
        except Exception:pass
    drv.terminate()
