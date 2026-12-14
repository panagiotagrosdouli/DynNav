# Physical C01–C04 commissioning and evidence gate — 2026-12-11

**Status: no new physical trials; no ROS/Gazebo environment or robot attached to this session.** A recorded bag made by the dataset authors is not a DynNav-controlled trial. No automatic actuation or remote command publishing is authorized by this protocol.

## Before movement

Use a named physical platform with an authorized onsite operator, a controlled empty area, documented measured footprint, current firmware and ROS 2/Nav2 versions, conservative velocity/acceleration and stopping limits set by the safety reviewer, independently tested physical emergency stop and command timeout, independent manual stop authority and reviewed risk assessment. Keep the integrated research algorithm in shadow mode (read-only planning) until independent safety acceptance. Reuse the read-only ROS topic diagnostic in contributions/01_learned_astar/experiments/ros2_hardware_readiness.py; it does not prove TF correctness or physical safety. Validate time-indexed tf2 map–odom–base_link–scan transforms, extrinsics, clock basis, footprint and costmap inflation; verify no future information is consumed. Actual C02 coverage must be validated on independently collected sessions before any uncertainty-radius decision is treated as operational.

## Order of evaluation

1. Exact-head Python CI, official dataset replay and source-manifest review. Preserve all failures.
2. ROS 2 middleware GetPlan request-response and fail-closed tests, then isolated simulation/Gazebo with no physical actuation. Verify stale/missing sensor messages, unreachable base, blocked endpoints and planner refusal; a safe stop decision is not evidence that the hardware physically stopped.
3. Onsite shadow mode on the physical robot with recorded sensor inputs, compare baseline and candidate planners on synchronized observations without controlling motion. Independent reviewer checks planner IDs, outputs, time alignment, feasibility and emergency-stop readiness.
4. Only after independent engineering/safety approval, supervised low-risk physical navigation trials with a separate safety controller and predeclared stop/abort rules. No human as a moving obstacle in initial trials. No action-triggered closure that could trap a robot or person. Study controlled topology changes only in a reversible, externally managed test environment, with clear access and stop authority. Abort on unexpected motion, lost transforms/localization, stale observations, unsafe clearance, or any reviewer concern. Record aborts and invalid trials; no unattended experiments.

## Evidence per planned trial

Retain robot ID/model, code commit, dataset/map/model hashes, planner/plugin ID, randomized/counterbalanced block identifier, trial status including aborted/failed/invalid, operator and independent safety reviewer attestation, e-stop test, verified footprint and frame/clock calibration report, original bag/metadata and hashes, planner trace and hashes, controller commands, localization estimate, independent GT, physical stop/return outcome, incident and validity reason. Read-only validator at contributions/01_learned_astar/experiments/validate_physical_evidence.py provides a structural C01 starting point; extend modes for C02–C04 and retain actual review, never generate signed attestations. Logs must not contain unrelated personal data. Record physical movement only if actually performed with active named planner and independently checked synchronized evidence.

## Open infrastructure

Issue #298: exact-head GitHub Actions fails before steps; owner must inspect check annotations, runner availability and Actions usage/budget/payment. No diagnosis of billing is inferred; no changes to spending, permissions or runner trust. Full CI is mandatory before merge. Physical commissioning requires a real robot and authorized onsite reviewer. Gazebo success would still not establish physical efficacy. Until then all three stages remain unverified.
