# WP2 — validazione di permutazioni function-preserving

Versione piano: v1.0, 18 dicembre 2026  
Stato: **BLOCKED — pending WP1 E0 go/no-go**  
Research project: *Beyond Value-Based Neural Weight Steganalysis: Detectability of Permutation-Coded Payloads in Pretrained Checkpoints*

## 1. Scopo e perimetro

WP2 dimostra che è possibile cambiare l'ordinamento di unità/canali e i corrispondenti assi dei layer consumer senza alterare la funzione della rete. Non codifica payload e non addestra detector. Produce trasformazioni verificate e checkpoint appaiati da usare in WP3/WP4.

Domanda:
**Possiamo generare checkpoint con parametri riordinati (e non modificati nei valori) la cui funzione in inferenza rimane invariata entro una tolleranza numerica pre-registrata?**

Il punto non è soltanto che logits e accuracy siano simili: il multiset globale dei bit-pattern dei parametri deve rimanere identico e l'operazione inversa deve ricostruire esattamente lo state_dict originale.

## 2. P0 — audit architettura e checkpoint (solo dopo il go WP1)

Prima di implementare la permutazione:
1. Ispezionare un checkpoint reale D1 all'epoch 50 e il relativo `result.json`.
2. Identificare `model::type`, `channels_in`, input shape, attivazioni, ordine dei moduli, stato BatchNorm e tutte le connessioni producer/consumer.
3. Mappare le chiavi e shape dello state_dict alle istanze reali del modello.
4. Verificare che il checkpoint file locale corrisponda alla trial path del candidato GHRP e registrare SHA256.
5. Identificare se la feature vector list GHRP `[(0,conv2d),(3,conv2d),(6,conv2d),(9,fc),(11,fc)]` è un indice di estrazione, non assumere che gli indici siano direttamente le posizioni dei moduli PyTorch.

P0 è read-only: non scrive checkpoint, non applica trasformazioni, non addestra e non sovrascrive nulla. **Non eseguirlo prima del go/no-go positivo di WP1**; la sua sola presenza nel repository è preparatoria.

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
