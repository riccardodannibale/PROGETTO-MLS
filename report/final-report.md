# Beyond Value-Based Neural Weight Steganalysis: Detectability of Permutation-Coded Payloads in Pretrained Checkpoints

**Relazione finale — Machine Learning and Security**  
**Data:** 19 dicembre 2026  
**Ambito sperimentale:** CNN small GHRP STL10, coorte candidata D1 (4.693 checkpoint; 2.864 parametri per checkpoint)

---

## Abstract

La steganografia nei pesi di reti neurali è stata studiata soprattutto come modifica dei valori numerici dei parametri: un payload viene inserito nei bit dei pesi, cercando di preservare la funzione della rete. Questo lavoro studia un canale differente: la codifica del payload esclusivamente nell'ordinamento dei neuroni nascosti, applicando permutazioni che preservano la funzione della rete e il multinsieme esatto dei valori dei pesi. La domanda centrale è quanto tale canale sia rilevabile rispetto a permutazioni benigne function-preserving e quanto un detector few-shot addestrato su un canale value-changing possa trasferire al canale permutation-only.

Il progetto definisce per una CNN GHRP STL10 un gruppo di simmetria parametrica \(G=S_8\times S_6\times S_4\times S_{20}\), di ordine \(N=8!6!4!20!\approx1,6951\times10^{27}\), equivalente a 90,4534 bit di ordinamento. Un canonicalizer pubblico e content-only assegna un rappresentante canonico a ciascuna orbita; un codec affine pubblico mappa payload da 16, 32, 64 o 90 bit in sottoinsiemi dello spazio dei ranghi. Il benchmark contiene 187.720 coppie host-matched benign/stego, costruite su 4.693 checkpoint candidati e suddivise per host in train, validation e test.

La parte teorica caratterizza il support gap: se i ranghi benigni sono uniformi su \(N\) permutazioni e i ranghi stego sono uniformi su un supporto pubblico di cardinalità \(M=2^b\), allora \(q=M/N\) ed il miglior detector basato sul supporto soddisfa \(\mathrm{TPR}_{\max}(\alpha)=\min(1,\alpha/q)\). La baseline che ignora completamente le coordinate dei parametri è invece indistinguibile per costruzione, perché le permutazioni preservano il multinsieme dei bit-pattern float32.

Gli esperimenti confermano quattro risultati principali. Primo, la posizione nativa dei neuroni è predicibile cross-host da descrittori content-only in tutti gli otto test pre-registrati di WP3. Secondo, il support oracle pubblico separa perfettamente le classi nel test finito a 16/32/64 bit, ma il vantaggio si riduce fortemente a 90 bit a causa della grande sovrapposizione di supporto. Terzo, un detector lineare position-sensitive sui 2.864 valori ordinati ottiene AUROC test 0,7815 a 16 bit e 0,7278 a 32 bit, mentre resta al caso a 64/90 bit. Quarto, tre detector OSL Siamese few-shot addestrati su X-LSB value-changing non trasferiscono in modo utile al task permutation-only: i detector X=8 e X=23 imparano bene il task sorgente (AUROC test 0,8643–0,9464), ma tutte le metriche target restano circa 0,5.

Il risultato complessivo mostra che rilevare cambiamenti nei valori dei pesi e rilevare payload codificati soltanto nell'ordine sono problemi distinti. Le conclusioni sono circoscritte alla CNN small D1 candidata, al codec pubblico, al supporto few-shot 3+3, al payload sorgente sintetico-inerto e al null benign uniforme sintetico; non costituiscono una replica paper-faithful di Model X-Ray e non dimostrano l'impossibilità generale del transfer o la rilevabilità rispetto a riordinamenti naturali osservati in pipeline reali.

**Parole chiave:** neural weight steganalysis; permutation symmetry; function-preserving transformations; support gap; few-shot detection; pretrained checkpoints.

## 1. Introduzione

I repository di modelli pre-addestrati sono diventati un punto di distribuzione di componenti software riutilizzabili. Un checkpoint contiene tensori numerici che determinano il comportamento della rete, ma tali tensori possono anche fungere da contenitore per informazioni estranee al compito di apprendimento. Lavori come MaleficNet hanno mostrato che è possibile incorporare payload nei parametri di reti profonde tramite modifiche distribuite dei valori, mantenendo sostanzialmente invariata la prestazione del modello [1]. Più recentemente, Model X-Ray ha proposto una pipeline di steganalisi few-shot basata su una rappresentazione d'immagine dei pesi e su un detector Siamese, con l'obiettivo di rilevare payload inseriti nei valori dei parametri [2].

Questo progetto considera una domanda complementare: **un payload può essere codificato non modificando i valori dei pesi, ma soltanto scegliendo una particolare permutazione di neuroni funzionalmente equivalenti?** In una rete feed-forward, i neuroni nascosti non possiedono un'identità semantica intrinseca legata al loro indice nel tensore. Una permutazione delle unità di un layer, accompagnata dalla corrispondente permutazione degli assi di input del layer successivo, lascia invariata la funzione rappresentata. Queste simmetrie del parameter space sono note nella letteratura sulla geometria dei paesaggi di loss e sulle rappresentazioni equivarianti dei pesi [3–5].

Se tutte le permutazioni considerate preservano la funzione, un confronto tra checkpoint originale e checkpoint permutato non è sufficiente per valutare la steganalisi. Il controllo negativo rilevante è una **permutazione benigna function-preserving** applicata allo stesso host. Il detector deve quindi distinguere due modi diversi di scegliere un riordinamento, non semplicemente rilevare che un riordinamento è avvenuto.

La domanda di ricerca è:

> Quanto sono rilevabili payload codificati soltanto nell'ordinamento dei neuroni in checkpoint pre-addestrati rispetto a permutazioni benigne function-preserving host-matched, e in quali regimi di side-information un detector few-shot addestrato su embedding che modificano i valori generalizza a questo canale?

Il contributo del progetto è articolato in quattro parti:

1. una costruzione verificabile di permutazioni function-preserving per la CNN small GHRP STL10;
2. un audit della dipendenza tra contenuto dei neuroni e posizione nativa;
3. un benchmark appaiato benign/stego con canonicalizer e codec pubblici, comprensivo di un limite teorico di support membership;
4. una valutazione comparativa tra oracle pubblico, detector position-sensitive e trasferimento few-shot da un canale value-changing.

La replica di Model X-Ray è stata chiusa con limitazioni e non è presentata come riuscita. Il progetto usa la relativa implementazione OSL Siamese soltanto per un esperimento di trasferimento controllato con payload sintetico e inerte, non come replica paper-faithful del lavoro originale.

## 2. Contesto e concetti

### 2.1 Steganografia nei valori dei pesi

Nei canali value-changing, l'encoder modifica alcuni bit o valori dei parametri per rappresentare un messaggio. La robustezza e la rilevabilità dipendono dalla distribuzione dei pesi, dalla capacità del payload, dalla codifica e dal detector. MaleficNet combina spread-spectrum channel coding e correzione d'errore per inserire payload nei parametri di reti profonde [1]. Model X-Ray affronta il problema con una rappresentazione Grayscale-Fourpart dei pesi e una rete few-shot Siamese [2]. Questi approcci assumono che l'operazione steganografica lasci un'impronta nei valori o nella loro rappresentazione ordinata.

### 2.2 Simmetrie di permutazione

Sia \(f_\theta\) la funzione rappresentata da una rete con parametri \(\theta\). Per una permutazione \(\pi\) delle unità di un layer nascosto, si permutano insieme i pesi entranti, i bias e le connessioni uscenti corrispondenti. L'operazione cambia la rappresentazione parametrica, ma non la funzione:

\[
 f_{\pi\cdot\theta}(x)=f_\theta(x)\quad\text{per ogni input }x.
\]

Per reti con più layer nascosti, le permutazioni indipendenti formano un prodotto diretto di gruppi simmetrici. La letteratura ha studiato queste equivalenze come simmetrie del parameter space e come sorgente di minimi e regioni equivalenti nel loss landscape [3,4]. In parallelo, le architetture permutation-equivariant per elaborare pesi di reti neurali incorporano esplicitamente l'assenza di un ordinamento canonico dei neuroni [5].

## 3. Modello formale del canale permutation-only

### 3.1 Gruppo di trasformazioni

Nella coorte D1, i layer nascosti considerati hanno larghezze 8, 6, 4 e 20. Il gruppo di permutazioni function-preserving usato nel benchmark è quindi

\[
G=S_8\times S_6\times S_4\times S_{20},
\]

con cardinalità

\[
N=|G|=8!\,6!\,4!\,20!
 =1.695.074.842.996.107.116.544.000.000,
\]

\[
\log_2N=90,4534075363\text{ bit}.
\]

Il gruppo è finito e ogni elemento descrive una scelta di ordinamento delle unità nascoste. Le trasformazioni sono applicate coerentemente a pesi entranti, bias e assi consumer corrispondenti. I valori dei parametri non sono alterati.

### 3.2 Canonicalizer pubblico

Per ogni unità nascosta si costruisce una firma content-only dalla concatenazione dei pesi entranti ordinati, dei pesi uscenti del consumer ordinati e del bias. Le unità vengono ordinate lessicograficamente secondo tale firma. Non si usano l'indice nativo, l'identità dell'host, il path o metadati di generazione come criterio di spareggio. Nell'intera coorte D1 non sono state trovate firme duplicate: il canonicalizer ha prodotto un rappresentante univoco per ciascun host.

Indicando con \(c(\theta)\) il rappresentante canonico, ogni checkpoint nell'orbita di \(\theta\) può essere descritto da un rango \(r\in\{0,\ldots,N-1\}\) rispetto a un ordinamento deterministico del gruppo. Il canonicalizer e il codec sono pubblici nel regime di side-information studiato in WP4/WP5A.

### 3.3 Codifica affine

Per un payload intero \(p\in\{0,\ldots,2^b-1\}\), il rango stego è generato da

\[
r=(A p+C)\bmod N,
\]

con \(A=1.000.000.007\), \(C=618.969.518.006.751.506.611.383.279\) e \(\gcd(A,N)=1\). Poiché \(A\) è invertibile modulo \(N\), la mappa è iniettiva sull'intervallo dei payload considerati: i \(M=2^b\) messaggi corrispondono a \(M\) ranghi distinti. Il supporto stego pubblico è

\[
S_b=\{(Ap+C)\bmod N:0\leq p<2^b\},\qquad |S_b|=M=2^b.
\]

### 3.4 Ipotesi sulle classi

Nel benchmark teorico ed empirico:

- **benigno:** il rango è campionato uniformemente da tutti gli \(N\) elementi di \(G\);
- **stego:** il rango è campionato uniformemente dal supporto pubblico \(S_b\), di cardinalità \(M=2^b\).

La coppia benign/stego è costruita a partire dallo stesso host canonico. Il null benign è dunque una permutazione uniforme sintetica nel gruppo function-preserving. Non è una distribuzione empirica di riordinamenti prodotti da training, esportazione, pruning o pipeline di deployment.

## 4. Limite teorico: support gap e ROC oracle

Definiamo

\[
q=\frac{M}{N}=\frac{2^b}{N}.
\]

La quantità \(q\) è la frazione dello spazio dei ranghi benigni che appartiene al supporto stego pubblico.

**Teorema 1 — limite di support membership.** Sia \(P_B\) la distribuzione uniforme su \(G\) e sia \(P_S\) la distribuzione uniforme sul sottoinsieme pubblico \(S_b\), con \(|S_b|=M\). Per qualunque detector, anche randomizzato, con false-positive rate non superiore ad \(\alpha\), il true-positive rate soddisfa

\[
\boxed{\operatorname{TPR}_{\max}(\alpha)=\min\left(1,\frac{\alpha}{q}\right)}.
\]

**Dimostrazione.** Per ogni rango \(r\), la likelihood ratio è

\[
\Lambda(r)=\frac{P_S(r)}{P_B(r)}=
\begin{cases}
N/M=1/q,&r\in S_b,\\
0,&r\notin S_b.
\end{cases}
\]

Per il lemma di Neyman–Pearson, una regione di accettazione ottima ordina prima gli elementi del supporto \(S_b\). Per un detector qualsiasi con regione di accettazione \(A\),

\[
\operatorname{TPR}=P_S(A)=\frac{P_B(A\cap S_b)}{q}
\leq\frac{P_B(A)}{q}\leq\frac{\alpha}{q}.
\]

Inoltre la TPR non può superare 1. Il limite è raggiungibile: se \(\alpha\leq q\), si randomizza all'interno di \(S_b\) per accettare una frazione \(\alpha/q\) dei casi stego; se \(\alpha\geq q\), si accetta tutto \(S_b\), ottenendo TPR 1 e FPR \(q\leq\alpha\). Ne segue la formula. \(\square\)

Il teorema è un riferimento per un detector che conosce canonicalizer e codec pubblici e può calcolare l'appartenenza al supporto. Non è la prestazione di un modello appreso dai soli pesi. La ROC ottima cresce linearmente con pendenza \(1/q\) fino al punto \((q,1)\), poi rimane a TPR 1.

### 4.1 Regime di capacità

| Payload \(b\) | \(q=2^b/N\) | TPR max @ FPR 1% | TPR max @ FPR 0,1% |
|---:|---:|---:|---:|
| 16 bit | 3,8663e-23 | 100% | 100% |
| 32 bit | 2,5338e-18 | 100% | 100% |
| 64 bit | 1,0883e-8 | 100% | 100% |
| 90 bit | 0,7303159 | 1,3693% | 0,1369% |

A 16/32/64 bit il supporto stego è una frazione estremamente piccola dello spazio benigno: un detector con side-information pubblica esatta può operare a FPR molto basso mantenendo TPR teorica pari a 1. A 90 bit il supporto occupa circa il 73,03% dello spazio; il solo vincolo di support membership non permette un TPR elevato a FPR molto basso. Il risultato non è paradossale: aumentando la capacità ci si avvicina al limite intero dello spazio disponibile, riducendo la rarità del supporto stego.

### 4.2 Limite di una rappresentazione permutation-invariant

Sia \(\phi(\theta)\) una rappresentazione che dipende soltanto dal multinsieme dei valori dei parametri, ignorando le coordinate e l'ordine. Per ogni permutazione \(g\in G\),

\[
\phi(g\cdot\theta)=\phi(\theta).
\]

Poiché benign e stego sono entrambi ottenuti riordinando lo stesso host e nessun valore è modificato, i due membri di ogni coppia appaiata hanno esattamente la stessa rappresentazione \(\phi\). Un detector che usa soltanto tale rappresentazione assegna score uguali ai due membri della coppia: con classi bilanciate, AUROC e AUPRC sono 0,5. Per ottenere un FPR \(\alpha\) occorre randomizzare i pareggi, ottenendo TPR attesa \(\alpha\). Questo è un limite per la famiglia di rappresentazioni invarianti considerate, non per ogni possibile detector.

### 4.3 Regime con supporto segreto: estensione teorica

Il limite precedente presuppone che il supporto \(S_b\) sia noto. Se invece una chiave indipendente selezionasse uniformemente un sottoinsieme di cardinalità \(M\) tra tutti i sottoinsiemi di \(G\), la distribuzione marginale dello stego sarebbe uniforme:

\[
P_S(r)=\mathbb{E}_{S_b}\left[\frac{\mathbf{1}[r\in S_b]}{M}\right]
=\frac{M/N}{M}=\frac{1}{N}=P_B(r).
\]

In questo modello ideale, senza accesso alla chiave, benign e stego sono statisticamente indistinguibili. È un risultato condizionale sul modello di chiave e non un esperimento del progetto: WP5 non ha valutato un canonicalizer segreto né dimostrato che una concreta implementazione keyed generi sottoinsiemi uniformi.

## 5. Materiali e metodi

### 5.1 Coorte D1 e provenienza

La coorte primaria deriva dai model zoo GHRP STL10 del dataset Model Zoos [6]. La migliore ricostruzione disponibile del dataset D1 del lavoro Model X-Ray usa le root `hyp_fix` e `hyp_rand`, un checkpoint finale a epoch 50 per trial e il filtro GHRP con soglia 5. La coorte risultante contiene 4.693 state_dict, ciascuno con 2.864 valori float32. La ricostruzione è internamente coerente e validata con i relativi manifest, ma **non è author-confirmed**: il builder originale del file `stl10/dataset.pt` non è disponibile nel checkout pubblico fissato e non è possibile certificare che le root/epoche scelte coincidano esattamente con quelle usate dagli autori.

La separazione dei trial GHRP è mantenuta host-disjoint: 3.286 host train, 704 validation e 703 test. Gli hash principali sono:

- `dataset.pt`: SHA-256 `3f0905ad6f9bb7348bea2abe9a09fcae324e0976f99006c5ef9c8b5256f9c0b5`;
- `weights.npy`: SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.

I tensori della CNN candidata hanno una firma parametrica uniforme: tre layer convoluzionali con 8, 6 e 4 canali, seguiti dal layer fully connected nascosto con 20 unità. Da qui deriva il gruppo \(S_8\times S_6\times S_4\times S_{20}\).

### 5.2 Validazione function-preserving (WP2)

La trasformazione permuta un layer nascosto e applica la permutazione inversa/coerente all'asse consumer corrispondente. La verifica estesa usa 12 host selezionati deterministicamente, stratificati per due root, tre split e due livelli di path-dropout; cinque seed per host e cinque trasformazioni per seed producono 300 controlli. Tutti i test sono eseguiti CPU FP32 in `eval()` con input sintetici deterministici.

I gate per ogni trasformazione sono: logits allclose (ATOL 1e-5, RTOL 1e-4), classi argmax identiche, schema/shape/dtype invariati, multinsieme globale dei bit-pattern float32 identico e round-trip tramite inversa byte-exact.

### 5.3 Audit dell'ordine nativo (WP3/H1)

Per i quattro layer hidden si predice l'indice nativo a partire da firme content-only che concatenano pesi entranti ordinati, pesi uscenti del consumer ordinati e bias. Si confrontano Logistic Regression e HistGradientBoosting; la baseline casuale è \(1/w\), con \(w\) larghezza del layer. Il fit è cross-host, il test usa host mai visti. Il null deriva da 1.000 permutazioni delle etichette di posizione entro ciascun host; si applica correzione di Holm su otto test primari.

### 5.4 Benchmark benign/stego (WP4)

WP4A applica il canonicalizer pubblico a tutti i 4.693 host e ne verifica l'equivarianza rispetto a cinque permutazioni per host. WP4B costruisce 10 coppie per host e per capacità (16/32/64/90 bit), per un totale di 187.720 coppie e 375.440 varianti ricostruibili. WP4C materializza in memoria un campione di 144 coppie (288 varianti) su 12 host e verifica recupero del rango, decoding, canonical round-trip, schema, multinsieme bitwise, logits e classi. Le varianti non vengono divise tra split differenti: lo split è sempre per host.

### 5.5 Detector (WP5)

**WP5A — oracle pubblico e baseline invariant.** Si valuta l'appartenenza al supporto stego su tutto il manifest, senza addestrare un modello. La baseline invariant usa il fatto che il multinsieme dei bit-pattern float32 è identico nei due membri della coppia.

**WP5B — detector position-sensitive.** Per ogni capacità si addestra un classificatore logistico lineare con SGD, L2, tre epoche e StandardScaler stimato soltanto sul train. L'input è il vettore ordinato dei 2.864 valori float32. Rango, payload, ID, path, seed, split e metadati sono esclusi dalle feature. Il test comprende 703 host, 7.030 coppie per capacità.

**WP5C — transfer few-shot.** Tre modelli OSL Siamese distinti vengono addestrati nel source domain X-LSB con severità 1, 8 e 23, payload E1-A sintetico e inerte, supporto few-shot di tre host clean e tre host value-changed scelti dal solo train. I readout centroid e 1-NN sono fissati prima della valutazione. Nel target il modello vede soltanto la rappresentazione GF raw del checkpoint permutation-only a \(x=0\), senza rank, payload, canonicalizer, ID host/pair o metadata. Per ciascun detector vengono valutate 8.436 coppie target (703 host × quattro capacità × tre repliche), pari a 16.872 varianti.

Le metriche primarie sono AUROC e AUPRC. I TPR@FPR per WP5B/WP5C sono punti descrittivi della ROC test, non soglie calibrate su validation. Gli script calcolano bootstrap cluster per host (500 repliche in WP5B/WP5C), ma i valori numerici degli intervalli non sono riportati qui perché non erano presenti nel log console condiviso; i CSV locali restano la fonte quantitativa completa.

## 6. Risultati

### 6.1 WP2 — preservazione della funzione

| Verifica | Esito |
|---|---:|
| Controlli totali | 300/300 |
| Logits allclose | 300/300 |
| Classi argmax identiche | 300/300 |
| Schema invariato | 300/300 |
| Multinsieme bit-pattern float32 identico | 300/300 |
| Inversa byte-exact | 300/300 |
| Errore assoluto massimo logits | \(2,3842\times10^{-6}\) |

Il gate dell'operatore è superato per il campione stratificato della CNN small D1. Non è una verifica esaustiva di tutti i 4.693 host o di tutte le permutazioni possibili.

### 6.2 WP3/H1 — predicibilità cross-host della posizione

| Layer | Probe | Test top-1 | Chance | IC 95% bootstrap host |
|---|---|---:|---:|---:|
| conv1 (8) | Logistic | 0,2043 | 0,1250 | [0,1876; 0,2216] |
| conv1 (8) | HistGB | 0,2621 | 0,1250 | [0,2425; 0,2831] |
| conv2 (6) | Logistic | 0,2477 | 0,1667 | [0,2319; 0,2646] |
| conv2 (6) | HistGB | 0,2888 | 0,1667 | [0,2700; 0,3094] |
| conv3 (4) | Logistic | 0,3499 | 0,2500 | [0,3307; 0,3684] |
| conv3 (4) | HistGB | 0,3748 | 0,2500 | [0,3524; 0,3962] |
| fc1 (20) | Logistic | 0,0896 | 0,0500 | [0,0828; 0,0967] |
| fc1 (20) | HistGB | 0,1963 | 0,0500 | [0,1762; 0,2159] |

Tutti gli otto p-value empirici sono 0,000999; il valore aggiustato di Holm è 0,007992. H1 riceve supporto positivo: la posizione nativa è predicibile sopra chance dalla firma content-only per tutti e quattro i layer e per entrambi i probe. Il risultato non implica la ricostruzione completa dell'ordine né, da solo, la detection steganografica.

### 6.3 WP4 — canonicalizer e benchmark

| Verifica | Risultato |
|---|---:|
| Host canonicalizzati WP4A | 4.693/4.693 |
| Firme duplicate / tie | 0 / 0 |
| Controlli di equivarianza WP4A | 23.465/23.465 |
| Coppie appaiate WP4B | 187.720 |
| Varianti ricostruibili WP4B | 375.440 |
| Rank recovery WP4C | 288/288 |
| Decoding/support check WP4C | 288/288 |
| Logits e classi invariati WP4C | 288/288 |

Il manifest è composto da 46.930 coppie per ciascuna capacità, suddivise per host in 32.860 train, 7.040 validation e 7.030 test. WP4C valida 288 varianti campionate; non testa ogni variante del manifest.

### 6.4 WP5A — oracle pubblico

| Payload | q | AUROC | AUPRC | FPR support empirico | TPR @ FPR 1% | TPR @ FPR 0,1% |
|---:|---:|---:|---:|---:|---:|---:|
| 16 bit | 3,8663e-23 | 1,0000 | 1,0000 | 0,0000 | 1,0000 | 1,0000 |
| 32 bit | 2,5338e-18 | 1,0000 | 1,0000 | 0,0000 | 1,0000 | 1,0000 |
| 64 bit | 1,0883e-8 | 1,0000 | 1,0000 | 0,0000 | 1,0000 | 1,0000 |
| 90 bit | 0,7303159 | 0,6314 | 0,5756 | 0,737269 | 0,013693 | 0,001369 |

Il FPR empirico nullo a 16/32/64 bit è limitato ai 7.030 esempi benigni per capacità del test set; non è una probabilità teorica esattamente zero. A 90 bit, la sovrapposizione di supporto è alta e il limite oracle a basso FPR si riduce. La baseline permutation-invariant ha AUROC=AUPRC=0,5 per costruzione.

### 6.5 WP5B — detector position-sensitive

| Payload | AUROC validation | AUPRC validation | AUROC test | AUPRC test | TPR ROC @ 1% FPR | TPR ROC @ 0,1% FPR |
|---:|---:|---:|---:|---:|---:|---:|
| 16 bit | 0,7832 | 0,7724 | **0,7815** | **0,7782** | 0,0962 | 0,0477 |
| 32 bit | 0,7359 | 0,7259 | **0,7278** | **0,7274** | 0,0856 | 0,0410 |
| 64 bit | 0,4997 | 0,5010 | 0,4960 | 0,4971 | 0,0073 | 0,0006 |
| 90 bit | 0,4965 | 0,4970 | 0,4967 | 0,4985 | 0,0100 | 0,0014 |

La baseline lineare apprende un segnale cross-host per 16 e 32 bit ma non per 64 e 90 bit. L'AUROC/AUPRC restano le metriche threshold-free primarie. I valori TPR sono punti della ROC test, non soglie operative selezionate prima di osservare il test.

### 6.6 WP5C — source control e trasferimento

Il controllo sorgente dimostra che X=8 e X=23 apprendono il task X-LSB, mentre X=1 resta al caso.

| X-LSB | Split | Centroid AUROC | Centroid AUPRC | 1-NN AUROC | 1-NN AUPRC |
|---:|---|---:|---:|---:|---:|
| 1 | Validation | 0,5000 | 0,5020 | 0,5000 | 0,5009 |
| 1 | Test | 0,5000 | 0,5007 | 0,5001 | 0,5013 |
| 8 | Validation | 0,8598 | 0,8815 | 0,9120 | 0,9414 |
| 8 | Test | **0,8643** | **0,8809** | **0,9240** | **0,9476** |
| 23 | Validation | 0,9355 | 0,9612 | 0,9362 | 0,9664 |
| 23 | Test | **0,9453** | **0,9665** | **0,9464** | **0,9721** |

Nel target, ogni cella della tabella seguente riporta AUROC centroid / AUROC 1-NN.

| X sorgente | 16 bit | 32 bit | 64 bit | 90 bit |
|---:|---:|---:|---:|---:|
| 1 | 0,5024 / 0,4937 | 0,5050 / 0,5077 | 0,4963 / 0,5044 | 0,5003 / 0,5038 |
| 8 | 0,5052 / 0,5021 | 0,5040 / 0,5026 | 0,4984 / 0,5038 | 0,4992 / 0,4928 |
| 23 | 0,5056 / 0,4870 | 0,5082 / 0,5019 | 0,4982 / 0,5062 | 0,5000 / 0,4958 |

Le AUPRC target sono anch'esse circa 0,5: il range osservato è 0,4817–0,5091. Nessuna combinazione X/readout/capacità mostra un trasferimento utile. Il mancato transfer per X=8 e X=23 è interpretabile perché i rispettivi detector hanno superato il controllo sorgente; X=1 non costituisce un controllo sorgente positivo.

## 7. Discussione

### 7.1 Tre diversi regimi di rilevabilità

I risultati mostrano che la parola "rilevabilità" raccoglie tre problemi distinti.

1. **Rilevabilità con side-information pubblica esatta.** WP5A mostra che, quando canonicalizer e codec sono noti, il decoder può verificare il support membership. Il suo limite è determinato dalla frazione \(q\) di spazio benigno occupata dal supporto stego.
2. **Rilevabilità learned dalle coordinate.** WP5B mostra che un classificatore lineare, senza rank o payload come feature, apprende una distinzione cross-host a 16/32 bit. Il segnale non è sufficiente alle capacità 64/90 bit con il modello lineare testato.
3. **Trasferimento da un canale value-changing.** WP5C mostra che l'embedding few-shot addestrato su X-LSB può riconoscere il proprio segnale sorgente a severità 8 e 23, ma non generalizza alla discriminazione permutation-only.

Questi risultati non sono contraddittori. L'oracolo usa side-information strutturale esatta; WP5B apprende direttamente dai valori in coordinate; WP5C trasferisce un embedding ottimizzato per una perturbazione di valori. Il fatto che i pesi siano osservabili in entrambi i domini non implica che la rappresentazione appresa per un canale sia sufficiente per l'altro.

### 7.2 Capacità del payload

Il rapporto tra capacità e cardinalità del gruppo governa il limite oracle. Per b=16/32/64 il supporto stego è estremamente raro tra le permutazioni benigne uniformi, quindi il test di supporto pubblico ha un vantaggio teorico molto elevato. Per b=90, M si avvicina alla cardinalità N e la regione di supporto comprende gran parte delle permutazioni benigne. Il detector position-sensitive appreso conferma una diminuzione del segnale tra 16/32 e 64/90 bit, ma il suo comportamento non è determinato soltanto da q: è una famiglia lineare limitata che deve apprendere pattern dai tensori, senza ricevere il rank.

### 7.3 Il contenuto informa l'ordine, ma non basta per il transfer

H1 è positivo: descrittori content-only predicono la posizione nativa sopra chance nei quattro layer. Questo suggerisce che gli ordinamenti appresi durante il training non sono completamente privi di struttura statistica rispetto al contenuto. Tuttavia, una correlazione tra contenuto e posizione nativa non equivale a una firma robusta del messaggio stego. Il detector WP5B trova un segnale a capacità basse; il detector WP5C non trasferisce il segnale value-changing ai riordinamenti. La rilevabilità dipende quindi dalla relazione specifica tra feature, codifica e distribuzione dei negativi.

### 7.4 Implicazioni per la valutazione di sicurezza

Un confronto soltanto tra checkpoint originali e permutati confonde la presenza del riordinamento con la presenza del payload. Il benchmark host-matched benign/stego adottato qui separa i due eventi e impone una valutazione più specifica. Inoltre, una metrica basata sul multinsieme dei valori non può distinguere trasformazioni che preservano esattamente quel multinsieme. Per threat model realistici, un benchmark futuro dovrebbe aggiungere riordinamenti effettivamente osservati durante procedure di training, esportazione, conversione di checkpoint o deployment; la permutazione uniforme è un null controllato, non una descrizione empirica completa.

## 8. Limiti e validità delle conclusioni

1. **Provenienza D1.** La coorte è la ricostruzione pubblica meglio supportata, ma non author-confirmed. Le conclusioni non vanno attribuite automaticamente all'esatto dataset interno del paper Model X-Ray.
2. **Scope della replica Model X-Ray.** WP1 è stato chiuso con limitazioni: il run storico da 690 righe non è sufficiente per una replica paper-faithful, il payload era randomizzato perché la variabile di payload esplicita non era configurata, E0-B MaleficNet non è stato eseguito e E0-C non era un confronto completo appaiato. Non si dichiara di aver replicato il paper.
3. **Una sola famiglia architetturale.** Tutti i risultati principali riguardano la CNN small GHRP STL10. MLP, ResNet e altre famiglie non sono stati testati.
4. **Validazione dell'operatore campionata.** WP2 copre 12 host e 300 trasformazioni, non tutte le permutazioni e tutti gli host. WP4C verifica 288 varianti su un campione di 12 host; WP4A e WP5A invece coprono l'intero manifest o la coorte secondo il rispettivo disegno.
5. **Negativi benigni sintetici.** Il gruppo uniforme fornisce un null riproducibile, ma non misura la distribuzione dei riordinamenti naturali in pipeline reali.
6. **Detector limitati.** WP5B usa un classificatore lineare. WP5C usa un solo tipo di embedding few-shot OSL Siamese con supporto 3+3 e un payload sintetico/inerto. Il mancato transfer non esclude altri modelli, chiavi o side-information.
7. **Metriche a basso FPR.** Le TPR@FPR di WP5B/WP5C sono punti ROC descrittivi ottenuti sul test set, non operating points a soglia calibrata su validation. Gli intervalli bootstrap sono stati calcolati e salvati localmente; i valori non sono trascritti in questa relazione perché non disponibili nei log condivisi.
8. **Payload di WP5C.** E1-A è un payload sintetico e inerte di 358 byte, non il payload malware del paper. WP5C è un surrogate controllato per il canale value-changing.
9. **Chiave segreta.** Il regime con supporto segreto è discusso soltanto mediante un modello probabilistico ideale; non è stato realizzato né valutato sperimentalmente.

## 9. Conclusioni

Il progetto dimostra che la steganografia permutation-only può essere formulata come scelta di un rango all'interno di un gruppo di simmetrie function-preserving. Per la CNN small D1 candidata, lo spazio delle trasformazioni ha circa 90,45 bit di cardinalità. Il support gap fornisce un limite chiuso per il detector con side-information pubblica: \(\mathrm{TPR}_{\max}(\alpha)=\min(1,\alpha/q)\). Una rappresentazione che ignora l'ordine non può distinguere i membri di una coppia appaiata, perché il multinsieme dei valori float32 è esattamente preservato.

Empiricamente, la posizione nativa risulta predicibile da firme content-only; un detector position-sensitive lineare generalizza a host mai visti per 16/32 bit ma non per 64/90 bit; e il transfer da un detector few-shot value-changing non è utile nel benchmark permutation-only, anche quando il controllo sorgente X-LSB è forte. Il quadro complessivo evidenzia una separazione tra rilevare perturbazioni dei valori e rilevare messaggi trasportati soltanto dall'ordinamento.

La conclusione è circoscritta al modello, al dataset candidato, al codec pubblico e al null benign sintetico effettivamente studiati. Il lavoro non certifica una replica paper-faithful di Model X-Ray né affronta la distribuzione dei riordinamenti benigni in sistemi reali. Entro questi confini, la parte sperimentale WP2–WP5 e la derivazione WP6 sono completate.

## 10. Stato finale e riproducibilità

| Work package | Stato finale | Evidenza principale |
|---|---|---|
| WP0 — setup e provenienza | Completato | manifest e audit D1 |
| WP1 — Model X-Ray | Chiuso con limitazioni | no-go per replica paper-faithful documentato |
| WP2 — operatore function-preserving | Pass | 300/300 controlli |
| WP3 — ordine nativo | Completato, H1 positivo | 8/8 test sopra chance e null |
| WP4A/B/C — canonicalizer e benchmark | Completato | 4.693 host; 187.720 pair; 288/288 varianti campionate validate |
| WP5A — oracle e invariant baseline | Pass | full manifest; oracle e limite q |
| WP5B — detector position-sensitive | Completato | AUROC test 0,7815/0,7278 a 16/32 bit; chance a 64/90 |
| WP5C — transfer few-shot | Completato | source-positive X=8/23; nessun transfer target utile |
| WP6 — teoria e relazione | Completato | Teorema 1, discussione e relazione finale |

Repository del progetto: `https://github.com/riccardodannibale/PROGETTO-MLS`.

Report sperimentali essenziali:

- WP2: `reports/d1-expanded-function-preserving-validation-results-2026-12-19.md`;
- WP3: `reports/wp3-h1-native-order-content-prediction-results-2026-12-19.md`;
- WP4A/B/C: `reports/wp4a-canonicalizer-equivalence-results-2026-12-19.md`, `reports/wp4b-paired-permutation-manifest-results-2026-12-19.md`, `reports/wp4c-materialized-pair-validation-results-2026-12-19.md`;
- WP5A: `reports/wp5a-oracle-and-invariant-baseline-results-2026-12-19.md`;
- WP5B: `reports/wp5b-position-sensitive-detector-results-2026-12-19.md`;
- WP5C: `reports/wp5c-fsl-to-permutation-transfer-results-2026-12-19.md`.

Hash dei principali output locali:

| Artefatto | SHA-256 |
|---|---|
| D1 `dataset.pt` | `3f0905ad6f9bb7348bea2abe9a09fcae324e0976f99006c5ef9c8b5256f9c0b5` |
| D1 `weights.npy` | `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b` |
| WP4B host CSV | `545a3a159c11ac8cff3860746615ab6f9a5c6c12460d347794b35d597642902c` |
| WP4B pair CSV | `8e9566ea1d0532d96126ced594259947d95d5a866c5c93d04feb87bf968dcfdf` |
| WP4C validation CSV | `863e1e2e9dbb313e2e5084922dc773f3d9e5941eccb7b3adec2b13759175ef18` |
| WP3 metrics CSV | `68d4e3c013a04d5481e555096131335c588931a0b02d0f8123a735bd9b14a68e` |
| WP5A metrics CSV | `6b797262d6251381bf30e836d49d0e3e7eea8ce8eccff561af5e7c9bb3e7041e` |
| WP5B metrics CSV | `052cbc0c370fbe9a3ab2b149283b4dfbc4d524b5626d2284ce8776c3bda3e619` |
| WP5C target metrics CSV | `8e8c98066dd7cd74bcc7417f3cedbd25fa87e6d55b79b5e57f296a0471b8d473` |

Il codice Model X-Ray usato come riferimento è fissato al commit `a880e332f556fc71faf8d3753931005d5d019339` e non è stato modificato. La licenza del repository di progetto non si estende al codice upstream, che mantiene la propria licenza CC BY-NC-ND 4.0.

## Bibliografia

[1] D. Hitaj, G. Pagnotta, B. Hitaj, L. V. Mancini e F. Perez-Cruz, “MaleficNet: Hiding Malware into Deep Neural Networks Using Spread-Spectrum Channel Coding,” in *Computer Security – ESORICS 2022*, Lecture Notes in Computer Science, vol. 13556, pp. 425–444, 2022. DOI: [10.1007/978-3-031-17143-7_21](https://doi.org/10.1007/978-3-031-17143-7_21).

[2] D. Gilkarov e R. Dubin, “Model X-Ray: Detection of hidden malware in AI model weights using few shot learning,” *Journal of Information Security and Applications*, vol. 101, art. 104517, 2026. DOI: [10.1016/j.jisa.2026.104517](https://doi.org/10.1016/j.jisa.2026.104517).

[3] J. Brea, B. Simsek, B. Illing e W. Gerstner, “Weight-space symmetry in deep networks gives rise to permutation saddles, connected by equal-loss valleys across the loss landscape,” arXiv:1907.02911, 2019. [https://arxiv.org/abs/1907.02911](https://arxiv.org/abs/1907.02911).

[4] B. Şimşek, F. Ged, A. Jacot, F. Spadaro, C. Hongler, W. Gerstner e J. Brea, “Geometry of the Loss Landscape in Overparameterized Neural Networks: Symmetries and Invariances,” in *Proceedings of the 38th International Conference on Machine Learning*, PMLR 139, pp. 9722–9732, 2021. [https://proceedings.mlr.press/v139/simsek21a.html](https://proceedings.mlr.press/v139/simsek21a.html).

[5] A. Zhou, K. Yang, K. Burns, A. Cardace, Y. Jiang, S. Sokota, J. Z. Kolter e C. Finn, “Permutation Equivariant Neural Functionals,” in *Advances in Neural Information Processing Systems 36*, 2023. DOI: [10.52202/075280-1085](https://doi.org/10.52202/075280-1085).

[6] K. Schürholt, D. Taskiran, B. Knyazev, X. Giró-i-Nieto e D. Borth, “Model Zoos: A Dataset of Diverse Populations of Neural Network Models,” in *Advances in Neural Information Processing Systems 35, Datasets and Benchmarks Track*, 2022. DOI: [10.52202/068431-2763](https://doi.org/10.52202/068431-2763).