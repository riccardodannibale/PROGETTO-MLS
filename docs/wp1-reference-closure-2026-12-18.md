# WP1 — decisione storica di chiusura (SUPERATA)

> **AVVISO — NON È LO STATO CORRENTE.** La decisione di chiusura riportata sotto è stata superata il 18 dicembre 2026 dopo il confronto con il piano sperimentale originale dell'utente. Il piano originale richiede E0-A X-LSB→X-LSB, E0-B X-LSB→MaleficNet ed E0-C confronto con baseline; i 690 record FSL attuali non soddisfano da soli questi criteri. WP1 è riaperto e WP2 resta bloccato. Vedi `docs/wp1-scope-reassessment-2026-12-18.md`. Il testo seguente è conservato soltanto come traccia della decisione precedente.

Data decisione: 18 dicembre 2026  
Stato: **CLOSED_WITH_LIMITATIONS**  
Upstream pinned: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## 1. Decisione

WP1 è chiuso come **riferimento sperimentale selettivo e sottoposto ad audit di protocollo**. Non dichiariamo una replica integrale o paper-equivalente di Model X-Ray.

La chiusura è intenzionale e motivata dalla research question MLS: utilizzare Model X-Ray come riferimento per il canale value-based, senza trasformare la replica in un secondo progetto che sottragga risorse alla ricerca sui payload permutation-coded.

## 2. Evidenze conservate

- Checkout upstream fissato e audit della pipeline.
- D1 candidate `hyp_fix + hyp_rand`, epoch 50, 4.693 checkpoint retained, 70/15/15 trial split, cache `weights.npy` shape `(4693,2864)` float32.
- Hash D1 dataset: `3f0905ad6f9bb7348bea2abe9a09fcae324e0976f99006c5ef9c8b5256f9c0b5`.
- Hash D1 weights: `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- Exp1 FSL UB technical run: X=1…23 × 30 repeat, 690/690 righe validate, CSV combinato SHA256 `a311382c0f04d1e63236c162ed99449f06a87d681d3437a7a73ebfaf11282f4d`.
- Repeat-level X=22/X=23 diagnostic, con salto coerente col passaggio alla sovrascrittura integrale della mantissa float32 a X=23.
- Audit del CSV storico: 1.380 righe con accuratezze benigna (`X=0`) e attaccata (`X=X_hat`) distinte; il runner corrente produce una sola accuratezza bilanciata su benign+attacked.
- Provenienza D1: ricostruzione meglio supportata, ma non confermata dagli autori.
- Payload: `MODELXRAY_PAYLOAD_FILE` unset, quindi pseudo-casuale, non quello del preprint 2024.
- Baseline budget: B1/B3/B4–B7 richiedono 4.000 training + 1.000 test; il D1 candidato ha 4.693 righe e il runner underfilla silenziosamente il test a 693.
 
## 3. Attività intenzionalmente escluse

| Attività | Decisione | Motivo |
|---|---|---|
| Seconda sweep FSL 23×30 | Non eseguire | Non risolve la differenza tra output e CSV storico; costo elevato |
| B1/B3/B4–B7 ai default | Non eseguire | Budget campionario non rispettato sul D1 candidato |
| FamousCNN OOD | Differita/facoltativa | Non risponde direttamente alla domanda permutation-only |
| MaleficNet OOD | Differita/facoltativa | Non necessaria per il riferimento value-based di questa ricerca |
| Payload malware reale | Non acquisire/eseguire | Deviazione documentata; nessun campione malware eseguito |

Queste esclusioni non sono risultati negativi né esperimenti falliti: sono decisioni di scope per mantenere il lavoro centrato sulla research question.

## 4. Limiti da mantenere in tutte le pubblicazioni

1. Il D1 è una ricostruzione best-supported, non author-confirmed.
2. Il payload usato è pseudo-casuale e non coincide con il payload del preprint.
3. L'output corrente contiene balanced accuracy aggregata e non le accuratezze class-specific del CSV storico; non consente di ricostruire il Weighted Metric storico.
4. Inizializzazione TensorFlow e payload RNG non sono fissati; i run non sono bitwise-reproducible.
5. Il numero effettivo di epoche UB non è stato registrato; 100 è il massimo configurato con early stopping, non un conteggio dimostrato.

La matrice da 690 record resta utilizzabile per debugging, integrità e descrizione del comportamento del runner corrente sul D1 candidato. Non può essere presentata come replica numerica dell'Exp1 journal.

## 5. Impatto sul piano MLS

WP1 passa a **CLOSED_WITH_LIMITATIONS**. Non sono previsti altri run Model X-Ray salvo nuove evidenze primarie sul protocollo o una necessità concreta che emerga dalla ricerca.

Si apre WP2: validazione di trasformazioni permutation-only function-preserving. Il primo step è un audit read-only della topologia e dello state_dict di checkpoint GHRP STL10 reali. Nessuna permutazione verrà applicata prima di avere mappato tutti i layer producer/consumer e le connessioni residuali.

## 6. Documenti di supporto

- `docs/d1-population-provenance-audit-2026-12-18.md`
- `docs/exp1-fsl-protocol-reconciliation-2026-12-18.md`
- `docs/exp1-fsl-ub-accuracy-summary-2026-12-18.md`
- `docs/exp1-fsl-ub-full-grid-30repeats-2026-12-18.md`
