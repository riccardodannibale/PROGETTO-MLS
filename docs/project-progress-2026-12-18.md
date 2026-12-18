# Stato complessivo del progetto MLS

Data aggiornamento: 18 dicembre 2026  
Repository: `riccardodannibale/PROGETTO-MLS`  
Upstream fissato: `danigil/ModelXRay`, commit `a880e332f556fc71faf8d3753931005d5d019339`

## Avanzamento complessivo

**Stima gestionale aggiornata: circa 35% completato, circa 65% rimanente.**

È una stima orientativa ponderata per work package, non una metrica sperimentale. Pesi: WP0 10%, WP1 25%, WP2 15%, WP3 10%, WP4 15%, WP5 20%, WP6 5%. WP0 e WP1 sono chiusi nel perimetro selettivo concordato: WP1 è chiuso con limitazioni esplicite, senza dichiarare una replica paper-equivalente. Calcolo orientativo: 10% + 25% = 35%. È una stima gestionale del perimetro di progetto, non una metrica sperimentale.

| Work package | Peso progetto | Stato | Completamento stimato |
|---|---:|---|---:|
| WP0 — setup, provenienza e audit | 10% | COMPLETATO | 100% |
| WP1 — riferimento selettivo Model X-Ray | 25% | CHIUSO CON LIMITAZIONI | 100% |
| WP2 — validazione permutation function-preserving | 15% | IN AVVIO (audit architettura) | 0% esperimenti |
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

### WP1 — riferimento selettivo chiuso con limitazioni
- Perimetro chiuso il 18 dicembre 2026: audit della sorgente upstream fissata, ricostruzione D1 meglio supportata, esecuzione tecnica FSL UB completa sul candidato, verifica degli output, analisi repeat-level e riconciliazione delle divergenze del protocollo.
- Dataset D1 di riferimento: `hyp_fix + hyp_rand`, epoch 50, 4.693 vettori `float32` × 2.864; cache e hash validati. La scelta è best-supported, non author-confirmed.
- FSL UB: 23 severità × 30 repeat = 690 record strutturalmente validati sul D1 candidato. È un run tecnico/descrittivo, **non paper-equivalent**: payload pseudo-casuale, accuratezza combinata benign+attacked e non due accuratezze separate come nel CSV storico.
- Baseline B1/B3/B4–B7 non lanciate: il budget default richiede 4.000 train + 1.000 test, ma il candidato ha N=4.693 e il runner riduce silenziosamente il test a 693.
- FamousCNN OOD e MaleficNet non lanciati: non necessari per la research question centrale; potranno essere riaperti solo se emergerà una precisa ipotesi di generalizzazione.
- Documenti vincolanti: `docs/wp1-reference-closure-2026-12-18.md`, `docs/d1-population-provenance-audit-2026-12-18.md`, `docs/exp1-fsl-protocol-reconciliation-2026-12-18.md`.
- **Chiusura WP1 non equivale a dichiarare riprodotto integralmente Model X-Ray.** Il progetto conserva un riferimento tecnico selettivo con deviazioni e incertezze dichiarate.

## Cosa manca

### WP1 — nessun ulteriore run previsto
WP1 è chiuso nel perimetro selettivo concordato. Non lanciare altre sweep FSL, baseline o varianti OOD per completezza cosmetica. Riaprire WP1 soltanto se una lacuna concreta impedisce di rispondere alla research question MLS o se arrivano nuove evidenze primarie sul protocollo journal.

### WP2–WP6 — contributo originale MLS
- WP2: validare P1/P2/P3 permutation-only su MLP, CNN sequenziale e (se applicabile) CNN residuale; preservazione funzione/logits, accuratezza, multiset dei parametri e hash/round-trip.
- WP3: audit statistico degli ordinamenti nativi.
- WP4: benchmark benign/stego appaiato, separazione per host/checkpoint e controlli anti-leakage.
- WP5: baseline invarianti, detector permutation-specific e transfer D1–D4; AUROC, AUPRC, TPR@FPR 1% e 0,1%, intervalli di confidenza host-clustered.
- WP6: formalizzare il support-gap/limite teorico, interpretare i risultati e completare la scrittura.

## Vincoli e caveat permanenti

- L'obiettivo del progetto non è replicare ogni esperimento di Model X-Ray: WP1 è chiuso come riferimento selettivo con limitazioni esplicite; non è una replica paper-equivalente.
- Non confondere plot cached, smoke test, pilot di fattibilità, risultati sperimentali originali e risultati MLS.
- `MODELXRAY_PAYLOAD_FILE` era unset nei run FSL UB: payload pseudo-casuale predefinito, non payload reale. Il preprint 2024 descrive lo stesso payload MalwareBazaar per i modelli SCZ small-CNN; questa evidenza va tenuta separata dalla versione journal 2026. Non scaricare né eseguire malware.
- Il seed 0 e il driver preservano/verificano le selezioni NumPy train/test; TensorFlow initialization e RNG del payload non sono fissati, quindi non c'è riproducibilità bitwise completa.
- **Audit D1 aggiornato:** `hyp_fix + hyp_rand` è la ricostruzione più supportata per la versione journal (5.120 trial grezzi, 4.693 checkpoint retained all'epoch 50), coerente con la guida ufficiale `REPRODUCING.md` che descrive D1 come circa 5.000 modelli. Il candidato `dataset.pt` e il `weights.npy` sono stati costruiti e validati. Tuttavia, il builder originale di `stl10/dataset.pt` non è nel repository pubblico e la scelta esatta di root/epoch non è dichiarata nel testo journal accessibile: provenienza molto ben supportata, ma non author-confirmed.
- UB è configurato fino a 100 epoche con early stopping; numero effettivo di epoche non dimostrato dai log disponibili.
- Il manifest X=2…22 certifica 126 worker e 630 righe validate; i tre CSV e la copertura 690/690 sono stati poi verificati dallo script di consolidamento. Le metriche aggregate sono descrittive e non sostituiscono CI o test inferenziali.
- Artefatti grezzi, CSV e manifest restano localmente; nel repository si registrano report, configurazioni, hash e stato.
- Nel nostro test bilanciato FSL UB, X=1…22 risulta vicino a 0,5 e X=23 mostra un valore più alto, soprattutto per 1-NN. Non confrontare queste accuratezze aggregate con le accuratezze class-specific del CSV storico. L'interpretazione del confine di mantissa X=22→23 resta una spiegazione strutturale plausibile del canale X-LSB, non un risultato sulle permutazioni.

## Prossimo gate operativo

**WP1 chiuso con limitazioni il 18 dicembre 2026.** Il prossimo e unico gate operativo è WP2, a partire da un audit read-only di un checkpoint D1 reale:

1. Sincronizzare il repository e lanciare `scripts/diagnostics/inspect_d1_checkpoint_architecture.py` sul candidato `dataset.pt`.
2. Identificare senza supposizioni: classe/modello reale, config di training, nomi/shape delle chiavi state_dict, topologia delle connessioni, layer consumers, flatten, BatchNorm e residual branches.
3. Solo dopo l'audit implementare P1 (MLP unit test) e P2 (CNN sequenziale D1); P3 residuale è subordinato alla topologia osservata.
4. Gate di accettazione: logits originali/permutati entro tolleranza pre-registrata, predizioni e task accuracy uguali, multiset globale dei bit-pattern dei parametri invariato, inverse permutation che ricostruisce lo state_dict originale byte-per-byte, nessuna modifica a shape o valori dei parametri oltre alle riordinazioni autorizzate.

WP2 non codifica ancora payload e non addestra detector: dimostra prima la preservazione della funzione. Il benchmark benign-vs-stego appartiene a WP4; detector/transfer a WP5.
