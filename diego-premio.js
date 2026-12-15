/* Diego · premio tattile marino. ES5, DOM leggero, nessuna risorsa esterna. */
(function (w, d) {
  'use strict';
  // Solo soggetti approvati individualmente: niente prototipi nel premio.
  var assets = [
    ['menu-canonico-v2/acqua.png', 'Sottomarino'],
    ['menu-canonico-v2/colori.png', 'Squalo'],
    ['menu-canonico-v2/same.png', 'Pesce'],
    ['menu-canonico-v2/odd.png', 'Chitarra'],
    ['menu-canonico-v2/unisci.png', 'Polpo'],
    ['menu-canonico-v2/numeri.png', 'Stella'],
    ['menu-canonico-v2/habitat1.png', 'Delfino'],
    ['menu-canonico-v2/count.png', 'Paguro'],
    ['menu-canonico-v2/pregrafismo.png', 'Conchiglia'],
    ['menu-canonico-v2/match.png', 'Salvagente'],
    ['menu-canonico-v2/gabbiano-01.png', 'Gabbiano'],
    ['menu-canonico-v2/balena-01.png', 'Balena'],
    ['menu-canonico-v2/pesce-luna-01.png', 'Pesce luna']
  ];
  var round = 0, activeHost = null;
  function fit(host, surface) {
    var W = d.documentElement.clientWidth || w.innerWidth, H = d.documentElement.clientHeight || w.innerHeight;
    var gap = 12, pad = 24, size = Math.max(32, Math.floor(Math.min(205, (W - 2*pad - 2*gap - 24)/3, (H - 100)*.53)));
    var width = 3*size + 2*gap + 2*pad, height = size + 72;
    var frame = surface.parentNode === host ? host : surface;
    frame.style.cssText = 'position:fixed;left:'+Math.round((W-width)/2)+'px;top:'+Math.round((H-height)/2)+'px;right:auto;bottom:auto;transform:none;-webkit-transform:none;width:'+width+'px;height:'+height+'px;max-width:none;max-height:none;min-width:0;margin:0;padding:0;box-sizing:border-box;z-index:38;overflow:visible;';
    if (frame === host) {
      surface.style.width = width+'px'; surface.style.height = height+'px';
    }
    var buttons = surface.querySelectorAll('button');
    for (var i=0;i<buttons.length;i++) {
      var b=buttons[i];
      b.style.cssText = 'position:absolute;box-sizing:border-box;left:'+(pad+i*(size+gap))+'px;top:44px;width:'+size+'px;height:'+size+'px;min-width:0;max-width:none;min-height:0;max-height:none;margin:0;';
    }
  }
  function stop(host) {
    if (!host) return;
    if (host._diegoPremioTimer) w.clearTimeout(host._diegoPremioTimer);
    host._diegoPremioTimer = 0;
    host._diegoPremioActive = false;
    var child = host._diegoPremioSurface;
    if (host._diegoPremioResize) w.removeEventListener('resize', host._diegoPremioResize);
    host._diegoPremioResize = null; host._diegoPremioSurface = null;
    if (activeHost === host) activeHost = null;
    if (child && child.parentNode) child.parentNode.removeChild(child);
    host.classList.remove('diego-premio-attivo');
  }
  function show(host, done) {
    if (!host || typeof done !== 'function') return;
    if (activeHost && activeHost !== host) stop(activeHost);
    stop(host); activeHost = host;
    var id = ++round, started = Date.now(), lastSound = 0;
    host._diegoPremioActive = true;
    host.classList.add('diego-premio-attivo');
    var surface = d.createElement('div');
    surface.className = 'diego-premio-play';
    surface.setAttribute('role', 'group');
    surface.setAttribute('aria-label', 'Tocca gli animali e gli oggetti del mare');
    var bubbles = d.createElement('span');
    bubbles.className = 'diego-premio-bolle';
    bubbles.setAttribute('aria-hidden', 'true');
    bubbles.textContent = '○  ○  ○';
    surface.appendChild(bubbles);
    function advance() {
      if (!host._diegoPremioActive || host._diegoPremioId !== id) return;
      stop(host);
      done();
    }
    function schedule(delay) {
      if (host._diegoPremioTimer) w.clearTimeout(host._diegoPremioTimer);
      host._diegoPremioTimer = w.setTimeout(advance, delay);
    }
    function tap(btn) {
      if (!host._diegoPremioActive || host._diegoPremioId !== id) return;
      btn.classList.remove('diego-premio-salta');
      /* Ripetere la stessa animazione a ogni tocco, anche rapido. */
      void btn.offsetWidth;
      btn.classList.add('diego-premio-salta');
      bubbles.classList.remove('diego-premio-bolle-on');
      void bubbles.offsetWidth;
      bubbles.classList.add('diego-premio-bolle-on');
      var now = Date.now();
      if (now - lastSound > 250 && w.DiegoAudio && w.DiegoAudio.isEnabled()) {
        w.DiegoAudio.play('stella'); lastSound = now;
      }
      /* Se sta giocando, non portargli via il premio all'improvviso. */
      var available = Math.max(0, 15000 - (now - started));
      schedule(Math.min(2000, available));
    }
    for (var i = 0; i < 3; i++) {
      var item = assets[(round + i * 2) % assets.length];
      var btn = d.createElement('button'), img = d.createElement('img');
      btn.type = 'button';
      btn.className = 'diego-premio-oggetto';
      btn.setAttribute('aria-label', 'Gioca: ' + item[1]);
      img.src = 'assets/diegoland/' + item[0];
      img.alt = '';
      img.draggable = false;
      btn.appendChild(img);
      (function (b) { b.addEventListener('click', function () { tap(b); }); })(btn);
      surface.appendChild(btn);
    }
    host._diegoPremioId = id;
    host._diegoPremioSurface = surface;
    if (host.parentNode === d.body && host.classList.contains('diego-flusso-premio')) {
      host.appendChild(surface);
    } else {
      surface.classList.add('diego-premio-portal');
      d.body.appendChild(surface);
    }
    host._diegoPremioResize = function () { fit(host, surface); };
    host._diegoPremioResize();
    w.addEventListener('resize', host._diegoPremioResize);
    schedule(3100);
  }
  w.addEventListener('pagehide', function () { if (activeHost) stop(activeHost); });
  w.DiegoPremio = { show: show, stop: stop };
})(window, document);
