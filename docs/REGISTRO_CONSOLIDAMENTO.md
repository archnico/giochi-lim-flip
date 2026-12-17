# Diego — consolidamento e fitness, 17 dicembre 2026

## Riferimenti e perimetro

- **Baseline pubblicata:** `efe522f52ed88140d474be1a36be24dd7f30bec3`. Comprende il ricalco libero/Canvas, il bestiario comune e Scacchi con sei pezzi. Il commit `3e689a5` aveva 47 posizioni; `9c3048c` riduce poi l’introduzione, lasciandone **35**. Il consolidamento usa queste 35 e la loro sequenza.
- **Sorgente web e pubblicazione:** repository `archnico/giochi-lim-flip`, checkout `LIM-Giochi-Flip/deploy/github-pages-repo`. Le altre copie Flip, l’archivio Tizen e `LIM-Giochi/web-releases/` sono istantanee o progetti storici. Il PC usa il sito in locale e può verificare sia i manifest ad array preesistenti sia il nuovo manifest con SHA‑256.
- **Prima ricognizione:** il checkout locale su n1 era fermo a `9278f86`, pulito; il ramo `preserve-unpublished-20261114` conserva tre commit divergenti. Su n0 il consolidamento non pubblicato era basato su `92b599a`. È stato confrontato con la release: si recuperano laboratorio e correzioni ancora applicabili, respingendo i ripristini del vecchio Conta, delle posizioni di Scacchi o delle regole di ricalco superate. Le copie di origine e i rami storici restano disponibili.
- **Grafica e stampa:** `Materiali/Immagini/Canoniche/` è l’archivio grafico; il sito distribuisce derivati. Verificati i quattro originali del 16 dicembre contro `provenienza.json`, senza mutarli. `Quaderno/` conserva gli A4 e le versioni B/N approvate. Il pesce palla risulta approvato ma l’originale non è presente nell’archivio canonico consultato: è in `pending`, fuori da menu, premi e giochi.

## Confronto quantitativo

Per ripetere l’inventario: `git archive efe522f | tar -x -C DIR` (con `DIR` già esistente), poi `node scripts/misura-risorse.cjs DIR` per il prima e `node scripts/misura-risorse.cjs` per il dopo. Per il browser usare i comandi del [laboratorio](../tests/lab/README.md).

| Misura | Baseline | Candidata |
|---|---:|---:|
| File nel repository | 771 | 740 |
| File in `assets/` | 645 | 599 |
| Copie grafiche byte per byte | 48 · 2.363.911 B | 2 · 575 B |
| Risorse nel manifest offline | 673 | 241 |
| Risorse precaricate | 302 | 241 |
| Byte del primo pacchetto (su disco, senza gzip HTTP) | 6.723.974 | 8.729.099 |
| Impaginazioni Flip con difetti, sulle stesse 96 combinazioni | 42 (138 difetti) | 0 |
| Richieste immagine entrando in Acqua, prima di toccare | 17 | 5 |
| Nodi aggiunti in 120 aggiornamenti Scacchi | 7.680 | 122 |
| Mediana per 120 aggiornamenti Scacchi, CPU 3× rallentata | 2.476 ms | 114 ms |
| Pregrafismo, p95 intervalli frame (3 misure, sistema quieto) | 16,7 ms | 16,7 ms |
| Pregrafismo, p95 tocco → frame (3 misure, sistema quieto) | 27,5 ms | 18,7 ms |

Le misure sono su Chromium 63 desktop in un singolo ambiente di prova. Il benchmark Scacchi forza ridisegni consecutivi: quantifica il lavoro del codice, senza implicare una riduzione analoga nel tempo percepito dal bambino. Il tempo di caricamento varia tra misure. Il ricalco conserva l’inchiostro Canvas immediato e la stessa matematica; Le prime prove avevano mostrato un p95 del proxy più alto; le tre misure successive a sistema quieto riportate in tabella non hanno confermato il peggioramento, con p95 da 27,5 a 18,7 ms. È un risultato sintetico da confermare sulla Flip fisica prima di dichiarare un guadagno tattile. L’aumento del primo pacchetto copre fotografie e altri materiali necessari anche a lezioni mai aperte online. Dopo l’installazione la prova di aggiornamento riscarica due soli file per una modifica a due file, anche dopo un’interruzione.

Prove aggiuntive: 64 combinazioni a 3840×2160 senza difetti geometrici bloccanti su entrambi i motori; 1.500 schede per attività in nove attività su Chromium 63, nessun timer gestito residuo prima e dopo, e 180 cambi tra giochi con zero premi o timer residui su entrambi i motori.

Le 46 copie rimosse fanno risparmiare **2.363.336 byte** di grafica distribuita; i due piccoli SVG equivalenti sono sorgenti mantenute sui loro percorsi. `scripts/asset-aliases.json` attesta l’identità e il worker può servire i vecchi URL quando puntano a una risorsa del pacchetto. Il catalogo valida 28 soggetti, SHA‑256 e formato; rigenera JS e atlante. `scripts/catalogo.py --deriva ID --out DIR` prepara menu, esercizio, LIM e stampa da un master attestato, senza ingrandire oltre la fonte. Le versioni colorabili sono quelle B/N approvate; due PDF rigenerati uguali ai canonici al confronto raster a 150 DPI.

## Registro del debito

| Stato | Gravità / costo | Effetto e decisione |
|---|---|---|
| Risolto | Alta / medio | Aggiornamenti incoerenti quando Chromium 63 riusava la cache HTTP. Pacchetto con hash per file, download con URL per contenuto, verifica SHA‑256 nelle installazioni con Web Crypto, attivazione solo a pacchetto completo e riuso degli invariati. Provato da release precedente e con aggiornamento interrotto. |
| Risolto | Alta / medio | Dati didattici assenti offline al primo accesso (foto Habitat/Abbina). Elenco più piccolo per numero di file, ma completo per gli ingressi verificati; 12 ingressi e lettura audio parziale a server spento. |
| Risolto | Alta / medio | Memoria sovrapposta su Chromium 63; fallback globali misuravano il DOM ad ogni rigenerazione. Rimossa l’emulazione di `aspect-ratio` che scavalcava la geometria di gioco; usati margini CSS dove manca `flex-gap`. |
| Risolto | Alta / basso | L’audio finale in Bolle e Unisci poteva mancare dopo tocchi rapidi. Precedenza al finale, recupero da clip interrotta e ramo vocale limitato a voci italiane locali. Parole si sblocca anche se il decoder fallisce. |
| Risolto | Alta / medio | Scacchi ricostruiva 64 caselle con nuovi handler a ogni mossa. Caselle stabili, aggiornamenti ai soli contenuti che cambiano, layout ricalcolato all’apertura e al resize. |
| Risolto | Media / basso | Piscina poteva staccarsi con un `pointerup` spurio mentre era attivo il dito. Flusso touch prioritario; calcolo della curva e letture del riquadro di Acqua fuori dal percorso ordinario dei movimenti. |
| Risolto | Media / medio | Vecchio Conta raggiungibile solo dai test, asset copiati, colori duplicato, fogli di stile orfani. Conta V4 unico, stesso URL per Colori storico tramite rinvio, rimozione verificata delle copie. |
| Risolto | Media / basso | Progressioni sparse: soglie comuni deterministiche in Conta, Colori e Bolle, intervalli invariati. In Unisci due schede riuscite al livello corrente fanno crescere da 3 a 5: saltare non aggiunge o cancella un successo. Il lessico e i percorsi approvati rimangono i riferimenti. |
| Risolto | Media / medio | Diagnostica del docente parziale. Misure opt-in per scheda, aggregati locali, niente identificatori o invii; conta le attività osservate, non tutti i timer interni del browser. |
| Residuo | Alta / medio | Collaudo fisico Samsung: latenza reale, audio MP3/voce effettiva, touch sotto carico, cache dopo spegnimento, schermo intero. [Checklist](COMPATIBILITA_SAMSUNG_FLIP.md). |
| Residuo | Media / medio | CSS ancora stratificati per geometrie di gioco e tema carta; mantenere i ripieghi e unire selettori solo dopo un confronto visivo e dei bersagli su più formati. L’audit geometrico include soglie prudenziali anche per strumenti docente. |
| Residuo | Media / medio | Prima installazione più grande perché offline completo. Eventuali nuovi formati audio o cambi alla qualità delle immagini sono esperimenti separati, dopo prova codec e confronto visivo. |
| Residuo | Bassa / attesa | Pesce palla senza file originale attestabile. Le due bozze di schede nuove (Habitat/Torre) restano proposte, senza cambiare gli obiettivi approvati. |

Per riaprire una versione precedente già installata nel PC usare la sua istantanea con impronte intatte. Sul sito un rollback ripristina i file validati e rigenera il manifest; evitare di ricostruire il deploy dalla vecchia copia Flip. Vedere [sorgenti e rilascio](../README.md).

## Correzione del primo aggiornamento Android

La release precedente poteva servire HTML nuovo e JavaScript vecchio durante l'installazione del nuovo Service Worker. In Bolle il runtime precedente non esponeva `stage()`: la scheda si apriva senza bersagli. Le pagine correnti caricano ora `diego-runtime-v2.js`, URL estraneo alla vecchia cache. L'URL storico rimane un piccolo passaggio di compatibilità; il runtime ha un solo sorgente. Il test di migrazione mantiene deliberatamente attivo un worker legacy durante l'apertura dei nuovi giochi.
