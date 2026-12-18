# Stato complessivo del progetto MLS

Data aggiornamento: 18 dicembre 2026  
Repository: `riccardodannibale/PROGETTO-MLS`  
Upstream fissato: `danigil/ModelXRay`, commit `a880e332f556fc71faf8d3753931005d5d019339`

## Avanzamento complessivo

**Stima gestionale aggiornata: circa 21% completato, circa 79% rimanente.**

È una stima orientativa ponderata per work package, non una metrica sperimentale. Pesi: WP0 10%, WP1 25%, WP2 15%, WP3 10%, WP4 15%, WP5 20%, WP6 5%. WP0 è completato; WP1 è stimato intorno al 42% dopo la validazione della griglia e la prima analisi delle accuratezze per severità. Calcolo orientativo: 10% + (25% × 42%) = 20,5%, arrotondato a circa 21%. È una stima gestionale, non una metrica sperimentale.

| Work package | Peso progetto | Stato | Completamento stimato |
|---|---:|---|---:|
| WP0 — setup, provenienza e audit | 10% | COMPLETATO | 100% |
| WP1 — replica selettiva Model X-Ray | 25% | IN CORSO | ~42% |
| WP2 — validazione permutation function-preserving | 15% | DA INIZIARE | 0% |
| WP3 — audit degli ordinamenti nativi | 10% | DA INIZIARE | 0% |
| WP4 — dataset benign-vs-stego appaiato | 15% | DA INIZIARE | 0% |
| WP5 — detector, transfer e valutazione ROC/AUPRC/TPR@FPR | 20% | DA INIZIARE | 0% |
| WP6 — limite teorico e scrittura scientifica | 5% | DA INIZIARE | 0% |

## Completato

### WP0
- Ambiente CPU e checkout upstream fissato.
- Audit sorgente e protocollo E0 documentati; preprint 2024 e versione journal 2026 tenuti distinti.
- Dataset GHRP STL10 sottoposto ad audit e ricostruzione D1 candidata costruita/validata.
- `dataset.pt` candidato e `weights.npy` generati con compiler upstream originale e validati.

### WP1 — stato aggiornato
- Percorso originale Exp1 FSL/OSL eseguito tramite codice upstream fissato.
- Driver project-side di process isolation: split NumPy verificati per worker, controlli CSV, manifest, wall time e peak RSS.
- **Exp1 FSL UB eseguito su tutte le 23 severità e 30 ripetizioni: 690 righe strutturalmente validate sul D1 candidato.** Il risultato è un run tecnico/descrittivo sul runner pinned, ma non è paper-equivalente: usa payload pseudo-casuale e una singola accuratezza bilanciata, mentre il CSV paper-cached separa accuratezza benigna e attaccata.
  - X=1: 30/30, run separato già registrato.
  - X=2…22: 126/126 worker validati, 630/630 righe; manifest `complete`; CSV SHA256 `8a9c89bc143478f02a6ec8f68e3a7aa29393fe5e94d694abfe52aa46c52941a5`.
  - X=23: 30/30, run separato già registrato.
- Report di copertura: `docs/exp1-fsl-ub-full-grid-30repeats-2026-12-18.md`.
- Riconciliazione del protocollo: `docs/exp1-fsl-protocol-reconciliation-2026-12-18.md`.

## Cosa manca

### WP1 — replica selettiva, non replica integrale fine a sé stessa
1. **PASS — integrità del run FSL UB candidato:** i tre CSV d'ingresso sono stati hash-checkati; 690/690 coppie repeat×X validate; CSV combinato locale SHA256 `a311382c0f04d1e63236c162ed99449f06a87d681d3437a7a73ebfaf11282f4d`. Questo attesta la copertura del nostro run, non equivalenza al protocollo paper.
2. **PASS — riepilogo descrittivo del nostro output:** le colonne `centroid` e `nn` sono accuratezze del classificatore centroid e 1-NN su un test set bilanciato benign/attacked; per questo output combinato il riferimento casuale è 0,5. Non sono però le due accuratezze class-specific `a0` e `aX` del CSV storico paper-cached.
3. **Diagnostica repeat-level completata:** X=1…22 resta sostanzialmente al caso (media delle medie per severità circa 0,5003 centroid e 0,5004 1-NN); X=23 si discosta (`centroid=0.5547 ± 0.0883`, `nn=0.6446 ± 0.0838`). A X=23 1-NN supera 0,5 in 29/30 repeat e il delta X23−X22 è positivo in 28/30 repeat; per centroid i conteggi sono 25/30 e 23/30. L'implementazione upstream spiega il salto al confine della mantissa: X=23 sovrascrive tutti i 23 bit di mantissa float32, X=22 ne lascia intatto il più significativo. Il segnale rimane descrittivo, non causale.
4. Riconciliare la provenienza definitiva D1: root esatte, politica epoch, popolazione e corrispondenza al protocollo journal 2026.
5. **PASS — audit di fattibilità delle baseline:** il protocollo pinned richiede 4.000 training + 1.000 test, ma il D1 candidato ha 4.693 righe; il codice restituisce silenziosamente solo 693 test. Non lanciare B1/B3/B4–B7 con questi default come se il budget fosse rispettato.
6. Eseguire una selezione mirata di Exp2 FamousCNN ID/OOD per verificare la generalizzazione, senza inseguire tutte le varianti se non aggiungono evidenza utile.
7. Considerare Exp2.5 MaleficNet come controllo opzionale, solo se la sua utilità giustifica il costo.
6. **PASS — riconciliazione delle deviazioni:** il run 690-righe non coincide con la semantica dei CSV storici e ha payload diverso. È documentato in `docs/exp1-fsl-protocol-reconciliation-2026-12-18.md`. Non fare un'altra sweep da 690 solo per cercare di correggere questa divergenza.

### WP2–WP6 — contributo originale MLS
- WP2: definire e validare P1/P2/P3 permutation-only, preservazione della funzione, logits, accuracy, multiset e hash dei checkpoint.
- WP3: audit statistico degli ordinamenti nativi.
- WP4: benchmark benign/stego appaiato, separazione per host/checkpoint e controlli anti-leakage.
- WP5: baseline invarianti, detector permutation-specific e transfer D1–D4; AUROC, AUPRC, TPR@FPR 1% e 0,1%, intervalli di confidenza host-clustered.
- WP6: formalizzare il support-gap/limite teorico, interpretare i risultati e completare la scrittura.

## Vincoli e caveat permanenti

- L'obiettivo del progetto non è replicare ogni esperimento di Model X-Ray: WP1 deve fornire un riferimento credibile e proporzionato alla research question MLS.
- Non confondere plot cached, smoke test, pilot di fattibilità, risultati sperimentali originali e risultati MLS.
- `MODELXRAY_PAYLOAD_FILE` era unset nei run FSL UB: payload pseudo-casuale predefinito, non payload reale. Il preprint 2024 descrive lo stesso payload MalwareBazaar per i modelli SCZ small-CNN; questa evidenza va tenuta separata dalla versione journal 2026. Non scaricare né eseguire malware.
- Il seed 0 e il driver preservano/verificano le selezioni NumPy train/test; TensorFlow initialization e RNG del payload non sono fissati, quindi non c'è riproducibilità bitwise completa.
- **Audit D1 aggiornato:** `hyp_fix + hyp_rand` è la ricostruzione più supportata per la versione journal (5.120 trial grezzi, 4.693 checkpoint retained all'epoch 50), coerente con la guida ufficiale `REPRODUCING.md` che descrive D1 come circa 5.000 modelli. Il candidato `dataset.pt` e il `weights.npy` sono stati costruiti e validati. Tuttavia, il builder originale di `stl10/dataset.pt` non è nel repository pubblico e la scelta esatta di root/epoch non è dichiarata nel testo journal accessibile: provenienza molto ben supportata, ma non author-confirmed.
- UB è configurato fino a 100 epoche con early stopping; numero effettivo di epoche non dimostrato dai log disponibili.
- Il manifest X=2…22 certifica 126 worker e 630 righe validate; i tre CSV e la copertura 690/690 sono stati poi verificati dallo script di consolidamento. Le metriche aggregate sono descrittive e non sostituiscono CI o test inferenziali.
- Artefatti grezzi, CSV e manifest restano localmente; nel repository si registrano report, configurazioni, hash e stato.
- Nel nostro test bilanciato FSL UB, X=1…22 risulta vicino a 0,5 e X=23 mostra un valore più alto, soprattutto per 1-NN. Non confrontare queste accuratezze aggregate con le accuratezze class-specific del CSV storico. L'interpretazione del confine di mantissa X=22→23 resta una spiegazione strutturale plausibile del canale X-LSB, non un risultato sulle permutazioni.

## Prossimo gate operativo

1. **Nessun nuovo training FSL o baseline B1/B3/B4–B7 per ora.** La matrice 23×30 è già disponibile come risultato tecnico sul D1 candidato; il budget baseline 4.000/1.000 non è soddisfatto da N=4.693 e il runner non segnala l'underfill.
2. Considerare WP1 come **riferimento selettivo con deviazioni documentate**, non come replica fedele dell'Exp1 journal. L'artefatto corrente non separa le accuratezze benigna e attaccata come il CSV storico e usa payload pseudo-casuale.
3. Non aggiungere FamousCNN OOD o MaleficNet per completezza cosmetica: considerarli solo se una precisa domanda di generalizzazione MLS li rende necessari.
4. Dopo aver fissato formalmente questo perimetro di WP1, passare al lavoro originale MLS nell'ordine WP2 → WP3 → WP4 → WP5 → WP6. La domanda centrale resta benign permutation vs permutation-coded payload.
