# Replicated study of C01-C26

The registered contribution suite runs one smoke test per contribution, mostly on hand-made examples. This study asks one testable question per contribution, against a baseline, over many random paired trials.

- [Protocol](protocol.yaml): hypothesis, baseline, metric and number of units, committed in `d5985b28` before the final run.
- [Results](../../results/replicated_c01_c26/RESULTS.md) and [all 5,922 paired trials](../../results/replicated_c01_c26/trials.csv).
- Development used separate seeds. Scenario difficulty, model training settings and the C22 reward were chosen there.

```bash
python research_experiments/replicated/study.py --out results/replicated_c01_c26   # about 20 minutes on two CPU cores
python research_experiments/replicated/report.py results/replicated_c01_c26
```

## Second run

The full study ran twice. After the first run, review found that the fitting data of C08, C12 and C25 used the same random seed as one final unit each. That seed was changed (`b3dcec6a`) and everything was run again; the protocol was not touched. The reported numbers are from the second run. No verdict changed, and the other 23 contributions gave identical values in both runs.

## Outcome

23 hypotheses are supported and three are not shown:

- **C04.** On random maps the irreversibility and return maps did not keep a way back more often than the shortest path (0.628 against 0.633). In development, even the true closing probabilities changed little: narrow passages decide the outcome, not the choice of route. The method needs maps that offer a real alternative.
- **C22.** The curriculum was not faster than training on the hardest stage; its mean was worse (132 against 116 steps) and it succeeded less often (83% against 93%).
- **C24.** Ensemble disagreement ranked depth errors no better than the ray spread of a single model (0.482 against 0.477).

## Repairs made before the study

| | Problem found | Change |
|---|---|---|
| C12 | The denoiser had random weights and ignored the observed frame | Trained conditional diffusion model, `trained_predictor.py` |
| C13 | The world model had random weights | Motion model fitted to a robot's own logs, `learned_motion.py` |
| C16 | Robots trained on random targets, so nothing could be learned | Clients accept recorded experience |
| C20 | Every failure received the same causes, which also gave a perfect published score | Causes come from the event's measurements; without them none is named. The old benchmark now scores 0.70 instead of 1.00 |
| C22 | The reward paid for standing near the goal, and neither condition ever arrived | Reward for progress and arrival, `compare_shaped_ppo.py` |
| C24 | "Uncertainty" was computed from the label it was scored against | Trained radiance-field ensemble scored on unseen views, `trained_field.py` |
| C25 | The detector was given the clean scan and was never run without an attack | Detector on consecutive scans, calibrated on clean pairs, `scan_consistency.py` |

## Limits

- Simulation only, with generators written for this study. Nothing here shows performance on recorded data or on a robot.
- "Supported" refers to the stated metric and baseline. Several baselines are deliberately simple.
- In *mechanism* rows a gain is expected from how the test is built. This also holds for C26, although the frozen protocol lists it as open: the liar always advertises the lowest cost, so the lowest-cost baseline always fails.
- C01 counts expanded nodes, not time, and running the network costs time. Its heuristic is not admissible: paths were 0.07% longer on average.
- C12 and C15 use one trained model and C21 three trained policies. The intervals cover scenes, not retraining.
- C09 needs 31% more steps than unobstructed shortest paths, C10 takes 47% longer and C17 routes are 17% longer.
- C11 still accepts 67% of goals in the wrong room: the validator does not check visual grounding.
  A later [room-map check](../followup/README.md#c11-room-check) addresses this.
- C14 and C20 assume that the causal model is known exactly.
- C18 is a point robot with static obstacles and known positions.
- C19 failed every "A after B" and every negated instruction in this study. The parser was extended afterwards and has its own tests; the reported numbers are for the earlier parser (`91a9786e`). No language model was used.
- C26 with three liars out of six selects a usable plan in 59% of cases.

---

## Navigation

- [DynNav project root](../../README.md)
