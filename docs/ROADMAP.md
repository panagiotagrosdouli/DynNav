# Research roadmap

Reviewed 2026-12-31. The order is the order of work. Nothing here is a result.

## The question

Can a robot reach its goal without losing the ability to return, when its own actions change which routes stay open?

C04 (returnability), C05 (safe mode), C07 (exploration), C18 (safety filter) and C27 (theory) serve this question directly. C01, C02, C03 and C06 supply search, uncertainty, risk and resources. The other tracks are separate studies. They stay runnable, but they do not carry the main claim.

## Done

- **When is history needed?** Settled for independent closures and known triggers: [paper](../paper/hazard_interaction/README.md). Closure probabilities learned from ten observations already suffice for a useful memoryless plan there.
- **Maps that we did not draw:** five published floor plans, no difference between planners. The hazards on them were still ours.

## 1. Repeated live missions

Every robot has [repeated its own mission ten times](../results/mission_repeats/RESULTS.md), and all 270 runs finished. What is missing is a comparison between planners in the robots' own scenes. Repeat paired missions in Gazebo with matched conditions and an alternating policy order, and keep every attempt, start-up failures included. Tracking: [#635](https://github.com/panagiotagrosdouli/DynNav/issues/635), [#640](https://github.com/panagiotagrosdouli/DynNav/issues/640).

Done when: success rates with intervals exist, and the applied policy is read back from each run.

## 2. Triggers that are not known

The current study assumes that the robot knows which step closes which door. Learn that from logs, and start from the [finite-sample theory](research/G1_FINITE_SAMPLE_THEORY.md).

Done when: the study states how wrong the trigger map may be before pricing it does harm.

## 3. Closures with a common cause

Prices per trigger assume independence. Find bounds that survive a shared cause, such as a fire alarm that shuts several doors.

Done when: a certificate exists for the correlated model, or a counterexample shows that one evaluation cannot give it.

## 4. A physical robot

Follow the [validation plan](PHYSICAL_ROBOT_VALIDATION_PLAN.md) and the [checklist](HARDWARE_VALIDATION_CHECKLIST.md). This needs a robot, a supervised space and an emergency stop.

Done when: raw logs of all attempts are retained and an operator other than the author has repeated one condition.

## Rules for every study

1. Write the protocol and commit it before the final run.
2. Keep development seeds and final seeds apart.
3. State the smallest effect that would matter before looking.
4. Report failures and results that did not hold.
