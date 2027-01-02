# Robots that drive with their own algorithm

19 robots, 760 drives in Gazebo. In each scene the robot drives once with its contribution and once with a plain alternative. [Protocol](../../scripts/closed_loop/protocol.yaml), committed before the first of these drives.

**The contribution helps in 12 of 19 robots.** For the others no difference was shown. **The plain alternative ignores the problem.** Against a simple method that looks at it, only C19 finished more often: [third series](../closed_loop_strong/README.md).

| Robot | Its algorithm decides | Plain alternative | Job | Done with | Done plain | p (Holm) | Result |
|---|---|---|---|---:|---:|---:|---|
| C05 | Speed, from the risk that the lidar sees | Full speed | Pass a crossing person without touching | 18/20 | 0/20 | < 0.001 | helps |
| C06 | Route with charging stops | Shortest route | Reach the goal before the battery is empty | 20/20 | 10/20 | 0.016 | helps |
| C08 | When to stop trusting the wheels | Trusts the wheels | Drive a corridor while odometry is attacked | 20/20 | 0/20 | < 0.001 | helps |
| C09 | Who goes first | Everybody takes the shortest route | Four robots cross one room without touching | 20/20 | 2/20 | < 0.001 | helps |
| C10 | Speed near people | Full speed | Pass two people slowly enough | 20/20 | 0/20 | < 0.001 | helps |
| C11 | Whether to accept a proposed goal | Accepts any confident answer | Go to the requested place | 20/20 | 9/20 | 0.009 | helps |
| C12 | When to cross, from predicted carts | Crosses when the lane is clear now | Cross between two carts | 11/20 | 10/20 | 1.000 | not shown |
| C13 | Commands, from a learned motion model | Nominal motion model | Drive blind to a point on worn wheels | 20/20 | 8/20 | 0.005 | helps |
| C14 | Which faulty part to correct | The part with the largest change | Drive a corridor with one faulty part | 20/20 | 8/20 | 0.005 | helps |
| C15 | When to back away, from events | Compares 3 Hz camera frames | Get out of a rolling ball's way | 17/20 | 17/20 | 1.000 | not shown |
| C16 | Steering, learned by three robots | Steering learned by one robot | Reach goals on all sides | 20/20 | 17/20 | 1.000 | not shown |
| C17 | Route through rooms and doors | Takes the door towards the goal | Reach a room without a detour | 20/20 | 14/20 | 0.188 | not shown |
| C18 | Correction of every speed command | Uncorrected commands | Pass pillars without touching | 20/20 | 3/20 | < 0.001 | helps |
| C19 | Stops, read from a written order | Place names in list order | Visit the ordered places in order | 20/20 | 1/20 | < 0.001 | helps |
| C20 | Recovery, from the failure report | Always drives around | Recover from one of three failures | 20/20 | 13/20 | 0.109 | not shown |
| C23 | Route on a Gaussian map | Route on raw depth points | Reach a goal behind boxes | 16/20 | 20/20 | 0.625 | not shown |
| C24 | Where to look next | The nearest new places | Learn the depth of a scene | 14/20 | 13/20 | 1.000 | not shown |
| C25 | When to distrust the lidar | Believes every scan | Stop before a box that an attacker hides | 20/20 | 5/20 | < 0.001 | helps |
| C26 | Which proposed route to drive | The cheapest offer | Reach the goal although one robot lies | 20/20 | 0/20 | < 0.001 | helps |

Read this with care:

- **The scenes contain the problem** that the contribution is meant for, so the plain robot often fails by design. The table does not say how often such a problem occurs.
- **Simulation only.** Most of these robots know their position from the simulator; the [protocol](../../scripts/closed_loop/protocol.yaml) lists which. [Each mission's text](../../scripts/closed_loop/missions.py) says what is simulated in software, such as the battery in C06 and the stand-in for a vision-language model in C11.
- The contact check was made finer after these drives. The 98 drives where it could matter were repeated, and no outcome changed.
- **Repeated on 2 January 2027.** The code of eleven robots had been corrected, so their 440 drives ran again: [repeat_2027-01-02.jsonl](repeat_2027-01-02.jsonl). Ten robots finished exactly the same scenes. C23 reached 18/20 instead of 16/20, which still shows no benefit over 20/20. Some of its plain drives moved a little too, so the correction is not the only possible reason. The table keeps the registered drives.
- **C12 and C23 were repaired and driven again**, 1,500 drives with a stronger simple method next to them: [second series](../closed_loop_second/README.md). C12 then helps, but less than the simple method. C23 still shows no benefit.
- C01–C04, C07, C21 and C22 are not listed because they already drive in their [ROS 2 missions](../mission_repeats/RESULTS.md).

All drives: [trials.jsonl](trials.jsonl). To repeat them: [guide](../../scripts/closed_loop/README.md).
