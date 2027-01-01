# Contribution 26 — Swarm Consensus Navigation and Resilience Evaluation

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Robust consensus with one lying robot of six selects a usable plan more often.

Valid near-shortest plan chosen (higher is better): 1 against 0 for the baseline (lowest advertised cost); difference 1 [1, 1], 95% CI, 300 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [MR.CLAM five robot pose streams](https://asrl.utias.utoronto.ca/datasets/mrclam/).
- **Evaluation:** New genuine group-motion prediction diagnostic; compare mean vs median/MAD; native algorithm scalar replay requested.
- **Retained evidence:** [report](../../evidence/dataset_program_c19_c26_c27_2026-12-14.json) · [replay workflow](../../.github/workflows/dataset-program.yml).
- **Open scientific gate:** Natural heterogeneity is not fault labels; network consensus and independently labeled faults absent.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C26 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18329391641) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

**Scoped live implementation:** [research.py](robot/research.py). Four stationary simulated model instances and four ROS 2 nodes, intended twelve ring-neighbor rounds. This recording ended before consensus. Topic-name fix is in main; runtime revalidation remains pending. MR.CLAM evidence is separate.

## Recorded Gazebo motion · C26

![C26 Gazebo](robot/rendered.gif)

### What was implemented and measured — Harmonia

| Stage | Evidence |
|---|---|
| Method | Compute an agreed path using six software voters and execute the selected path with one Gazebo robot; use MR.CLAM poses for separate consensus replay. |
| Execution and result | 4 waypoints; terminal error 0.0705 m. |
| Limitations | No six-robot closed-loop swarm, radio fault or distributed timing validation. |

**Files:** [execution code](../../scripts/research_missions/run_missions.py) · [measured report](../../robots/nine_run_49313398996.json) · [run 49313398996](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49313398996) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/).

**Data and reproduction:** [evidence](../../docs/PHASE2_RESULTS.md). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 27. The shared batch MCAP contains 2820 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16760042933)

## Harmonia — dedicated C26 research robot

![Harmonia robot design and intended function](robot/overview.svg)

**Intended mission:** Estimate shared state by consensus. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c26/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Harmonia trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.513 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16754710237)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Evaluate distributed agreement and convergence.

**Evidence status:** Actual physical multi-agent traces and communication measurements not verified here.

**Next scientific gate:** Acquire real distributed message and robot traces; evaluate agreement, convergence and fault recovery.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-26-purple)](.) [![Type](https://img.shields.io/badge/Type-Multi--Robot%20%2F%20Distributed-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

## Plain-language summary

A robot swarm should not execute a plan just because one robot recommends it.

Some robots may be:

```text
faulty,
silent,
compromised,
overconfident,
or affected by bad local sensing.
```

Contribution 26 implements Byzantine-fault-tolerant swarm consensus for navigation plan selection. Multiple robots submit local path proposals and cost estimates. The swarm then uses robust weighted-median consensus to select a shared navigation plan.

The upgraded version adds a resilience benchmark:

> The module does not only run consensus. It evaluates whether consensus remains accurate and useful under scaling, Byzantine faults, silent robots, and packet loss.

---

## Research Question

> **RQ26:** Can a robot swarm reach reliable navigation consensus when some robots are faulty, silent, or adversarial?

This contribution studies:

- multi-robot navigation proposals,
- Byzantine-fault-tolerant consensus,
- robust outlier detection,
- weighted-median agreement,
- silent robot / packet-loss behaviour,
- swarm scalability,
- trust-weighted agreement,
- communication overhead.

---

## Conceptual Pipeline

```text
N robots compute local plans
      ↓
robots broadcast path-cost proposals
      ↓
invalid / silent proposals are filtered
      ↓
MAD-based outlier detection
      ↓
weighted-median consensus
      ↓
team executes agreed plan
      ↓
consensus resilience evaluation
```

---

## Existing Components

The original C26 implementation includes:

- `NavProposal`,
- `ConsensusResult`,
- `SwarmRobot`,
- `BFTConsensus`,
- `SwarmCoordinator`,
- random Byzantine behaviour,
- constant-bad Byzantine behaviour,
- silent robot behaviour,
- robust median absolute deviation outlier detection,
- weighted-median consensus.

---

## Byzantine Fault Model

The module uses the common BFT design reference:

```text
f ≤ floor((N - 1) / 3)
```

where:

- `N` is the number of robots,
- `f` is the number of Byzantine or compromised robots.

The implementation is a lightweight simulation and not a formally verified distributed protocol, but it allows the repository to test the navigation consequences of faulty shared proposals.

---

## Fault Types

| Fault type | Behaviour |
|---|---|
| `random` | Sends random corrupted paths and high random costs |
| `constant_bad` | Always reports an extreme cost such as 9999 |
| `silent` | Does not respond, simulating packet loss or denial of service |

---

## New Upgrade Added

C26 now includes:

```text
swarm_consensus_evaluator.py
```

This evaluator measures:

- consensus accuracy,
- mission success,
- Byzantine detection recall proxy,
- communication messages,
- communication scaling,
- trust-weighted agreement,
- scalability score,
- agreed cost vs honest reference cost.

---

## Files

```text
26_swarm_consensus/
├── README.md
├── swarm_consensus.py
├── swarm_consensus_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_swarm_consensus.py
└── results/
    └── c26_swarm_consensus.csv
```

---

## Quick Start

Run a single consensus round:

```python
from contributions.26_swarm_consensus.swarm_consensus import SwarmCoordinator
import numpy as np

coord = SwarmCoordinator(n_robots=6, n_byzantine=1)

grid = np.zeros((20, 20))
grid[8:12, 8:12] = 1.0

result = coord.plan(grid, start=(0, 0), goal=(18, 18))

print(f"Agreed cost:        {result.agreed_cost:.2f}")
print(f"Participants:       {result.n_participants}")
print(f"Byzantine detected: {result.n_byzantine_detected}")
print(f"Method:             {result.method}")
```

Run the new swarm-consensus benchmark:

```bash
python contributions/26_swarm_consensus/experiments/eval_swarm_consensus.py
```

This generates:

```text
contributions/26_swarm_consensus/results/c26_swarm_consensus.csv
```

---

## Benchmark Scenarios

The benchmark evaluates:

| Scenario family | Purpose |
|---|---|
| `scale_N_honest` | Tests consensus scaling with 5, 10, 20, and 50 honest robots |
| `scale_N_bft_bound` | Tests consensus near the BFT fault bound |
| `random_byzantine` | Tests random corrupted proposals |
| `silent_faults` | Tests denial-of-service / silent robots |
| `packet_loss_20pct` | Tests moderate packet loss |
| `packet_loss_35pct` | Tests severe packet loss |

---

## Evaluation Metrics

| Metric | Meaning |
|---|---|
| Consensus accuracy | Agreement cost closeness to honest reference cost |
| Mission success | Whether the agreed plan is finite and sufficiently close to the honest reference |
| Byzantine detection recall | Fraction of faulty robots detected as outliers |
| Communication messages | Approximate proposal/consensus message count |
| Communication scaling | Messages normalized by swarm size |
| Trust-weighted agreement | Combination of consensus accuracy and participation |
| Scalability score | Agreement quality penalized by communication overhead |
| Participants | Number of robots that responded |

---

## Scientific Contribution

The upgraded C26 contribution is not simply:

> Use voting to pick a swarm plan.

It is stronger:

> Evaluate robust swarm consensus under scale, Byzantine faults, silent robots, packet loss, and communication overhead.

This makes the module a measurable distributed-robotics contribution.

---

## Integration

- **Extends:** C09 multi-robot coordination under uncertainty
- **Supports:** C16 federated learning through robust aggregation ideas
- **Uses:** C08 IDS trust scores as future proposal weights
- **Stress-tested by:** C25 adversarial attack simulator
- **Explained by:** C20 failure explainer when consensus fails
- **Can trigger:** C05 safe mode when agreement quality or participation drops

Recommended runtime interface:

```text
swarm_consensus_input = {
    robot_id,
    proposed_path,
    proposed_cost,
    confidence,
    trust_score,
    communication_status
}
```

Recommended output:

```text
swarm_consensus_output = {
    agreed_path,
    agreed_cost,
    participants,
    detected_byzantine,
    consensus_accuracy,
    communication_messages,
    mission_success
}
```

---

## Limitations

- The implementation simulates centralized proposal collection rather than full asynchronous distributed consensus.
- Communication overhead is approximated by message counts.
- Packet loss is modeled as silent robots.
- The BFT bound is a design reference, not a formal verification result for this implementation.
- Real deployment requires ROS 2/DDS networking experiments, message authentication, clock handling, replay protection, and asynchronous failure handling.

---

## Next Research Step

The strongest extension is trust-adaptive swarm consensus:

```text
robot proposals
      ↓
IDS trust scores + packet-loss evidence
      ↓
trust-weighted robust consensus
      ↓
team plan or safe-mode fallback
```

This would connect C26 directly to C08, C16, and C25.

---

## Conclusion

Contribution 26 establishes the distributed swarm-consensus layer of DynNav.

The upgraded version makes the module stronger by evaluating consensus accuracy, Byzantine resilience, packet-loss robustness, communication overhead, and scalability.

[C26 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c26)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)

### Observed C26 ROS 2 failure and corrective change

[Original failed scoped recording](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49655654133/artifacts/16940758667) terminated before consensus: `InvalidTopicNameException` on `/c26/consensus/0`. ROS 2 topic tokens cannot start with a digit. Use `agent_0` through `agent_3` in both publisher and subscriber names. Initialization is now inside the reporting guard. Added deterministic topic-name regression test. This is a targeted fix, not evidence of convergence until a native rerun succeeds. No physical trials or motion commands.

### Independent-process recorded-data DDS experiment (PASS)

[New ROS 2 Jazzy workflow](../../.github/workflows/c26-recorded-dds-ring.yml) acquires all five original pinned MR.CLAM ground-truth pose files, verifies source blob identities and lengths, records SHA-256, selects 12 common timestamps using only prior observations within 250 ms, and starts five separate ROS 2 processes. Each agent receives only its own initial data and exchanges round states over DDS. Twenty ring rounds are checked against a separate centralized oracle; a controlled omitted message tests bounded failure instead of silently reporting convergence. No hardware/network fault labels, BFT guarantee or physical motion are asserted. Native execution completed; see verified results below.

**Verified result:** [original native ROS 2 artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49732703156/artifacts/16969306527). Five independent processes, 12 recorded pose snapshots, 20 rounds, 200 neighbor messages (40 per agent), complete oracle and receipt parity, maximum final numerical deviation from mean 1.3861461749342434e-5 m. The controlled omission at round 3 led all five agents to time out without claiming agreement. [Retained hashes and outcomes](../../evidence/c26_recorded_dds_verified_2026-12-16.json). This is a localhost replay, not an actual wireless swarm or physical deployment. The separate four-model Gazebo rerun subsequently passed; see below.

### Verified Gazebo consensus repeat

Three subsequent dedicated C26 jobs passed (runs 49731340051, 49732216511, 49733326562). The [last original artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49733326562/artifacts/16972843945) contains four stationary models, 12 rounds, 24 received messages per agent (96 total), mean preservation and final maximum numerical deviation 4.114486764521775e-6 m. All four checks passed. Original failed video remains historical evidence; no physical motion, BFT or wireless-network claim.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
