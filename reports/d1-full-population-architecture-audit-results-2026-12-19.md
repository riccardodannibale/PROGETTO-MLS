# D1 — esito dell'audit architetturale sull'intera popolazione

Data: 19 dicembre 2026  
Dataset: stl10/dataset.pt  
Upstream pinned: Model X-Ray a880e332f556fc71faf8d3753931005d5d019339; GHRP efccaf3fc2e15dc55788f132d2341861be13312e

## Output osservato

L'utente ha eseguito la versione corretta di scripts/diagnostics/audit_d1_checkpoint_architecture_full_population.py.

Riepilogo:
- trainset: 3.286 paths / 3.286 state_dict;
- valset: 704 / 704;
- testset: 703 / 703;
- totale: 4.693 record;
- path/state_dict alignment warnings: 0;
- unique full state_dict signatures: 1;
- noncanonical records: 0.

Tutti e quattro i gruppi (radice fixed/random × dropout 0/0.5) hanno:
- parameter indices: (0, 3, 6, 9, 11);
- parameter_numel: 2.864;
- identiche chiavi, shape e dtype:
  - module_list.0.weight (8,3,5,5), bias (8,);
  - module_list.3.weight (6,8,5,5), bias (6,);
  - module_list.6.weight (4,6,2,2), bias (4,);
  - module_list.9.weight (20,36), bias (20,);
  - module_list.11.weight (10,20), bias (10,);
- tutti i parametri sono torch.float32.

Conteggi gruppo:
| Radice | path dropout | record |
|---|---:|---:|
| hyp_fix | 0 | 1.185 |
| hyp_fix | 0.5 | 1.155 |
| hyp_rand | 0 | 1.184 |
| hyp_rand | 0.5 | 1.169 |
| **Totale** | | **4.693** |

I quattro params.json rappresentativi confermano che model::dropout è rispettivamente 0 o 0.5 come indicato nel path.

## Conclusione consentita

L'intera popolazione memorizzata in stl10/dataset.pt ha una singola firma parametrica canonica: tutti i 4.693 record contengono esattamente i cinque tensori parametrizzati attesi agli indici [0,3,6,9,11], per 2.864 valori float32.

Questa evidenza risolve il rischio operativo per la vectorizzazione: la lista di indici usata nella cache locale seleziona gli stessi parametri con le stesse shape per tutta la coorte, inclusi i record con path model::dropout=0.5. Non ci sono record non canonici.

Resta una discrepanza storica tra la definizione CNN GHRP pubblicata, che condizionalmente inserisce nn.Dropout nella ModuleList, e le chiavi serializzate nei checkpoint per cui il path/params riporta dropout=0.5. I checkpoint e i params.json osservati sono evidenza diretta della struttura salvata, ma non identificano la versione del codice usata durante il training. Non attribuire una causa senza ulteriore provenienza storica. Per permutazioni in eval mode, la presenza/assenza di dropout non modifica la funzione perché un modulo Dropout in eval è un'identità; tuttavia il controllo di forward equivalence va eseguito sulla struttura parametrica osservata.

## Prossimo step WP2

È stato aggiunto scripts/diagnostics/test_d1_function_preserving_permutations.py. Il test costruisce una CNN compatibile con le chiavi effettivamente salvate e verifica quattro simmetrie indipendenti più una permutazione combinata:
- canali Conv1: riordino output Conv1, bias e input-channel di Conv2;
- canali Conv2: riordino output Conv2, bias e input-channel di Conv3;
- canali Conv3: riordino output Conv3, bias e blocchi di nove colonne FC1 (flatten NCHW, 3×3 per canale);
- neuroni FC1: riordino righe/bias FC1 e colonne FC2;
- combinazione di tutte le quattro permutazioni.

Per ogni combinazione testa un modello per ciascuno dei quattro gruppi, in eval mode su input sintetici riproducibili, con tolleranze numeriche dichiarate. Non esegue training e non scrive checkpoint.

WP2 può passare dalla fase di blocco a quella di validazione metodologica non-training. L'esperimento scientifico su tutta la coorte verrà dopo il superamento del test funzionale e la scrittura del protocollo.
