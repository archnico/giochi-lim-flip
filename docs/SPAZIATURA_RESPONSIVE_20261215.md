# Diego — ritmo grafico responsive
Canone complementare a TEMA_CARTA_20261215.md. Colori, pittogrammi, audio, premi e mappatura touch restano distinti dalla geometria.
- Menu diretto: un solo responsabile della geometria, diego-menu.css; identità e focus non devono imporre misure concorrenti. Cause osservate: righe 150 px, tessere minimo 164 px, gap 10 px = -4 px effettivi sul telefono.
- Grid-gap storico e gap uguali: 16 px su schermi compatti, 20 px su desktop/LIM intermedia, 24 px su LIM grande. Non affidarsi al solo flex-gap.
- 2 colonne su telefono stretto, 3 su larghezza intermedia o landscape basso, 5 su spazio ampio. Scroll verticale consentito nelle selezioni; niente scroll orizzontale. Dimensione della tessera coerente con la riga; titolo su più righe se necessario.
- Inset ottici espliciti, titolo e illustrazione con rettangoli separati; mantenere l'intero pulsante cliccabile.
- Sottomenu e gruppi: diego-spaziatura.css. Grid-gap 12–18 px; margini tra lettere come fallback flex; geometrie JS separate usano spazi letterali calibrati sulla superficie. Non applicare margini alle caselle di scacchi né modificare aree di tracciamento, logica didattica o audio per ragioni decorative.
- Verificare rettangoli e interazioni, non soltanto dichiarazioni CSS. Chromium con proprietà rimosse simula parte dei limiti CSS: non certifica Tizen 5 né il touch/audio della Flip fisica.
- Test: tests/spaziatura-responsive-20261215.py; screenshot e log locali in /tmp/diego-spaziatura e /tmp/diego-spacing-*.log.

Risultati: 12 verifiche menu, 84 aperture giochi, 10 suite PASS. Evidenze locali n0: ~/src/diego/LIM-Giochi-Flip/audit/spaziatura-20261215/ (baseline normale; la prima simulazione legacy della baseline rimuoveva anche minmax, non usare per confronti legacy).
