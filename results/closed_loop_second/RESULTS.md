# Second series for C12 and C23

1,500 drives in Gazebo. Every scene was driven three times, once with each method. [Protocol](../../scripts/closed_loop/protocol_second.yaml), committed before the first drive. [What it means](README.md).

| Job | Plain | Simple method | Contribution | Against plain | Against simple |
|---|---:|---:|---:|---|---|
| C12 · cross between two carts | 110/200 | 162/200 | 137/200 | better, p = 0.001 | worse, p < 0.001 |
| C23 · drive behind boxes, 3% wrong depth readings | 134/150 | 146/150 | 145/150 | no difference shown, p = 0.053 | no difference shown, p = 1.000 |
| C23 · the same, 30% wrong depth readings | 128/150 | 137/150 | 133/150 | no difference shown, p = 0.458 | no difference shown, p = 1.000 |

Drives that broke: 0. All drives: [trials.jsonl](trials.jsonl).
