/* Rinforzi locali: nessun errore audio puo' interrompere un gioco. ES5. */
(function (w, d) {
  'use strict';
  var names = { bravo: 'bravo.wav', fantastico: 'fantastico.wav', stella: 'stella.wav', bolle: 'bolle.wav', successo: 'successo.wav' };
  var player=null, lastPlay=0, busy=false, voiceToken=0;
  var enabled = true, button = null, listeners = [], sequence = 0;
  try { enabled = w.localStorage.getItem('diego-audio-enabled') !== 'false'; } catch (ignore) {}
  function report(e) { if (w.DiegoRuntime) w.DiegoRuntime.record('audio', e && e.name || 'Risorsa non disponibile'); }
  function reset(a) { try { a.pause(); } catch (ignore) {} try { a.currentTime = 0; } catch (ignore) {} }
  function stop() { stopSpeech(); sequence++; busy=false; if(player){player._diegoDone=null;player._diegoError=null;reset(player);} }
  function release(a) { if(player!==a)return; stop(); player=null; try {a.removeAttribute('src');a.load();}catch(ignore){} }
  function updateButton() {
    if (!button) return;
    button.textContent = enabled ? 'SUONI' : 'MUTO';
    button.setAttribute('aria-pressed', String(enabled));
    button.setAttribute('aria-label', enabled ? 'Disattiva suoni' : 'Attiva suoni');
  }
  function setEnabled(value) {
    enabled = !!value;
    try { w.localStorage.setItem('diego-audio-enabled', String(enabled)); } catch (ignore) {}
    if (!enabled) stop();
    updateButton(); listeners.slice().forEach(function (fn) { try { fn(enabled); } catch (e) { report(e); } });
  }
  // Il suono di fine esercizio non va perso se il bambino tocca in fretta:
  // ha la precedenza sul rinforzo breve ancora in corso.
  var finale = { fantastico: true, successo: true };
  function play(name) {
    if (!names[name]) return false;
    var url='assets/suoni/'+names[name];
    return playFile(url, finale[name] && !(player && !player.paused && player._diegoName===url) ? {interrupt:true} : undefined);
  }
  function playFile(url, options) {
    options=options||{};
    if (!enabled || d.hidden || !url) return false;
    var now=Date.now();
    // Never cut a positive cue short to play another one. A stuck decoder
    // is reset after a bounded interval, rather than blocking future cues.
    if(options.interrupt)stop();
    else if(now-lastPlay<900)return false;
    if(player && (busy || (!player.paused&&!player.ended)) && !player.ended) {
      if(player.loop||now-lastPlay<5000)return false;
      release(player);
    }
    try {
      if(!player){
        player=new w.Audio();player.preload='none';player.volume=.8;
        var current=player;
        player.addEventListener('ended',function(){if(player===current){busy=false;var cb=current._diegoDone;current._diegoDone=null;current._diegoError=null;if(cb)cb();}});
        player.addEventListener('error',function(){if(player===current){var cb=current._diegoError;report({name:'Audio locale'});release(current);if(cb)cb();}});
      }
      var a=player, token=++sequence;
      lastPlay=now;busy=true;a.loop=!!options.loop;a.volume=typeof options.volume==='number'?options.volume:.8;a._diegoDone=options.done;a._diegoError=options.error;
      if(a._diegoName!==url){a.src=url;a._diegoName=url;}else{try{a.currentTime=0;}catch(ignore){}}
      var pending=a.play();
      if(pending&&pending.catch)pending.catch(function(e){if(token===sequence&&a===player){if(!e||e.name!=='AbortError')report(e);var cb=a._diegoError;release(a);if(cb)cb();}});
      return true;
    } catch (e) { report(e);if(player)release(player);return false; }
  }
  function stopSpeech() {
    voiceToken++;
    try { if (w.speechSynthesis) w.speechSynthesis.cancel(); } catch (ignore) {}
  }
  function speakLocal(text, options) {
    if (!enabled || d.hidden || !w.speechSynthesis || !w.SpeechSynthesisUtterance) return false;
    options=options||{};
    try {
      var voice=w.speechSynthesis.getVoices().filter(function (item) {
        return item.localService===true && /^it(?:-|$)/i.test(item.lang);
      })[0];
      if (!voice) return false;
      stopSpeech();
      var token=voiceToken, utterance=new w.SpeechSynthesisUtterance(text);
      utterance.voice=voice; utterance.lang=voice.lang;
      utterance.rate=options.rate||.85; utterance.volume=options.volume||.9;
      utterance.onend=function () { if (token===voiceToken && options.done) options.done(); };
      utterance.onerror=function () {
        if (token!==voiceToken) return;
        report({name:'Sintesi locale'}); if (options.done) options.done();
      };
      w.speechSynthesis.speak(utterance);
      return true;
    } catch (e) { report(e); return false; }
  }
  function init() {
    if (d.documentElement.getAttribute('data-diego-audio-no-toggle')==='true' || d.getElementById('diego-audio-toggle') || d.getElementById('sound')) return;
    button = d.createElement('button'); button.type = 'button'; button.id = 'diego-audio-toggle';
    button.style.cssText = 'font:700 18px Arial,sans-serif;min-width:92px;min-height:48px;padding:8px 12px;background:#23596C;color:#FFF9EC;border:3px solid #B4CDC2;border-radius:14px;cursor:pointer;touch-action:manipulation;z-index:50;';
    var toolbar = d.querySelector('.toolbar') || d.querySelector('header .nav') || d.querySelector('header') || d.querySelector('.top-actions') || d.querySelector('.page > .top');
    if (toolbar) toolbar.appendChild(button);
    else { button.className = 'diego-standalone-audio'; d.body.appendChild(button); }
    button.onclick = function () { setEnabled(!enabled); if (enabled) play('bravo'); };
    updateButton();
  }
  w.DiegoAudio = { play: play, speakLocal: speakLocal, stopSpeech: stopSpeech, playFile: playFile, stopFile: function(url){if(player&&player._diegoName===url)stop();}, stop: stop, setEnabled: setEnabled, isEnabled: function () { return enabled; },
    subscribe: function (fn) { listeners.push(fn); fn(enabled); return function () { var i = listeners.indexOf(fn); if (i >= 0) listeners.splice(i, 1); }; } };
  w.addEventListener('storage', function (e) { if (e.key === 'diego-audio-enabled') setEnabled(e.newValue !== 'false'); });
  w.addEventListener('pagehide', stop);
  d.addEventListener('visibilitychange', function () { if (d.hidden) stop(); });
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', init); else init();
})(window, document);
