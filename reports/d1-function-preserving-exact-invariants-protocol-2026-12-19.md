# D1 — controlli esatti aggiunti al test function-preserving

Data: 19 dicembre 2026  
Test precedente: 20/20 logits allclose su quattro modelli rappresentativi

La prima esecuzione ha verificato l'equivalenza delle uscite in eval mode per cinque permutazioni su quattro modelli. Il piano WP2 richiede ulteriori controlli che quella versione non implementava.

È stata aggiornata scripts/diagnostics/test_d1_function_preserving_permutations.py per aggiungere, per ciascuna delle 20 trasformazioni:
1. schema identico: stesse chiavi, shape, dtype e numero elementi;
2. identità esatta del multinsieme globale dei bit-pattern float32: riinterpreta i parametri come uint32, ordina tutti i pattern e confronta SHA256;
3. applicazione delle permutazioni inverse e verifica byte-per-byte di tutti i tensori nello state_dict originale;
4. stessa verifica logits allclose entro ATOL=1e-5, RTOL=1e-4;
5. identità esatta delle classi argmax.

Questa è una seconda validazione implementativa. Resta un test rappresentativo su quattro checkpoint e input sintetici, non un esperimento di rilevabilità e non un completamento WP2. Il gate formale WP1 rimane aperto; per eseguire il test preparatorio non è necessario addestrare modelli o creare nuovi artefatti pesanti.
