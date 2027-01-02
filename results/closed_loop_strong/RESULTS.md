# Twelve contributions against stronger simple methods

1,200 drives in Gazebo, the same scenes for both. [Protocol](../../scripts/closed_loop/protocol_strong.yaml), committed before the first drive. [What it means](README.md).

| Robot | Job | Simple method | Done, simple | Done, contribution | Seconds, simple / contribution | p (Holm) | Better |
|---|---|---|---:|---:|---:|---:|---|
| C05 | Pass a crossing person without touching | Stop while anything in front is nearer than 1 m | 50/50 | 47/50 | 17 / 17 | 1.000 | not shown |
| C06 | Reach the goal before the battery is empty | Nearest useful station when the battery will not last | 50/50 | 50/50 | 30 / 30 | 1.000 | not shown |
| C08 | Drive a corridor while odometry is attacked | Average difference of wheels and gyro over one second | 50/50 | 50/50 | 15 / 15 | 1.000 | not shown |
| C09 | Four robots cross one room without touching | One robot crosses at a time | 50/50 | 50/50 | 74 / 39 | 1.000 | not shown |
| C10 | Pass two people slowly enough | A quarter of full speed within 1.6 m | 50/50 | 50/50 | 47 / 47 | 1.000 | not shown |
| C11 | Go to the requested place | The same answer must come twice | 48/50 | 50/50 | 9 / 9 | 1.000 | not shown |
| C13 | Drive blind to a point on worn wheels | One correction factor for each wheel | 46/50 | 50/50 | 8 / 8 | 1.000 | not shown |
| C14 | Drive a corridor with one faulty part | Blame a slow wheel, otherwise the gyro | 50/50 | 50/50 | 33 / 33 | 1.000 | not shown |
| C18 | Pass pillars without touching | Obstacles push the robot away | 47/50 | 47/50 | 24 / 24 | 1.000 | not shown |
| C19 | Visit the ordered places in order | Places in the order of the text | 25/50 | 50/50 | 22 / 22 | < 0.001 | contribution |
| C25 | Stop before a box that an attacker hides | Alarm when a scan loses 3% of its returns | 50/50 | 50/50 | 17 / 17 | 1.000 | not shown |
| C26 | Reach the goal although one robot lies | The offer with the middle cost | 50/50 | 50/50 | 22 / 22 | 1.000 | not shown |

Seconds are medians over the scenes that both finished. For C13 they are the length of the planned drive.

Drives that broke: 0. All drives: [trials.jsonl](trials.jsonl).
