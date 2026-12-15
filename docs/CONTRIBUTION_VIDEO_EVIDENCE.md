# Original contribution simulation video evidence

The dedicated ROS 2 Jazzy / Gazebo Harmonic / Nav2 matrix selects C01–C26. Video mode records original X11 frames during the scoped mission or diagnostic. C24–C26 have scoped mission candidates, pending runtime verification; C27 is theory, not a 27th robot; its separate [reference workflow](../.github/workflows/c27-live-reference.yml) captures a live-map, read-only experiment on the C04 platform. Scope `theory_reference` and the C27 identity must agree; the publisher places its GIF and manifest in `reference/`, never under a fabricated robot model. A video does not prove algorithmic success.

Use the dedicated-robot-nav2 workflow with record_video=true. Every job retains its original MP4, GIF excerpt, logs, reports and video_evidence.json when capture succeeds. Failed missions remain failed. Startup failures before recording have no video evidence.

Download and independently inspect each original artifact and its digest, then run:

    python3 scripts/dedicated_robot/video_evidence.py publish --artifact /path/to/extracted/artifact --artifact-url https://github.com/panagiotagrosdouli/DynNav/actions/runs/RUN_ID/artifacts/ARTIFACT_ID

Review and commit the README, GIF and provenance JSON. The primary video is the default arm; retain C22 fixed-target separately. Artifacts expire; use reviewed release assets for durable full MP4s. The script does not upload or independently authenticate the remote artifact. Existing commissioning clips remain historical.

Real recorded data and generated Gazebo observations remain separate. See configs/contributions/dataset_program.json and docs/DATASET_EXECUTION_PROGRAM.md for task-specific sources, evidence and unresolved gates. Do not redistribute restricted raw data. Physical validation requires equipment and separate evidence.
