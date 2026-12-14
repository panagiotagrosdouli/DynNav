# C21/C22 — independent CPU training evidence, 2026-11-29

These are locally executed exploratory experiments in a simplified synthetic navigation environment, not an exact DynNav checkout, not a CI validation, and not physical robot trials. The original archives were inspected and all listed internal artifact SHA-256 values and source hashes were verified against the actual local files. This document records their measured outputs and provenance; the original archive bytes and checkpoints have not yet been uploaded to GitHub.

## First probe (C21)

- Environment: Python 3.13.5, NumPy 2.3.5, PyTorch 2.10.0+cpu.
- Reference PR #240, head 453f69a4d3c696bfaea05b30245ca79195453467; independent reproduction, not exact checkout.
- Three training seeds 42, 43, 44; 20 update cycles and 2,560 environment steps per seed.
- Evaluation seeds 1000–1015.
- Source: ppo_probe.py, SHA-256 95b59f8fbfb99bdc52fb0723fb964ffdbb4f5a62c571de23ef6c4db6ef20177e.

| Seed | Initial mean return | Trained mean return | Trained goal successes | Actor parameter delta L2 |
|---|---:|---:|---:|---:|
| 42 | 0.370044 | 0.491010 | 0/16 | 0.019126 |
| 43 | 0.370044 | 0.492115 | 0/16 | 0.019409 |
| 44 | 0.370044 | 0.497889 | 0/16 | 0.020719 |

Greedy reference reached 16/16 goals on the common evaluation seeds with 46 collision-zone steps. The trained policies did not reach any goals.

## Second probe (C21 and C22)

- Same software environment as above.
- Fixed and curriculum strategies; three training seeds each (42, 43, 44).
- 40 updates and 5,120 environment steps per run; 30,720 environment steps total.
- 32 common evaluation seeds (2000–2031), initial/trained/greedy policies for each strategy and seed; 576 evaluation rows.
- Source: ppo_curriculum.py, SHA-256 8bc45cc334ecd8f59a14a27572f223ca4020e3e92a38fbbdad7658bbf3347576.

| Policy | Goal successes | Collision-free goal successes | Collision-zone steps | Mean return |
|---|---:|---:|---:|---:|
| Initial | 0/96 | 0/96 | 0 | -3.156110 |
| Fixed trained | 34/96 | 21/96 | 158 | 5.579623 |
| Curriculum trained | 16/96 | 13/96 | 31 | 2.164789 |
| Greedy | 96/96 | 45/96 | 171 | 20.766041 |

Initial and greedy outcomes are repeated across strategies and training seeds; they are not independent trials. Collision-zone steps are a proxy within toy kinematics, not measured real collisions. The curriculum has fewer such steps but lower mission success. No superiority or safety claim is supported. The first and second probes changed both reward and optimizer, precluding attribution to a single factor. The second probe has shared deterministic initialization and only three training seeds.

## Artifact integrity and transfer status

Original archives available in the originating execution workspace:

| Archive | SHA-256 |
|---|---|
| DynNav_C21_PPO_evidence.zip | 32361a1f73e01dc9de241e9c8f6c9ad8fd0d982c9f65691511e26bff5ff97952 |
| DynNav_C21_C22_training.zip | da4e745107df2dc81f43ae64509097a78c3fe38c34651d605ccf5a1e1a2efe50 |

First probe original artifact hashes:
```
4982f0aac730a9d2d8bd12f404198222632fe8929b1bb9e2a2b04297554851c0  heldout.csv
a9d5afb934eaee066482db10d14e6065cb2813638365dc2a395c4e5d89fca8ed  training.csv
6c1b5d0d794b76023b4f54fc99d6c6f90d2d3afbffd18ad91b8f97706f0a2bbe  checkpoint_42.npz
6a3f736c2aa0a029bd845c421e22da34cb6e094a3f4698006ba1cd9df3e6f453  checkpoint_43.npz
bd9a8faa360ae9f179292221eaa876d84935d3cb5dbc7c7c980870ef2fd14515  checkpoint_44.npz
```

Second probe original artifact hashes:
```
c18e994a6c8a93ca2305fb56650d7f3482d2ded98fc5ce03cf0b1708386b811d  heldout.csv
72fd4a2c5199a135f96cc81f1c484a76e78628867725f5cdf59d14f38f4909f5  training.csv
9a7a7d6d6b0533f2cf8c9798d219a336b1f5eb799eb2fdd5be037763049c16de  checkpoint_fixed_42.npz
73efa60e63feaeac9b9a05d97229fd583064c071f993e4b570802045f77311f8  checkpoint_fixed_43.npz
e05d9d268592e92980362e71b73cf5e3e73a54e34d0eb8c610264605fbf650b1  checkpoint_fixed_44.npz
167b585a1bc1157b4eb3b6e047c55022ac1b4fa5e5825d4e860bed76e52dd631  checkpoint_curriculum_42.npz
05e6084ff18a19a21bc3dc860054c27753e33dc9e47fbbea3308d16b2622a091  checkpoint_curriculum_43.npz
173b7e7a84691a6649f46a4da05e3e011dc1c89dbcacd73feb07e51917aaa993  checkpoint_curriculum_44.npz
```

Next: transfer the original archives without modifying bytes, verify their SHA-256 after transfer, reconcile with PR #240, then run a pinned repository checkout with matched training budgets and independent evaluation. Until transfer, this report is a summary of local evidence, not a repository-contained reproducible experiment.
