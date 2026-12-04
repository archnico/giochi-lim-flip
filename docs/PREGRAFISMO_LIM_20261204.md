# Pregrafismo LIM — 4 dicembre 2026
- SCRIVI: raccolta autonoma con 26 lettere in stampato maiuscolo e 10 cifre; le cifre da 1 a 5 sono le prime. Freccia = partenza, cerchio = arrivo; colori #0093A5 e #B4CDC2 invariati. Avanzamento confinato alla raccolta di lettere o cifre, ritorno a SCRIVI alla fine.
- I 96 percorsi motori restano autonomi e conservano gli identificativi dei progressi.
- Motore: coordinate affine memorizzate, tracciato Canvas immediato, checkpoint in finestra limitata (distanze quadratiche), interpolazione limitata, tolleranza più ampia in modalità assistita, progresso DOM limitato e nessun cursore SVG aggiornato sul gesto.
- Audio: per il solo pregrafismo, unico elemento audio riutilizzato, niente sovrapposizione di riproduzioni, pausa/mute e recupero dopo errori. Nessun WebAudio nel motore.
- Test: `python tests/pregrafismo-lim-20261204.py` (Firefox/geckodriver: eventi misti touch, dati, 36 caratteri con offset, ripresa, navigazione); `node tests/pregrafismo-audio-20261204.cjs` (riproduttore simulato).
- Collaudo fisico da effettuare su Samsung Flip: gesture veloci e lente, più sollevamenti, serie lunga con suoni attivi; verificare assenza di stalli audio e fluidità reale. I test automatizzati non rispondono per Tizen reale.
