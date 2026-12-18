# Stato complessivo del progetto MLS

Data aggiornamento: 18 dicembre 2026  
Repository: `riccardodannibale/PROGETTO-MLS`  
Upstream fissato: `danigil/ModelXRay`, commit `a880e332f556fc71faf8d3753931005d5d019339`

## Avanzamento complessivo

**Stima gestionale aggiornata: circa 19% completato, circa 81% rimanente.**

È una stima orientativa ponderata per work package, non una metrica sperimentale. Pesi: WP0 10%, WP1 25%, WP2 15%, WP3 10%, WP4 15%, WP5 20%, WP6 5%. WP0 è completato; WP1 è in corso (stima gestionale interna ~35% del WP), perché il run FSL UB corrente è tecnicamente completo ma non ancora comparabile al protocollo storico e mancano E0-B/E0-C. Calcolo orientativo: 10% + (25% × 35%) = 18,75%, arrotondato a circa 19%. Non è una metrica scientifica.

| Work package | Peso progetto | Stato | Completamento stimato |
|---|---:|---|---:|
| WP0 — setup, provenienza e audit | 10% | COMPLETATO | 100% |
| WP1 — replica controllata Model X-Ray | 25% | IN CORSO — E0 GO/NO-GO NON SUPERATO | ~35% |
| WP2 — validazione permutation function-preserving | 15% | BLOCCATO IN ATTESA DEL GO WP1 | 0% |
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

### WP1 — replica controllata Model X-Ray: IN CORSO
- Il 18 dicembre è stata registrata una chiusura selettiva; la decisione è stata riesaminata rispetto al documento di progetto originale e **superata**. Il criterio originale richiede E0-A X-LSB→X-LSB, E0-B X-LSB→MaleficNet ed E0-C confronto con le baseline/risultati del paper.
- D1 candidato: `hyp_fix + hyp_rand`, epoch 50, 4.693 vettori `float32` × 2.864; cache e hash validati. È la ricostruzione pubblica meglio supportata, ma non author-confirmed.
- E0-A: 23 severità × 30 repeat = 690 record FSL UB verificati sul D1 candidato. **Completamento tecnico, non accettazione scientifica**: il runner corrente produce balanced accuracy aggregata e non le accuratezze class-specific del CSV storico; il payload è pseudo-casuale e RNG/inizializzazione non sono interamente fissati.
- E0-B: test OOD MaleficNet non ancora eseguito.
- E0-C: confronto quantitativo completo con baseline/figure/tabelle journal non ancora eseguito.
- Baseline B1/B3/B4–B7: i default 4.000/1.000 non si adattano direttamente a N=4.693. Serve definire un confronto con budget esplicito, senza presentarlo come identico al paper.
- Il criterio di successo resta quello del progetto: recupero qualitativo del comportamento/ vantaggio rispetto alle baseline, non uguaglianza al decimale; discrepanze importanti vanno investigate prima di passare al canale permutation-only.
- Report di riesame: `docs/wp1-scope-reassessment-2026-12-18.md`; gli artefatti tecnici già ottenuti restano validi per ciò che effettivamente misurano.

## Cosa manca

### WP1 — attività necessarie prima del go/no-go
1. E0-A: predisporre una valutazione compatibile con le metriche/separazioni richieste dagli artefatti storici (almeno class-specific; verificare quali metriche journal siano il riferimento primario) e confrontarla con le curve/risultati pubblicati. Non rilanciare automaticamente la griglia 690×: prima capire se un adapter project-side può separare le due classi/ricostruire le metriche senza rifare il training.
2. E0-B: identificare e verificare dataset/cache MaleficNet e il protocollo journal; eseguire il test OOD solo quando input, payload e split sono documentati. Non scaricare né eseguire campioni malware sconosciuti.
3. E0-C: selezionare le baseline rilevanti e definire una strategia di campionamento che espliciti il mismatch N=4.693 vs budget storico 4.000+1.000; confrontare metriche e risultati sullo stesso protocollo quando possibile.
4. Registrare per ogni condizione differenze di versione (journal 2026 vs preprint 2024), dataset, split, payload, seed, metriche e budget.
5. Applicare il go/no-go: se la replica recupera qualitativamente i risultati attesi e il vantaggio baseline, chiudere WP1 con deviazioni dichiarate e sbloccare WP2; se non è possibile, documentare cosa impedisce una replica ragionevole e concordare la modifica di scope prima di procedere.

### WP2–WP6 — contributo originale MLS
- WP2: validare P1/P2/P3 permutation-only su MLP, CNN sequenziale e (se applicabile) CNN residuale; preservazione funzione/logits, accuratezza, multiset dei parametri e hash/round-trip.
- WP3: audit statistico degli ordinamenti nativi.
- WP4: benchmark benign/stego appaiato, separazione per host/checkpoint e controlli anti-leakage.
- WP5: baseline invarianti, detector permutation-specific e transfer D1–D4; AUROC, AUPRC, TPR@FPR 1% e 0,1%, intervalli di confidenza host-clustered.
- WP6: formalizzare il support-gap/limite teorico, interpretare i risultati e completare la scrittura.

## Vincoli e caveat permanenti

- Il progetto prevede esplicitamente una replica controllata di Model X-Ray prima del nuovo canale. Non è richiesta uguaglianza numerica esatta, ma serve un confronto qualitativo credibile con il paper e le baseline prima del go/no-go.
- Non confondere plot cached, smoke test, pilot di fattibilità, risultati sperimentali originali e risultati MLS.
- `MODELXRAY_PAYLOAD_FILE` era unset nei run FSL UB: payload pseudo-casuale predefinito, non payload reale. Il preprint 2024 descrive lo stesso payload MalwareBazaar per i modelli SCZ small-CNN; questa evidenza va tenuta separata dalla versione journal 2026. Non scaricare né eseguire malware.
- Il seed 0 e il driver preservano/verificano le selezioni NumPy train/test; TensorFlow initialization e RNG del payload non sono fissati, quindi non c'è riproducibilità bitwise completa.
- **Audit D1 aggiornato:** `hyp_fix + hyp_rand` è la ricostruzione più supportata per la versione journal (5.120 trial grezzi, 4.693 checkpoint retained all'epoch 50), coerente con la guida ufficiale `REPRODUCING.md` che descrive D1 come circa 5.000 modelli. Il candidato `dataset.pt` e il `weights.npy` sono stati costruiti e validati. Tuttavia, il builder originale di `stl10/dataset.pt` non è nel repository pubblico e la scelta esatta di root/epoch non è dichiarata nel testo journal accessibile: provenienza molto ben supportata, ma non author-confirmed.
- UB è configurato fino a 100 epoche con early stopping; numero effettivo di epoche non dimostrato dai log disponibili.
- Il manifest X=2…22 certifica 126 worker e 630 righe validate; i tre CSV e la copertura 690/690 sono stati poi verificati dallo script di consolidamento. Le metriche aggregate sono descrittive e non sostituiscono CI o test inferenziali.
- Artefatti grezzi, CSV e manifest restano localmente; nel repository si registrano report, configurazioni, hash e stato.
- Nel nostro test bilanciato FSL UB, X=1…22 risulta vicino a 0,5 e X=23 mostra un valore più alto, soprattutto per 1-NN. Non confrontare queste accuratezze aggregate con le accuratezze class-specific del CSV storico. L'interpretazione del confine di mantissa X=22→23 resta una spiegazione strutturale plausibile del canale X-LSB, non un risultato sulle permutazioni.

## Prossimo gate operativo

**WP1 resta aperto; WP2 è bloccato.** Non lanciare ancora `inspect_d1_checkpoint_architecture.py` né esperimenti permutation-only.

Il prossimo passo è un audit protocollo E0, non un training:
1. Separare in modo esplicito versione journal 2026 e preprint 2024; identificare per ciascuna le metriche e i risultati da replicare.
2. Confrontare lo schema del CSV storico (benigno `X=0` e attaccato `X=X_hat`) con il runner attuale. Verificare se si può ottenere una valutazione class-specific con un adapter project-side senza rifare tutti i 690 training.
3. Mappare l'entry point/cache MaleficNet e i prerequisiti per E0-B.
4. Definire E0-C: baseline rilevanti, split e budget comparabile e dichiarato.
5. Solo dopo l'audit stimare il minimo run pilota per E0-A/E0-B/E0-C. Non lanciare sweep lunghe finché il protocollo non è concordato.

**Go/no-go WP1:** la replica deve recuperare qualitativamente i risultati/il vantaggio rispetto alle baseline; discrepanze grandi vanno investigate. Solo un esito ragionevole sblocca WP2.
