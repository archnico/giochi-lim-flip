/* Compatibilita' con le vecchie pagine; il modulo audio canonico e' diego-audio-v2.js. */
if (!window.DiegoAudio || typeof window.DiegoAudio.speakLocal !== 'function') document.write('<script src="diego-audio-v2.js"><\/script>');
