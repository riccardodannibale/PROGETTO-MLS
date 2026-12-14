# Tracking esperimenti e provenienza

## Regola

Ogni run è un'unità immutabile. Non sovrascrivere CSV o log: assegnare un run ID univoco e conservare configurazione e manifest usati.

Il registro sintetico è `experiments/registry.csv`. Il manifest dettagliato per run deve includere almeno i campi seguenti.

## Manifest per run

```yaml
run_id: "E0A-YYYYMMDD-HHMMSS-seedNN"
experiment_id: "E0-A"
status: "planned" # planned | running | completed | failed | partial
research_question: "Model X-Ray replication"
created_utc: null
started_utc: null
finished_utc: null

source:
  project_repository: "riccardodannibale/PROGETTO-MLS"
  project_commit: null
  upstream_repository: "danigil/ModelXRay"
  upstream_ref: "rev"
  upstream_commit: "a880e332f556fc71faf8d3753931005d5d019339"

protocol:
  dataset: null
  dataset_version_or_hash: null
  architecture: null
  train_channel: "X-LSB-Fill"
  test_channel: "X-LSB-Fill"
  image_representation: "Grayscale-Fourpart"
  image_size: 100
  model_arch: "osl_siamese_cnn"
  attack_severity_x: []
  payload_type: "synthetic_inert"
  payload_sha256: null
  split_manifest: null

reproducibility:
  seed: 0
  python: null
  numpy: null
  tensorflow: null
  torch: null
  cuda: null
  cudnn: null
  deterministic_ops: null

hardware:
  wsl_distribution: null
  kernel: null
  cpu: null
  ram_gib: null
  gpu: null
  vram_gib: null
  driver: null

execution:
  command: null
  environment_file: null
  pip_freeze_file: null
  stdout_log: null
  stderr_log: null
  started_at_utc: null
  elapsed_seconds: null
  peak_ram_gib: null
  peak_vram_gib: null

outputs:
  metrics_csv: null
  figures: []
  tables: []
  checkpoint: null

deviations_from_paper: []
notes: []
```

## Split e unità statistiche

Per gli esperimenti MLS nuovi, tutte le varianti derivate dallo stesso checkpoint host devono restare nello stesso split. Il bootstrap deve ricampionare gli host/checkpoint, non trattare permutazioni diverse dello stesso host come unità indipendenti.

Per la replica Model X-Ray mantenere inizialmente lo split previsto dal codice/paper, registrando la differenza tra dataset e runner attuale. Non alterare lo split per rendere i risultati più alti.

## Seed

Un seed CLI non garantisce da solo determinismo end-to-end. Prima di dichiarare riproducibilità bit-a-bit controllare l'uso dei seed di NumPy, Python random, TensorFlow e CUDA nel runner effettivo. Registrare separatamente il seed dello split e quello del framework.

## Figure e tabelle

Le figure scientifiche devono essere rigenerate da dati grezzi/CSV e script versionati. Ogni figura deve riportare nel README o nella didascalia: run ID, dataset, split, metrica, intervallo di confidenza e percorso dello script. Gli screenshot sono evidenza dell'esecuzione e non sostituiscono le figure scientifiche.
