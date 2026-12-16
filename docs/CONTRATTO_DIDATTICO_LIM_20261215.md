# Contratto didattico Diego — Samsung Flip, 15 dicembre 2026

- Un solo URL pubblico stabile; aggiornare la cache del service worker a ogni rilascio.
- Superficie didattica dominante, immagini canoniche, gesti semplici, bersagli separati, navigazione accessibile; strumenti docente separati.
- Layout critici con fasce riservate e geometria esplicita, senza dipendere da clamp, aspect-ratio o distribuzione flex. Verificare anche la variante CSS legacy.
- Casualità controllata, avanzamento per successi e non per salti. Conta: 2–3 fino a 4 risposte corrette, 2–5 fino a 10, poi 2–8; tre alternative casuali, mai 1. Trova il numero: 6/9/12/16/28 bersagli totali, progressione ogni due schede completate. Il riconoscimento delle cifre conserva 1 e 0. Colori: passaggio a due colori dopo tre successi, azzerando il mazzo precedente.
- Abbina e Uguale: immagini più ampie, fasce separate, nessuna sovrapposizione con avanti. Parole: ascolta e avanti sempre disponibili, annulla/riprova/precedente nel menu docente sulla LIM. Pregrafismo: meno decorazioni e HUD compatto, motore touch invariato.
- Prima del deploy: test didattica-lim, conta-flip-v4, navigation-lim, pregrafismo-lim, habitat-lim-v2, memory-diverso-canonico, uguale-canonico. Il test legacy simula l'assenza di dichiarazioni CSS moderne in Chromium; non emula il firmware. Il collaudo fisico Tizen resta necessario, in particolare per latenza e audio.

## Consolidamento del 17 dicembre

Le soglie originarie di Conta, Colori e Bolle sono esplicite e verificate nell’ingresso reale del gioco. Avanti non vale come successo. In Unisci contano due schede riuscite al livello in corso; una scheda saltata non annulla quelle già riuscite. In Scacchi restano le 35 posizioni della release del 16 dicembre, dai primi bersagli direttamente raggiungibili alle manovre e ai percorsi con più mosse; i sei pezzi restano tutti presenti. Le misure di completamento e salto sono consultabili dal docente, senza nuovi comandi per Diego.
