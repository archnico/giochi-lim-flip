# Samsung Flip 2 WM55R · collaudo breve

Il riferimento del laboratorio è Chromium **63.0.3239** su Linux. Non implementa gli stessi codec, driver touch, permessi, cache o GPU del firmware Tizen 5. Per provare il sito serve il browser integrato, senza collegare un PC.

## Prima della lezione

1. Da Wi‑Fi attivo apri [il sito](https://archnico.github.io/g/), poi [Verifica autonomia](https://archnico.github.io/giochi-lim-flip/offline-check.html). Attendi «Pronta per la prova senza rete». Se era aperta una versione precedente, torna al menu dopo che la nuova cache è completa; Pages può impiegare alcuni minuti a distribuirla.
2. Apri **Diagnostica docente** e premi **Avvia misura**. Gioca dalla stessa scheda, poi torna alla diagnostica: annota motore, p50/p95 di tocco e frame, errori audio/JS, timer e animazioni all’uscita, esercizi completati/saltati. Il p95 è un indicatore tra callback del browser, senza tempo di scansione del pannello.
3. In **Segni**, ricalca in entrambi i versi, con trascinamento lento e rapido; interrompi a metà, riprendi, prova lo zoom e passa avanti durante il premio. Controlla che il tratto segua il dito e resti separato dalla guida.
4. In **Acqua**, fai schizzi rapidi; pesca due volte; tieni premuta Piscina, solleva il dito, poi prova il passaggio a un’altra schermata mentre scorre l’acqua. Alzando il dito devono fermarsi flusso e suono.
5. Prova **Memoria**, **Animali**, **Colori** e **Parole**: immagini leggibili, pulsanti senza sovrapposizioni; audio di una parola con e senza audio abilitato. In **Bolle** e **Unisci**, completa rapidamente e premi Avanti mentre il premio è in corso: un solo avanzamento e suono finale udibile. In **Scacchi** verifica una cattura diretta, una manovra e più salti consecutivi.
6. Spegni il Wi‑Fi, chiudi interamente il browser e riavvia la Flip. Dal preferito apri almeno Home, Habitat, Abbina, Pregrafismo, Scacchi, Parole e Acqua. I giochi, le foto e i suoni devono restare disponibili. Il test locale con server spento conferma il pacchetto, non la persistenza della cache Samsung dopo lo spegnimento.

## Ripieghi mantenuti

- `grid-gap` per le griglie legacy; margini CSS mirati quando manca il `gap` nei contenitori flex. Valori espliciti prima di `clamp()`, `min()` e `max()`, lati al posto di `inset` e dimensioni calcolate per le superfici che dipendevano da `aspect-ratio`.
- Schermo intero con prefissi WebKit dove previsti; Touch Events e Pointer Events con un proprietario per gesto.
- Chrome 63 ignora `Request.cache`. Il service worker scarica URL con impronta del contenuto e serve il pacchetto coerente solo dopo l'installazione completa. L'aggiornamento segue il ciclo di vita del worker; una pagina già aperta può richiedere una nuova apertura.

## Rollback rapido

Se il collaudo fisico rivela un problema bloccante, ripristinare `efe522f` in tre comandi:

```sh
git revert --no-commit efe522f..HEAD    # prepara rollback
git commit -m "revert: ripristina efe522f (collaudo Flip bloccante)"
git push origin HEAD:main               # dopo verifica
```

Alternativa conservativa: aprire un branch `hotfix/` da `efe522f`, correggere il solo difetto, e fare PR su `main` prima di ri-tentare il merge di `consolidamento/fitness`.

Il tag `v20261217-fitness` conserva lo stato attuale e può essere ripristinato con `git checkout v20261217-fitness`.

## Stato CI al momento del collaudo

| Suite | Commit | Esito |
|---|---|---|
| rapida (statico, catalogo, grafica, audio, fitness, offline) | 010195f | ✓ PASS |
| geometria (64 combinazioni, 4K) | 010195f | ✓ PASS |
| giochi (bolle, unisci, abbina, uguale, diverso, scacchi, sessione) | 010195f | ✓ PASS |
| storica (14 test Chromium WebDriver) | 010195f | ✓ PASS |
