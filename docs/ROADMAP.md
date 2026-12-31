# Research roadmap

Reviewed 2026-12-31. The order is the order of work. Nothing here is a result.

## The question

Can a robot reach its goal without losing the ability to return, when its own actions change which routes stay open?

C04 (returnability), C05 (safe mode), C07 (exploration), C18 (safety filter) and C27 (theory) serve this question directly. C01, C02, C03 and C06 supply search, uncertainty, risk and resources. The other tracks are separate studies. They stay runnable, but they do not carry the main claim.

## 1. Repeated live missions

One recorded mission per robot shows that the system runs, not how reliably. Repeat paired missions in Gazebo with matched conditions and an alternating policy order, and keep every attempt, start-up failures included. Tracking: [#635](https://github.com/panagiotagrosdouli/DynNav/issues/635), [#640](https://github.com/panagiotagrosdouli/DynNav/issues/640).

Done when: success rates with intervals exist, and the applied policy is read back from each run.

## 2. Hazards that are learned, not given

Estimate closure probabilities from observed closures, and measure how much planning quality is lost when they are wrong. Start from the [finite-sample theory](research/G1_FINITE_SAMPLE_THEORY.md) and the Beta-Binomial baseline.

Done when: the study states how many observations are needed before history-aware planning beats the state-only baseline.

## 3. Maps that we did not draw

Repeat the main comparison on public recorded maps, with the map list fixed before the run.

Done when: results are reported per map, failures included.

## 4. A physical robot

Follow the [validation plan](PHYSICAL_ROBOT_VALIDATION_PLAN.md) and the [checklist](HARDWARE_VALIDATION_CHECKLIST.md). This needs a robot, a supervised space and an emergency stop.

Done when: raw logs of all attempts are retained and an operator other than the author has repeated one condition.

## Rules for every study

1. Write the protocol and commit it before the final run.
2. Keep development seeds and final seeds apart.
3. State the smallest effect that would matter before looking.
4. Report failures and results that did not hold.
