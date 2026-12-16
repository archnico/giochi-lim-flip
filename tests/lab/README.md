# Laboratorio di collaudo Diego

Servono Python 3.12+, Node, Chromium recente e ChromeDriver abbinato per i test storici. Installa in un ambiente virtuale `python -m pip install -r tests/lab/requirements.txt`. Metti `chromedriver` e il browser nel `PATH`; `DIEGO_CHROMIUM=/percorso/chrome` imposta il browser del laboratorio. I test sono locali e non richiedono servizi esterni dopo aver installato gli strumenti.

```sh
python scripts/catalogo.py --check
python scripts/rilascia.py --check
python tests/lab/run.py --engine modern --against efe522f
```

Il controllo rapido (`--rapido`) esegue catalogo, sintassi, audio, diagnostica e installazione/aggiornamento offline. Il controllo completo aggiunge partite con tocchi CDP, tutti i livelli di Scacchi, 1.500 schede per gioco nella sessione lunga e i test storici dei formati desktop, LIM, telefono verticale/orizzontale e CSS senza dichiarazioni moderne. Il workflow `Valida Diego` parte prima della promozione del ramo su `main`.

## Motore equivalente a quello della Flip

Impostare `DIEGO_CHROMIUM63` alla cartella contenente `chrome-linux/chrome` (build Chromium `63.0.3239`, snapshot Linux_x64 `508578`); su alcuni Linux serve `libgconf-2.so.4` sotto `stub/`. Usare `--engine flip,modern`. Il laboratorio rifiuta i motori esplicitamente richiesti ma non disponibili. Chromium 63 è un motore desktop storico: non riproduce touch, firmware, GPU, codec o persistenza della memoria della Samsung Flip.

```sh
python tests/lab/geometry.py --engine flip,modern --viewport lim-1080,flip-dpr2,desktop,telefono-vert,telefono-orizz
python tests/lab/play.py --engine flip,modern --game sessione
python tests/lab/play.py --engine modern --game menu --viewport telefono-vert,telefono-orizz
python tests/lab/offline.py --engine flip,modern --from /percorso/release-precedente
```

`geometry.py` è un audit più severo delle regressioni bloccanti: scrive rettangoli, hit-test, sovrapposizioni e scostamenti tra motori. Alcuni formati fuori dal profilo Flip risultano informativi. Per un confronto paritario usare gli stessi viewport, seed e script sui due alberi; `--root` può puntare a un `git archive` e `--compare` a un rapporto precedente. I dettagli restano in `.lab/out/`.

Per misurare le prestazioni, lanciare in sequenza prima e dopo `python tests/lab/perf.py --root DIR --repeat 5 --json RISULTATO`. Lo script misura tempi di caricamento senza service worker, variabilità dei frame, stima tocco → frame, richieste immagini di Acqua e lavoro DOM della scacchiera. `node scripts/misura-risorse.cjs DIR` conta risorse e byte. Su touchscreen fisico usare `diagnostica-flip.html` seguendo la [checklist Samsung](../../docs/COMPATIBILITA_SAMSUNG_FLIP.md).
