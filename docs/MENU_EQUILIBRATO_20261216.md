# Menu principale — regola canonica

Una sola illustrazione canonica distinta per ogni tessera visibile; Diego usa la balena, Acqua mantiene il sottomarino. Nessuna emoji o nuova illustrazione. Le cinque tinte della carta sono assegnate alle singole attività (tre tessere per tinta), senza adiacenze orizzontali o verticali uguali su griglie a 2, 3 e 5 colonne. Ordine e azioni invariati. Ogni nuova attività richiede verifica di unicità delle icone e di adiacenza cromatica a tutti i breakpoint. La griglia a cinque colonne non riserva più la vecchia cella vuota: 15 tessere, tre righe complete.

## Aggiornamento del 17 dicembre 2026

Le quindici tessere restano. **Ricorda** (già Memoria) conserva l'illustrazione, la Belafonte. **Pesca** prende il posto di Diverso, nella stessa posizione e con la stessa tinta, con un'illustrazione canonica propria, il Pesce luna (`pesce-luna-01.png`), unica fra le tessere. Ordine: Segni, Diego, Lettere e numeri, Parole, Scacchi, Abbina, Conta, Unisci, Bolle, Uguale, Ricorda, Pesca, Animali, Colori, Acqua. `tests/menu-equilibrato-20261216.py` verifica unicità, tinte e adiacenze; `tests/lab/play.py --game menu,nomi` verifica etichette, posizione, illustrazione e assenza dei nomi vecchi.
