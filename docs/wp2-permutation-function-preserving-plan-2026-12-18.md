# WP2 — validazione di permutazioni function-preserving

Versione piano: v1.0, 18 dicembre 2026  
Stato: **ACTIVE UNDER REVISED SCOPE — target primario D1 small CNN**  
Research project: *Beyond Value-Based Neural Weight Steganalysis: Detectability of Permutation-Coded Payloads in Pretrained Checkpoints*

## 1. Scopo e perimetro

WP2 dimostra che è possibile cambiare l'ordinamento di unità/canali e i corrispondenti assi dei layer consumer senza alterare la funzione della rete. Non codifica payload e non addestra detector. Produce trasformazioni verificate e checkpoint appaiati da usare in WP3/WP4.

Domanda:
**Possiamo generare checkpoint con parametri riordinati (e non modificati nei valori) la cui funzione in inferenza rimane invariata entro una tolleranza numerica pre-registrata?**

Il punto non è soltanto che logits e accuracy siano simili: il multiset globale dei bit-pattern dei parametri deve rimanere identico e l'operazione inversa deve ricostruire esattamente lo state_dict originale.

## 2. P0 — audit architettura e checkpoint (completato sulla coorte candidata)

La precedente regola che subordinava ogni attività WP2 a un go positivo della replica Model X-Ray è superata dalla revisione dello scope del 19 dicembre 2026. Si procede sulla CNN small GHRP osservata nei checkpoint D1 candidati, senza dichiarare equivalenza alla popolazione author-side.

Audit completato sulla coorte locale:
1. 4.693 state_dict, tutti allineati ai path e con una sola firma parametrica.
2. Indici dei tensori: [0,3,6,9,11], 2.864 parametri float32.
3. Shape uniformi: Conv1 (8,3,5,5), Conv2 (6,8,5,5), Conv3 (4,6,2,2), FC1 (20,36), FC2 (10,20), con bias corrispondenti.
4. Nessun record non canonico; la discrepanza storica path dropout=0.5 vs chiavi state_dict resta non spiegata.
5. Un primo test su quattro rappresentanti ha superato 20/20 permutazioni con controlli esatti.

Il test esteso su 12 host è il gate tecnico attuale. La provenienza D1 resta candidata, non author-confirmed.
## 3. Schemi di permutazione

### P1 — MLP, una o più hidden layer (unit test algebraico)

Per una hidden layer con matrice entrante (W_i), bias (b_i) e layer consumer (W_{i+1}), per una permutazione (pi):

- (W_i' = P_pi W_i)
- (b_i' = P_pi b_i)
- (W_{i+1}' = W_{i+1}P_pi^	op)

La permutazione riordina le unità in uscita e in modo coordinato le dimensioni in ingresso del consumer. Tutti gli altri parametri restano invariati. P1 serve come primo test matematico/implementativo su MLP di controllo.

### P2 — CNN sequenziale D1 (target principale iniziale)

Per un layer Conv2d con output channels permutati:
- riordinare l'asse output-channel dei filtri e il bias;
- riordinare BatchNorm affine parameters e running statistics sullo stesso asse, se presente;
- riordinare l'asse input-channel di **ogni** consumer successivo;
- se la feature map viene flattenata prima di Linear, applicare la permutazione ai blocchi di feature spaziali corrispondenti a ciascun canale, rispettando esattamente la convenzione di flatten del modello.

Sono ammesse solo trasformazioni le cui dipendenze siano completamente mappate. Dropout/ReLU/pooling channel-wise sono compatibili in eval mode se non mescolano i canali.

### P3 — CNN residuale / ResNet (subordinato)

Le permutazioni devono essere coordinate attraverso entrambi i rami che confluiscono in una somma residuale. Una permutazione applicata a un solo ramo rompe l'allineamento. Gli shortcut identity, projection shortcut, BatchNorm e tutti i consumer devono essere inclusi nello stesso grafo di dipendenze.

P3 sarà implementato solo dopo una specifica graph-level della rete osservata; non tentare una permutazione locale su un modulo isolato in presenza di skip-add.

## 4. Protocollo di validazione

Per ogni checkpoint host:
1. Caricare il modello in `eval()`, FP32, CPU; salvare il suo SHA256 e il digest canonicalizzato dello state_dict.
2. Usare un batch fisso di input reali quando disponibili (STL10 validation/test), più un batch sintetico deterministico per il test strutturale.
3. Registrare logits originali, predizioni e accuracy sullo stesso input.
4. Applicare una permutazione generata da PCG64 con seed registrato; conservare esplicitamente (pi) e (pi^{-1}).
5. Verificare logits e predizioni sul medesimo input.
6. Verificare invarianti dello state_dict: medesime chiavi, shape e dtype; medesimo numero di elementi; multiset globale identico dei bit-pattern dei parametri/buffer float (hash dei uint32 bit reinterpretati, non confronto numerico con tolleranza).
7. Applicare (pi^{-1}) e verificare che lo state_dict originale sia ricostruito byte-per-byte.
8. Scrivere un nuovo checkpoint in una directory immutabile; non sovrascrivere l'host originale.

Tolleranza numerica iniziale FP32:
- `torch.testing.assert_close(logits_perm, logits_orig, rtol=1e-5, atol=1e-6)`.
- argmax/predicted class identici per tutti gli input del test.
- task accuracy identica.
La soglia è un gate iniziale, da validare contro il rumore numerico della specifica architettura; non allargarla dopo aver visto i risultati senza una motivazione pre-registrata. La permutazione e il suo inverso devono comunque preservare esattamente i bit dei parametri.

La verifica FP16/BF16 è secondaria e non blocca il primo P2 FP32, salvo che la rete originale sia nativamente salvata in tali formati.

## 5. Campione e disegno pilota

Dopo P0:
- pilot su 12 host checkpoint (2 per ciascuna combinazione root `hyp_fix/hyp_rand` × split GHRP train/validation/test), sempre all'epoch 50;
- 5 seed di permutazione indipendenti per ciascun host e layer target;
- nessuna variante dello stesso host può essere trattata come osservazione indipendente;
- mantenere root, trial path, split GHRP, checkpoint epoch, original hash e seed permutation nel manifest.

Se il pilot passa, valutare un'espansione a 50–100 host per misurare stabilità tra checkpoint. Il numero finale sarà deciso sulla base del costo e dell'eterogeneità architetturale osservata, non anticipato.

## 6. Gate di accettazione WP2

Un host/permutation passa solo se:
- architettura e tutte le dipendenze producer/consumer sono mappate;
- nessuna chiave, shape, dtype o numero di elementi cambia;
- multiset globale dei bit-pattern è identico;
- logits soddisfano la tolleranza FP32 registrata;
- predizioni e task accuracy sono identiche sul test fisso;
- inverse permutation ricostruisce lo state_dict originale byte-per-byte;
- l'artefatto trasformato è separato e hashato.

Se il controllo multiset o round-trip fallisce, l'implementazione è errata. Se la funzione non è invariata, la trasformazione non entra in WP4 come benign permutation.

## 7. Rapporti con le altre WP

- WP2: dimostra la validità della trasformazione e crea i primi checkpoint benignamente permutati.
- WP3: confronta gli ordinamenti nativi con uniformità e dipendenza contenuto-posizione.
- WP4: crea coppie benign-permuted vs permutation-coded payload, appaiate per host e side-information.
- WP5: misura detector invarianti, detector permutation-specific e transfer dei detector value-based.
- WP6: sviluppa formalmente support-gap e limiti di rilevabilità.

## 8. Vincoli permanenti

- Il parametro numerico non deve essere modificato, quantizzato o perturbato: soltanto le posizioni dei neuroni/canali e gli assi consumer corrispondenti cambiano.
- Non usare lo stesso host in train e test del detector; tutte le sue varianti restano nello stesso split.
- Non confondere rilevabilità della permutazione con rilevabilità del payload.
- Nessun detector va addestrato in WP2.
- Non usare un canonicalizer privato per creare negativi che poi sono valutati usando la stessa chiave senza controllare side-information e leakage.
- Original checkpoints e upstream Model X-Ray restano immutati; ogni variante è un nuovo artefatto project-owned con provenienza e hash.

## 9. Revisione dello scope — 19 dicembre 2026

La precedente dipendenza formale da un WP1 Model X-Ray positivo è superata dalla revisione esplicita in docs/scope-revision-original-research-2026-12-19.md. WP1 è chiuso con limitazioni documentate; WP2 è attivo sulla CNN small GHRP D1 candidata.

La validazione iniziale ha superato 20/20 controlli su quattro rappresentanti. Il passaggio tecnico successivo è definito in docs/wp2-expanded-d1-permutation-validation-protocol-2026-12-19.md: 12 host x 5 seed x 5 trasformazioni = 300 controlli. La validazione estesa precede la generazione del benchmark WP4. MLP e ResNet sono rinviate come estensioni.

## 10. Esito finale del gate WP2 — 19 dicembre 2026

La validazione estesa è stata eseguita su 12 host × 5 seed × 5 trasformazioni: **300/300 PASS, zero failure**. Per tutti i casi sono passati logits allclose (errore assoluto massimo riportato 2.3841858e-6; ATOL=1e-5, RTOL=1e-4), classi argmax identiche, schema parametri invariato, multiset globale dei bit-pattern float32 invariato e inverse round-trip byte-exact.

Report: `reports/d1-expanded-function-preserving-validation-results-2026-12-19.md`. Questo chiude il gate dell'operatore per la CNN small D1 candidata nel campione stratificato selezionato. Non è un test di rilevabilità e non copre tutti i 4.693 host né architetture MLP/ResNet. WP3/H1 è il successivo esperimento.
