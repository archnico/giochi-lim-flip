# Diego — sito web principale

Giochi educativi tattili che funzionano direttamente nel browser:
telefono, tablet, computer o lavagna interattiva.

**Indirizzo facile:** https://archnico.github.io/g/
**Indirizzo effettivo del sito:** https://archnico.github.io/giochi-lim-flip/

Il sito è interamente statico e senza account, pubblicità, tracker o
servizi di terzi a runtime. Fotografie, grafica e suoni sono locali.

- Android: aprire con Chrome, poi dal menu scegliere «Aggiungi a schermata Home»
  o «Installa app» se disponibile.
- iPhone/iPad: aprire con Safari, Condividi → «Aggiungi alla schermata Home».
- PC/tablet/LIM: aprire l'indirizzo nel browser e salvarlo nei preferiti.
- Offline: aprire una volta con Internet e visitare `offline-check.html`.
  Servono Service Worker, CacheStorage e spazio conservato dal browser;
  l'offline non è garantito su tutte le lavagne né dopo cancellazione dati.
- Aggiornamenti: riconnettersi a Internet e riaprire il sito.

Il sito è **pubblico** pur chiedendo la non indicizzazione; non è protetto
da password. La release non include dati personali o file di lavoro.

Licenza codice: MIT (LICENSE). Crediti per foto e illustrazioni:
FOTOGRAFIE-E-LICENZE.md, FOTO-ASSOCIAZIONI-E-LICENZE.md,
ILLUSTRAZIONI-E-LICENZE.md, AUDIO-E-LICENZE.md e crediti-foto.html.


## Regola grafica canonica: scenari marini
Dal 16 dicembre 2026, quando una superficie di esercizio ha ampio sfondo
inutilizzato, arricchirla con uno scenario marino coerente con il capitolo Diego.
Non creare spazio decorativo a scapito dei bersagli, dei pulsanti o del tracciato.
- Centro operativo chiaro, figure ai margini, sfondi a basso contrasto; evitare
  sovrapposizioni e falsi bersagli. Nessun nuovo animale senza approvazione.
- In Conta, Unisci e altri esercizi quantitativi: niente pesci, bolle, conchiglie
  o altri oggetti aggiuntivi che possano essere contati come risposte. Solo
  superficie d'acqua, luce e forme ampie del fondale.
- Scene statiche, asset locali canonici, nessuna animazione decorativa, niente
  input intercettati; fallback colore uniforme e compatibilita' Tizen.
- Preservare geometria touch, dimensioni dei controlli, audio e progressione.
  Evitare fondali nelle griglie dense e nei giochi sensoriali gia' illustrati.
- Preset condivisi in `diego-tema-carta-v2.css`: baia (`diego-sea-cove`),
  laguna (`diego-sea-lagoon`), acqua calma (`diego-sea-calm`).
  Prima applicazione: Segni/Lettere e numeri, Parole, Numeri, Unisci, Conta.
  Il capitolo Diego mantiene il fondale approvato. Scacchi e griglie dense
  rimangono invariati finche' non si individua spazio effettivamente libero.
- Verificare sempre resa su telefono (verticale e orizzontale) e Samsung Flip;
  ridurre la decorazione prima di ridurre il bersaglio didattico.
