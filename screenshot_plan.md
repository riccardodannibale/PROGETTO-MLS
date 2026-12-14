# Piano progressivo screenshot

Gli screenshot documentano esecuzioni realmente avvenute. Non ricostruire schermate, non usare output simulati e non sostituire i grafici scientifici con screenshot.

Salvare i file in `reports/screenshots/` in formato PNG. Mantenere visibili nella schermata il comando, il contesto dell'ambiente e l'output rilevante; non mostrare token, password o dati personali.

| ID | Quando | Cosa deve essere visibile | Nome file |
|---|---|---|---|
| S01 | Dopo il pull di questo commit | Repository GitHub e struttura iniziale dei file | `S01_repository_structure.png` |
| S02 | Dopo la diagnostica WSL | Terminale con OS, Python, CPU/RAM, GPU/VRAM e driver | `S02_wsl_environment.png` |
| S03 | Dopo l'installazione dell'environment upstream | Versioni Python/TensorFlow/PyTorch e test import | `S03_environment_installation.png` |
| S04 | Dopo il plot-only upstream | Comando `plot_all.py` completato e figure generate dai CSV cached | `S04_upstream_cached_plots.png` |
| S05 | Dopo il controllo GF | Output/visualizzazione GF generata da pesi di test, con shape/dtype | `S05_gf_smoke_test.png` |
| S06 | Dopo E0-A completo | Comando, log finale e CSV X-LSB prodotti localmente | `S06_e0a_xlsb_results.png` |
| S07 | Dopo E0-B completo | Log e risultati MaleficNet OOD, con architettura e payload identificati | `S07_e0b_maleficnet_ood.png` |
| S08 | Dopo E0-C | Baseline e confronto riprodotto | `S08_e0c_baselines.png` |
| S09 | Dopo la validazione della milestone simmetrie | Test e massimo errore logits | `S09_symmetry_validation.png` |
| S10 | Dopo il Native Ordering Audit | Distribuzioni e classificazione out-of-checkpoint | `S10_native_ordering_audit.png` |
| S11 | Dopo benchmark permutation-only e detector | Curve ROC/PR e soglie operative | `S11_permutation_detector_results.png` |
| S12 | Prima della consegna | Figure e tabelle finali della relazione, generate dagli script | `S12_final_report_figures.png` |

## Procedura per S01

Dopo aver eseguito il pull in WSL:

```bash
git status --short --branch
git log -2 --oneline --decorate
find . -maxdepth 3 -type f -not -path './.git/*' | sort
```

Catturare il terminale con il risultato reale. Salvare in `reports/screenshots/S01_repository_structure.png`.

Per ogni milestone successiva, lo screenshot va catturato solo dopo aver eseguito il comando indicato nel relativo protocollo e aver verificato l'output. Le figure ROC, GF, distribuzioni e confusion matrix vanno invece generate da script Python e salvate in `reports/figures/`, preferibilmente sia PNG ad alta risoluzione sia PDF vettoriale.
