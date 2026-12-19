# WP5A — risultati dell’oracolo pubblico e della baseline permutation-invariant

Data esecuzione: 19 dicembre 2026  
Stato: **PASS — full manifest, nessun detector appreso**

## Obiettivo

Quantificare il riferimento ottenibile con canonicalizer e codec pubblici, e fissare il limite di un detector che ignora completamente le coordinate dei tensori.

## Dataset e integrità

- Coorte: D1 GHRP STL10 candidata, 4.693 host; la ricostruzione resta internamente coerente ma non author-confirmed.
- Manifest WP4B: 187.720 coppie host-matched, 375.440 varianti ricostruibili.
- Split: train 131.440 coppie, validation 28.160, test 28.120.
- Test set: 703 host, 7.030 coppie per ciascuna capacità, quindi 7.030 esempi benigni e 7.030 stego per capacità.
- Verifiche full-manifest: 187.720/187.720 flag benigni e 187.720/187.720 decoding stego superati.
- Gruppo permutazioni: `S8 × S6 × S4 × S20`, ordine `N = 1.695.074.842.996.107.116.544.000.000`, `log2(N)=90.453407536344`.

Lo script è un evaluator read-only sul manifest: non carica checkpoint, non materializza varianti, non scrive pesi e non addestra modelli.

## Risultati sul test set

| Payload | q = 2^b/N | TPR support | FPR support | AUROC | AUPRC | TPR @ 1% FPR | TPR @ 0,1% FPR |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 bit | 3.86625996e-23 | 1,000000 | 0,000000 | 1,000000 | 1,000000 | 1,000000 | 1,000000 |
| 32 bit | 2.53379213e-18 | 1,000000 | 0,000000 | 1,000000 | 1,000000 | 1,000000 | 1,000000 |
| 64 bit | 1.08825543e-08 | 1,000000 | 0,000000 | 1,000000 | 1,000000 | 1,000000 | 1,000000 |
| 90 bit | 0.730315859 | 1,000000 | 0.737269 | 0.631366 | 0.575616 | 0.013693 | 0.001369 |

Il FPR empirico pari a zero per 16, 32 e 64 bit è un risultato sul campione finito di test, non una probabilità teorica esattamente nulla. I corrispondenti valori `q=2^b/N` sono piccoli ma positivi.

Per 90 bit il supporto stego occupa `q=0.730315859` dello spazio totale. Sul test set, il 73,7269% dei benigni cade nel supporto stego. L’oracolo può quindi accettare tutti gli stego, ma al prezzo di un FPR elevato. Con randomizzazione nella regione di supporto, il limite analitico diventa `TPR_max(α)=min(1, α/q)`: 1,3693% a FPR 1% e 0,1369% a FPR 0,1%.

## Baseline permutation-invariant

Il multiset globale dei bit-pattern `float32` è identico per benigno e stego all’interno di ogni coppia host-matched, perché le trasformazioni riordinano i parametri senza modificarne i valori. La baseline che dipende soltanto da questo invariante ha pertanto **AUROC=0,5 e AUPRC=0,5** sul dataset bilanciato. Per ottenere FPR `α` è necessario randomizzare i pareggi, con TPR attesa `α`. Non è un detector addestrato: è un limite esatto imposto dall’invariante e dal disegno appaiato.

## Interpretazione

Il risultato supporta una distinzione netta fra capacità del payload. A 16/32/64 bit, il supporto pubblico è estremamente piccolo e l’oracolo separa perfettamente le classi nel test finito. A 90 bit, la sovrapposizione con il supporto benigno diventa dominante e il vantaggio a FPR operativo basso si riduce drasticamente. Questo quantifica la parte di rilevabilità spiegabile dalla side-information pubblica esatta; non è una misura di un detector che debba apprendere il segnale dai soli tensori.

Il null benigno è una permutazione sintetica uniforme del gruppo function-preserving, non un campione di riordinamenti naturali prodotti da pipeline reali di training, esportazione o trasformazione. Le conclusioni vanno limitate a questo null e alla coorte D1 candidata.

## Provenienza e riproducibilità

- Protocollo: `docs/wp5a-oracle-and-invariant-baseline-protocol-2026-12-19.md`.
- Script: `scripts/diagnostics/evaluate_d1_wp5a_oracle_baselines.py`.
- Metrics CSV locale: `$HOME/mlsec-local/runs/wp5a_oracle_baselines_20261219/wp5a_oracle_baseline_metrics.csv`.
- Metrics CSV SHA-256: `6b797262d6251381bf30e836d49d0e3e7eea8ce8eccff561af5e7c9bb3e7041e`.
- WP4B pair CSV SHA-256: `8e9566ea1d0532d96126ced594259947d95d5a866c5c93d04feb87bf968dcfdf`.
- WP4B host CSV SHA-256: `545a3a159c11ac8cff3860746615ab6f9a5c6c12460d347794b35d597642902c`.
- Upstream Model X-Ray pinned reference: `a880e332f556fc71faf8d3753931005d5d019339` (non modificato).

## Decisione e passo successivo

WP5A è chiuso con PASS. WP5B può ora valutare detector position-sensitive che ricevono esclusivamente i tensori permutati in ordine nativo. Sono vietati come feature: rango, payload, ID host, ID coppia, seed, path, split e metadati di generazione. Fit e tuning restano su train/validation per host; il test set di 703 host resta intatto fino alla valutazione finale. WP5C, trasferimento da embedding value-changing, seguirà soltanto dopo WP5B.
