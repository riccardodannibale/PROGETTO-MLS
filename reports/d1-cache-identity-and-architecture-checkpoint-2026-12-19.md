# D1 cache identity and pending architecture-index audit

Date: 19 December 2026  
Model X-Ray upstream pinned: a880e332f556fc71faf8d3753931005d5d019339  
GHRP source pinned: ModelZoos/ModelZooDataset efccaf3fc2e15dc55788f132d2341861be13312e

## Cache identity — confirmed

The user ran scripts/diagnostics/verify_d1_weights_cache_identity.py. The exact full matrix match succeeded:
- weights.npy shape (4693, 2864), float32;
- SHA256 21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b;
- extraction order trainset -> testset -> valset;
- train (3286,2864), test (703,2864), validation (704,2864) all exact_match=True;
- exact_full_matrix_match=True.

This establishes that the local weights.npy cache matches the local preprocessed candidate dataset exactly in Model X-Ray loader order.

## Architecture-index issue discovered during transition to WP2/WP3

The pinned GHRP code defines the small CNN as a ModuleList that conditionally appends nn.Dropout modules when model::dropout > 0. Therefore parameterized layers shift positions depending on the dropout hyperparameter.

For CNN with dropout=0:
- module_list.0 = Conv2d(3 -> 8, kernel 5)
- module_list.3 = Conv2d(8 -> 6, kernel 5)
- module_list.6 = Conv2d(6 -> 4, kernel 2)
- module_list.9 = Linear(36 -> 20)
- module_list.11 = Linear(20 -> 10)

These five layers plus biases have 2,864 parameters, matching the expected vector width.

For the same CNN constructor with dropout > 0, dropout modules are inserted at positions 3, 7, and 13:
- module_list.3 is Dropout, not the second convolution;
- module_list.4 is the second convolution;
- module_list.6 is an activation;
- module_list.8 is the third convolution;
- module_list.9 is an activation;
- module_list.11 is the first Linear layer;
- module_list.14 is the output Linear layer.

The GHRP generic notebook uses fixed small-zoo layer indices [(0,3,6,9,11)] and also records model::dropout among the config properties. The local candidate's saved path strings encode dropout values for each trial, but their distribution among the 4,693 retained models has not yet been counted.

This is a critical architecture-semantic check before permutation coding. If any retained model has dropout > 0 under this exact CNN definition, the fixed index list may not be identifying the intended five trainable layers for that model. Exact equality between the local weights.npy and dataset.pt proves cache consistency, not semantic correctness of the selected layer identities.

## Next diagnostic

Run scripts/diagnostics/audit_d1_candidate_architecture_configs.py. It reads only the stored path metadata and counts model::dropout and related hyperparameters by split and source root; it does not open individual checkpoints.

Depending on that output, the next check may inspect checkpoint key/shape metadata for a minimal number of representatives (or all accepted checkpoint state-dict keys without forward passes) to confirm the actual architecture. No permutation or model-training experiment should begin until the layer mapping is verified.

## Status

- Local D1 candidate: cache identity exact; source filtering reconciled; semantic layer mapping still requires validation.
- Exact author-side 5,000-row equivalence: not established.
- WP1 exact Model X-Ray reproduction: not certified.
- Proceeding with core permutation work remains conditional on confirming the candidate's architecture/layer mapping.
- No new training was run.
