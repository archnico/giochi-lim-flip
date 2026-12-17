#!/usr/bin/env python3
"""Regression: geometry and gradual difficulty on LIM; not real Tizen."""
from pathlib import Path
src=(Path(__file__).parent/'lim-layout-20261215.py').read_text()
exec(src[:src.index('try:\n    for _ in range(50)')])
def viewport(w,h):
 cmd('POST','/goog/cdp/execute',{'cmd':'Emulation.setDeviceMetricsOverride','params':{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False}})
def layout(game):
 return js("""var nodes=Array.from(document.querySelectorAll('.lesson-wide .match-photo,.lesson-wide .match-word,.lesson-wide .sameexample,.lesson-wide .sameanswers .answer,.lesson-wide #nextBtn'));return nodes.map(e=>{var b=e.getBoundingClientRect(),hit=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);return {n:e.className,w:b.width,h:b.height,x:b.x,y:b.y,b:b.bottom,r:b.right,hit:!!hit&&(hit===e||e.contains(hit)),img:Array.from(e.querySelectorAll('img')).every(i=>i.complete&&i.naturalWidth>0)}})""")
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
   elif f.suffix=='.html':(old/f.name).write_text(re.sub(r'<style([^>]*)>(.*?)</style>',lambda m:'<style'+m[1]+'>'+legacy_css(m[2])+'</style>',f.read_text(),flags=re.S))
   elif f.suffix in ('.js','.webmanifest') or f.name=='assets':(old/f.name).symlink_to(f)
  for base in (root,old):
   for w,h in [(1920,1080),(1280,720),(960,540)]:
    viewport(w,h);visit(base/'index.html')
    for game in ['match','same']:
     js("start("+json.dumps(game)+")");time.sleep(.2);r=layout(game)
     check(len(r)==(4 if game=='match' else 5),str(r))
     check(all(x['w']>=60 and x['h']>=60 and x['x']>=-1 and x['y']>=-1 and x['b']<=h+1 and x['r']<=w+1 and x['hit'] and x['img'] for x in r),str((w,h,game,r)))
     for i,a in enumerate(r):
      for b in r[i+1:]:check(a['r']<=b['x']+1 or b['r']<=a['x']+1 or a['b']<=b['y']+1 or b['b']<=a['y']+1,str((a,b)))
     print('PASS',base==root,w,h,game,[(x['n'],round(x['w']),round(x['h'])) for x in r],flush=True)
    js("start('colori');coloriSolved=3;renderColori()")
    check(js("return document.querySelectorAll('.colori-choice .colori-dot').length===6"),'colori transition')
    visit(base/'conta-flip-v4.html')
    for i in range(12):
     r=js("""var n=+document.querySelector('#art').dataset.n,b=[...document.querySelectorAll('.number')];return {n:n,options:b.map(e=>+e.textContent),h:b[0].getBoundingClientRect().height}""")
     cap=3 if i<4 else 5 if i<10 else 8
     check(2<=r['n']<=cap and len(set(r['options']))==3 and min(r['options'])>=2 and r['n'] in r['options'] and r['h']>=h*.27,str(r))
     js("document.querySelector('.number[data-n=\"'+document.querySelector('#art').dataset.n+'\"]').click();document.getElementById('next').click()")
    print('PASS',base==root,w,h,'count progression 12 correct',flush=True)
    visit(base/'trova-il-numero.html')
    for stage,size in enumerate([6,9,12,16,28]):
     js('completedSheets='+str(stage*2)+';draw()')
     r=js("""var a=[...document.querySelectorAll('.number')];return {n:a.length,total:total,correct:a.filter(e=>+e.dataset.number===target).length,w:a[0].getBoundingClientRect().width,hit:a.every(e=>{var r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return hit&&e.contains(hit)})}""")
     check(r['n']==size and r['total']==r['correct'] and r['hit'],str(r))
     if stage==0:check(r['w']>=h*.15,str(r))
    print('PASS',base==root,w,h,'number 5 stages',flush=True)
    visit(base/'parole.html');time.sleep(.2)
    check(js("return getComputedStyle(document.getElementById('prev')).display==='none'"),'word teacher collapsed')
    js("document.getElementById('wordTools').click()")
    check(js("return getComputedStyle(document.getElementById('prev')).display!=='none'"),'word teacher expanded')
    print('PASS',base==root,w,h,'word controls',flush=True)
finally:
 if session:
  try:cmd('DELETE','')
  except Exception:pass
 driver.terminate()
