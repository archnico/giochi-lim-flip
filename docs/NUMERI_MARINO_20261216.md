# Numeri — revisione marina 2026-12-16

Stato: release tecnica, veste grafica in attesa di approvazione didattica/visiva. Nessuna scheda stampabile prodotta.

- Base: 9133a04. Solo pagina Numeri, cache e documentazione; nessuna modifica a Conta o agli altri giochi.
- Carta opaca sabbia, avorio, blu profondo e verde laguna Wada; modello in oblò su pannello separato, conchiglia 01 approvata già presente; cerchi numerati con modalità facile a colori e normale senza colore distintivo.
- Capitoli 1–9, 0 e densità 6/9/12/16/28 invariate; quantità dei bersagli 3/5/6/8/9. Mescolamento anche allo stadio 28.
- Layout SVG calcolato sul viewport effettivo, modello a sinistra in orizzontale e sopra in verticale; nessun nuovo requisito CSS moderno. Risposta, ripetizione, premio, audio e navigazione conservati.
- Test Chromium: 36 controlli dedicati su 1920x1080, 1280x720, 960x540, 873x393, 393x873 e 360x800; minimi bersagli >=50 px, nessuna sovrapposizione o ritaglio nei viewport verificati. 30 controlli didattici (anche CSS legacy simulato), 56 navigazione.
- Non è stato eseguito un collaudo fisico Samsung Flip/Tizen o Android; emulazione geometrica e fallback CSS non equivalgono a tali dispositivi.
- Cache: 20261216-numeri-marino-v1; conchiglia nel precache.
- Anteprime: [LIM](numeri-20261216/lim.jpg), [telefono](numeri-20261216/telefono.jpg), [normale](numeri-20261216/normale.jpg).
