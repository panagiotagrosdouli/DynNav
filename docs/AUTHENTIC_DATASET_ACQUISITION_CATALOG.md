# Authentic data acquisition catalog C01–C26 — 2026-12-10

Candidate research sources, not a certificate of completion. Verify raw data licenses, access, sensor modalities, checksums and sequence splits before use. No raw third-party data redistributed. Separate real observations from synthetic fixtures, offline predictions from physical execution.

| ID | Source and specific remaining evaluation |
|---|---|
| C01 | [IntelX real map](https://github.com/IRVLUTD/IntelX/tree/a4ea8146328702782362e486c7f528e9c25fd8d7/data/maps/real), [LILocBench](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/): original neural heuristic training, site holdout; #306 executed linear tie-break baseline only. |
| C02 | [MR.CLAM](https://asrl.utias.utoronto.ca/datasets/mrclam/), [i2Nav-Robot](https://github.com/i2Nav-WHU/i2Nav-Robot): reference poses and calibrated covariance; #307 executed empirical cross-robot residual calibration. |
| C03 | LILocBench, [OpenLORIS-Scene](https://lifelong-robotic-vision.github.io/dataset/scene.html): observed occupancy and independent hazard labels. |
| C04 | LILocBench, OpenLORIS-Scene, [RECON](https://rail.eecs.berkeley.edu/datasets/recon-navigation/): recorded changes and return failures; controlled action-triggered closure labels still missing. |
| C05 | [NavWareSet](https://anr-navware.github.io/navwareset/), LILocBench: pedestrian/robot trajectories and sensor ranges; measured braking and supervisor timing still needed. |
| C06 | [Husky power measurements](https://starslab.ca/enav-planetary-dataset/), [MiR100 WiFi/BLE RSSI](https://github.com/GiovanniPettorru/multimodal-RSSI-localization-dataset): separate platforms, do not claim synchronized energy/link measurements; Husky requires IEEE DataPort account. |
| C07 | OpenLORIS-Scene, LILocBench: information gain from real later frames/scans, not generated views. |
| C08 | [NAVBOT25](https://zenodo.org/records/18210878): labelled real TurtleBot3 laboratory network traffic, offline defensive classification, session-disjoint evaluation. |
| C09 | MR.CLAM: #307 executed five-robot synchronized distance analysis; no deployed coordination. |
| C10 | [SCAND](https://www.cs.utexas.edu/~xiao/SCAND/SCAND.html), NavWareSet, [TeamTalk](https://www.cs.cmu.edu/~robotnavcps/): actual social trajectories and human instructions; independently reviewed ethics labels needed. |
| C11 | [R2R](https://bringmeaspoon.org/), [RxR](https://github.com/google-research-datasets/RxR): human instructions and scanned scenes, not physically executed robot routes; actual identified VLM with licensed images. |
| C12 | LILocBench, OpenLORIS-Scene: trained diffusion with actual temporal inputs and later observed occupancy, hold out sessions. |
| C13 | MR.CLAM, i2Nav-Robot: recorded motion prediction; #307 linear residual baseline, not original latent network. |
| C14 | [RoboNar](https://huggingface.co/datasets/robonar/robonar), NavWareSet: recorded annotated failures, interventions and scenario contrasts; identification assumptions and causal ground truth still required. |
| C15 | [UZH DAVIS](https://rpg.ifi.uzh.ch/davis_data.html), [DSEC-Detection](https://dsec.ifi.uzh.ch/dsec-detection/): native event data and independently labelled detection; driving domain differs from indoor navigation. |
| C16 | MR.CLAM, SCAND: #307 trained offline FedAvg on three actual robots; one calibration robot and one held-out robot. Network/privacy and original server integration pending. |
| C17 | [ScanNet](https://www.scan-net.org/ScanNet/), [ScanNet++](https://scannetpp.mlsg.cit.tum.de/scannetpp/): calibrated RGB-D and semantic labels; #305 IntelX geometry only. |
| C18 | MR.CLAM, i2Nav-Robot, NavWareSet: empirical dynamics and disturbance characterization; hardware-specific braking and certified assumptions remain necessary. |
| C19 | TeamTalk, RxR: genuine human instructions, reviewed mission plan labels, actual LLM evaluation with no direct actuation. |
| C20 | RoboNar, RECON: filter recorded navigation failures, independently annotated cause/recovery; assess factual accuracy and abstention. |
| C21 | RECON, [ReViND](https://sites.google.com/view/revind): real trajectories, appropriate offline RL; arbitrary offline replay is not standard on-policy PPO training. |
| C22 | SCAND, RECON: real trajectories, predeclared difficulty labels, matched training budgets and held-out sessions. |
| C23 | ScanNet++: real calibrated views, actual 3DGS training and independent view metrics; access and compute pending. |
| C24 | ScanNet++: actual NeRF training and uncertainty vs held-out image errors; access and compute pending. |
| C25 | NAVBOT25: offline defensive analysis of documented lab incidents; no external attacks or claimed physical recovery. |
| C26 | [Dryad swarm logs](https://doi.org/10.5061/dryad.zcrjdfnj3): use reality folder only, physical consensus and communication records, not simulation. |

## Evidence

New MR.CLAM results: [report](../evidence/authentic_mrclam_2026-12-10/report.json) and PR #307. C01 and C17 separate PRs #306 and #305. Dataset candidates listed above have not all been downloaded or evaluated. DSEC uses CC BY-SA 4.0; DAVIS noncommercial research terms; ScanNet and Matterport access/data terms apply. MR.CLAM mirror license not established and original archive not byte-compared. All other terms must be verified before use. Hardware testing and full CI remain distinct gates.

## Additional acquisition routes (2026-12-10)

- C17: [Robot@Home](https://zenodo.org/records/3901564), real mobile-robot RGB-D, LiDAR, geometric maps and room topology; archive not acquired here. [Matterport3D](https://github.com/peteanderson80/Matterport3DSimulator/tree/589d091b111333f9e9f9d6cfd021b2eb68435925/connectivity) 13 real building graphs evaluated in the new C17 report; geometry only.
- C19: [TeamTalk](https://www.cs.cmu.edu/~robotnavcps/), real-world-only subset of human route instructions; archive and reference labels not acquired here.
- C08/C25: [NAVBOT25](https://zenodo.org/records/18210878), recorded laboratory TurtleBot3 network data; GitHub author's repository contains report and README, not raw dataset. Acquisition and defensive evaluation pending.
- C26: [Physical swarm experiment data](https://doi.org/10.5061/dryad.zcrjdfnj3), only reality subset eligible; not downloaded or evaluated here.
