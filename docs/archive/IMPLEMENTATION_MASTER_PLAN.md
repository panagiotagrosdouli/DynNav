# Integration order

1. Reconcile the fleet and planner branches with main. Preserve original failures and validate bag digests, timestamps, transforms and sensor topics against run IDs.
2. Load the Atlas checkpoint with the same coordinate transform and free-space policy. Replay identical start/goal pairs with classical and neural tie breaking. Record invocation counts, controller failures, collision clearance and independent world poses.
3. For Clarity, freeze a collection-level holdout and validate the abstention rule on separate calibration data. Collect aligned images and independent annotations before testing generated explanations.
4. Execute the [per-track work queue](../research_tasks.json) on pinned datasets. Require source verification, baseline comparisons and dedicated mission logs before advancing individual claims. Publish failures and keep hardware trials separate.
