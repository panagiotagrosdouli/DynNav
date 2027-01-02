# Contribution runs of 2 January 2027

One synthetic run of C01 to C26 with the code after the repairs taken from pull requests #213 and #240. All 26 passed. [Summary](summary.md)

Compared with the code just before, 21 of the 25 files for C02 to C26 would be the same. These changed:

| Contribution | Why |
|---|---|
| C14 | Attribution now compares an accuracy with its healthy value 1, not with 0. Correct causes: 3 of 5, before 2 of 5 |
| C16 | Privacy noise is now added to the clipped change of each robot, on the server. Error with noise: about 1.13 to 1.15, without noise 0.31 |
| C20 | The report no longer earns points for a confidence number that nobody had calibrated. Score 0.54, before 0.70 |
| C23 | The spread of a merged Gaussian follows the formula of a mixture |
| C25 | The random start of the PGD attack now follows a seed |

These are small checks of the code, not evidence about robots. `manifest.json` names the working commit; its changes are part of the pull request that added this folder.
