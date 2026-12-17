/* Diego: compatibilita' e ciclo di vita, senza dipendenze di rete. ES5. */
(function (w, d) {
  'use strict';
  var errors = [], scopes = [], offline = 'non richiesto';
  var raf = w.requestAnimationFrame || function (fn) { return w.setTimeout(function () { fn(Date.now()); }, 16); };
  w.requestAnimationFrame = raf; w.cancelAnimationFrame = w.cancelAnimationFrame || w.clearTimeout;
  if (!w.performance) w.performance = { now: function () { return Date.now(); } };
  if (w.NodeList && !w.NodeList.prototype.forEach) w.NodeList.prototype.forEach = Array.prototype.forEach;
  if (w.Element && !w.Element.prototype.replaceChildren) {
    w.Element.prototype.replaceChildren = function () {
      while (this.firstChild) this.removeChild(this.firstChild);
      for (var i = 0; i < arguments.length; i++) this.appendChild(typeof arguments[i] === 'string' ? d.createTextNode(arguments[i]) : arguments[i]);
    };
  }
  // L'audio non deve essere indispensabile per giocare.
  if (!w.DiegoAudio) w.DiegoAudio = { play: function () {}, stop: function () {}, stopSpeech: function () {}, speakLocal: function () { return false; }, playFile: function () { return false; }, setEnabled: function () {}, isEnabled: function () { return false; }, subscribe: function () {} };
  // Solo su richiesta del docente, per la scheda corrente del browser. Nessun log di tocchi o messaggi personali.
  var meterKey = 'diego-misure-v1', measuring = false, meter = {}, probes = [];
  var meterFrame = 0, inputStart = -1, firstFrame = false, lastFrame = 0, sampleUntil = 0;
  try { measuring = w.sessionStorage.getItem(meterKey + '-on') === '1'; } catch (ignore) {}
  function readMeter() {
    try { return JSON.parse(w.sessionStorage.getItem(meterKey)) || {}; } catch (ignore) { return {}; }
  }
  if (measuring) meter = readMeter();
  function sample(name, ms) {
    if (!isFinite(ms) || ms < 0 || ms > 60000) return;
    var values = meter[name] || (meter[name] = []);
    values.push(Math.round(ms));
    if (values.length > 120) values.shift();
  }
  function increment(name) { if (measuring) meter[name] = (meter[name] || 0) + 1; }
  function outcome(game, result) {
    if (measuring) increment('esito:' + game + ':' + result);
  }
  function tickMeter() {
    meterFrame = 0;
    if (d.hidden) { inputStart = -1; lastFrame = 0; return; }
    var now = w.performance.now();
    if (inputStart >= 0) {
      if (firstFrame) { sample('input', now - inputStart); inputStart = -1; }
      else firstFrame = true;
    }
    if (lastFrame) sample('frame', now - lastFrame);
    lastFrame = now;
    if (now < sampleUntil || inputStart >= 0) meterFrame = raf(tickMeter);
    else lastFrame = 0;
  }
  function markInput(event) {
    var now = w.performance.now();
    if (inputStart < 0) {
      var time = Number(event.timeStamp);
      inputStart = time > 0 && time <= now && now - time < 1000 ? time : now;
      firstFrame = false;
    }
    sampleUntil = now + 450;
    if (!meterFrame) meterFrame = raf(tickMeter);
  }
  function loadSample() {
    if (!measuring) return;
    var timing = w.performance.timing;
    if (timing && timing.loadEventEnd) sample('load', timing.loadEventEnd - timing.navigationStart);
  }
  function activity() {
    var result = { timers: scopes.reduce(function (n, scope) { return n + scope.pending(); }, 0), animations: 0 };
    probes.forEach(function (probe) {
      var active = probe();
      result.timers += active.timers || 0;
      result.animations += active.animations || 0;
    });
    return result;
  }
  function report() { return { enabled: measuring, measures: meter, active: activity() }; }
  function setMeasurement(enabled, clear) {
    measuring = !!enabled;
    if (clear) meter = {};
    try {
      if (measuring) w.sessionStorage.setItem(meterKey + '-on', '1');
      else w.sessionStorage.removeItem(meterKey + '-on');
      w.sessionStorage.setItem(meterKey, JSON.stringify(meter));
    } catch (ignore) {}
    ['pointerdown', 'touchstart', 'click'].forEach(function (name) {
      d.removeEventListener(name, markInput, true);
      if (measuring) d.addEventListener(name, markInput, { capture: true, passive: true });
    });
    if (!measuring && meterFrame) { w.cancelAnimationFrame(meterFrame); meterFrame = 0; inputStart = -1; lastFrame = 0; }
  }
  function storeMeasurement() {
    if (!measuring) return;
    var active = activity();
    meter['timers'] = active.timers; meter['animations'] = active.animations;
    try { w.sessionStorage.setItem(meterKey, JSON.stringify(meter)); } catch (ignore) {}
  }
  if (measuring) setMeasurement(true);
  w.addEventListener('load', function () { if (measuring) w.setTimeout(loadSample, 0); });
  w.addEventListener('pagehide', storeMeasurement);
  function stage(successes, thresholds) {
    var index = 0;
    while (index < thresholds.length && successes >= thresholds[index]) index++;
    return index;
  }
  function record(kind, value) {
    if (kind === 'javascript' || kind === 'promise' || kind === 'audio') increment('error:' + kind);
    errors.push({ kind: kind, message: String(value || '').slice(0, 160) });
    if (errors.length > 20) errors.shift();
  }
  function createScope() {
    var timers = [], generation = 0;
    var scope = {
      later: function (fn, ms) {
        var token = generation, id = w.setTimeout(function () {
          var i = timers.indexOf(id); if (i >= 0) timers.splice(i, 1);
          if (token === generation) fn();
        }, ms);
        timers.push(id); return id;
      },
      reset: function () { generation++; timers.forEach(w.clearTimeout); timers = []; },
      pending: function () { return timers.length; }
    };
    scopes.push(scope); return scope;
  }
  function fullscreen() {
    var el = d.documentElement, exit = d.exitFullscreen || d.webkitExitFullscreen || d.msExitFullscreen;
    var enter = el.requestFullscreen || el.webkitRequestFullscreen || el.msRequestFullscreen;
    try {
      var result = (d.fullscreenElement || d.webkitFullscreenElement || d.msFullscreenElement) ? exit && exit.call(d) : enter && enter.call(el);
      if (result && result.catch) result.catch(function () { record('fullscreen', 'Richiesta rifiutata dal browser'); });
      return !!enter;
    } catch (e) { record('fullscreen', e.name); return false; }
  }
  // Un solo flusso per gesto. Tizen 5 puo' esporre PointerEvent e consegnare il dito come
  // TouchEvent: appena arriva, il TouchEvent prende il comando (come nel pregrafismo).
  function press(el, handlers) {
    var active = null, source = null, lastTouch = 0, listeners = [];
    function on(target, name, fn, options) { target.addEventListener(name, fn, options || false); listeners.push([target, name, fn, options || false]); }
    function end(e) {
      if (e && e.changedTouches && source !== 'touch') return;
      if (active === null || (source === 'touch' && e && e.pointerId !== undefined)) return;
      if (e && e.pointerId !== undefined && e.pointerId !== active) return;
      if (e && e.changedTouches) {
        var found = false;
        for (var i = 0; i < e.changedTouches.length; i++) if (e.changedTouches[i].identifier === active) found = true;
        if (!found) return;
      }
      active = source = null; if (handlers.end) handlers.end(e);
    }
    function start(e) {
      if (active !== null || (e.button !== undefined && e.button !== 0)) return;
      if ((e.type === 'mousedown' || e.pointerType === 'mouse') && Date.now() - lastTouch < 750) return;
      if (e.isPrimary === false) return;
      var touch = e.changedTouches && e.changedTouches[0];
      if (touch) lastTouch = Date.now();
      active = touch ? touch.identifier : (e.pointerId !== undefined ? e.pointerId : 'mouse');
      source = touch ? 'touch' : 'pointer';
      if (e.cancelable) e.preventDefault();
      try { if (el.setPointerCapture && e.pointerId !== undefined) el.setPointerCapture(e.pointerId); } catch (ignore) {}
      if (handlers.start) handlers.start(touch || e);
    }
    function takeOver(e) {
      var touch = e.changedTouches && e.changedTouches[0];
      if (!touch) return;
      if (active === null) { start(e); return; }
      if (source === 'pointer' && (!e.touches || e.touches.length === 1)) {
        if (e.cancelable) e.preventDefault();
        active = touch.identifier; source = 'touch'; lastTouch = Date.now();
      }
    }
    function move(e) {
      if (active === null || (source === 'touch' && e.pointerId !== undefined)) return;
      if (e.pointerId !== undefined && e.pointerId !== active) return;
      var touch = null;
      if (e.changedTouches) {
        for (var i = 0; i < e.changedTouches.length; i++) if (e.changedTouches[i].identifier === active) touch = e.changedTouches[i];
        if (!touch) return; lastTouch = Date.now();
      }
      if (e.cancelable) e.preventDefault();
      if (handlers.move) handlers.move(touch || e);
    }
    if (w.PointerEvent) {
      on(el, 'pointerdown', start); on(w, 'pointermove', move);
      on(w, 'pointerup', end); on(w, 'pointercancel', end); on(el, 'lostpointercapture', end);
      on(el, 'touchstart', takeOver, { passive: false }); on(w, 'touchmove', move, { passive: false });
      on(w, 'touchend', end); on(w, 'touchcancel', end);
    } else {
      on(el, 'touchstart', start, { passive: false }); on(w, 'touchmove', move, { passive: false });
      on(w, 'touchend', end); on(w, 'touchcancel', end);
      on(el, 'mousedown', start); on(w, 'mousemove', move); on(w, 'mouseup', end);
    }
    on(w, 'blur', function () { end(); }); on(w, 'pagehide', function () { end(); });
    on(d, 'visibilitychange', function () { if (d.hidden) end(); });
    return { cancel: function () { end(); }, destroy: function () { end(); listeners.forEach(function (v) { v[0].removeEventListener(v[1], v[2], v[3]); }); } };
  }
  // Tizen 5 (Chromium 63) ignora `gap` nei contenitori flex: lo si rileva una volta
  // sola e i margini equivalenti stanno nei CSS, sotto .diego-noflexgap.
  var flexGap = true;
  function detectFlexGap() {
    var test = d.createElement('div');
    test.style.cssText = 'position:absolute;visibility:hidden;display:flex;flex-direction:column;row-gap:1px;';
    test.appendChild(d.createElement('div')); test.appendChild(d.createElement('div'));
    test.children[0].style.height = '1px'; test.children[1].style.height = '1px';
    var host = d.body || d.documentElement; host.appendChild(test); flexGap = test.scrollHeight === 3; host.removeChild(test);
    if (!flexGap) d.documentElement.classList.add('diego-noflexgap');
  }
  function failedImage(e) {
    var img = e.target;
    if (!img || !img.parentNode || img.tagName !== 'IMG' || img._diegoFallback) return;
    record('immagine', img.alt || 'Risorsa locale');
    if (typeof img.onerror === 'function') return; // il gioco ha già un ripiego specifico
    img._diegoFallback = true;
    var fallback = d.createElement('span'); fallback.className = 'diego-image-fallback';
    fallback.textContent = img.alt || 'Immagine non disponibile';
    var retry = d.createElement('button'); retry.type = 'button'; retry.className = 'diego-retry'; retry.textContent = 'RIPROVA IMMAGINE';
    var parent = img.parentNode, insideButton = false;
    for (var p = parent; p && p !== d.body; p = p.parentNode) if (p.tagName === 'BUTTON' || p.tagName === 'A') insideButton = true;
    if (!insideButton) {
      retry.onclick = function () { var src = img.getAttribute('src'); img._diegoFallback = false; parent.removeChild(fallback); img.style.display = ''; img.src = src; };
      fallback.appendChild(retry);
    }
    img.style.display = 'none'; parent.appendChild(fallback);
  }
  w.addEventListener('error', function (e) { if (e.target && e.target.tagName === 'IMG') failedImage(e); else if (e.message) record('javascript', e.message); }, true);
  w.addEventListener('unhandledrejection', function (e) { record('promise', e.reason && (e.reason.name || e.reason.message) || 'Operazione non disponibile'); });
  // Il contorno di fuoco serve a chi usa la tastiera, non resta dopo un tocco.
  d.addEventListener('keydown', function (e) { if (e.key === 'Tab') d.documentElement.classList.add('diego-tastiera'); });
  w.addEventListener('pagehide', function () { scopes.forEach(function (s) { s.reset(); }); });
  // Il ripristino della bfcache non deve lasciare livelli bloccati da timer annullati.
  w.addEventListener('pageshow', function (e) { if (e.persisted) w.location.reload(); });
  detectFlexGap(); // subito, nell'intestazione: la pagina nasce gia' con i margini giusti
  if (d.documentElement.getAttribute('data-diego-edition') === 'flip') {
    w.addEventListener('load', function () {
      if (!('serviceWorker' in navigator) || !w.isSecureContext) { offline = 'contesto non supportato'; return; }
      offline = 'preparazione';
      navigator.serviceWorker.register('./sw.js', { updateViaCache: 'none' }).then(function (reg) {
        if (reg.update) reg.update().catch(function () {});
        offline = reg.active ? 'disponibile' : 'installazione';
        navigator.serviceWorker.ready.then(function () { offline = 'disponibile'; });
      }).catch(function (e) { offline = 'non disponibile'; record('offline', e.name); });
    });
  }
  w.DiegoRuntime = { createScope: createScope, fullscreen: fullscreen, press: press, record: record, stage: stage,
    outcome: outcome, measurement: report, setMeasurement: setMeasurement,
    observeActivity: function (probe) { probes.push(probe); },
    diagnostics: function () { return { pointer: !!w.PointerEvent, flexGap: flexGap, offline: offline, errors: errors.slice(), pendingTimers: scopes.reduce(function (n, s) { return n + s.pending(); }, 0) }; } };
})(window, document);
