# Do the contributions beat a stronger simple method?

In the [first series](../closed_loop/RESULTS.md), twelve contributions beat a plain robot that ignores the problem. Here each of them meets a method of a few lines that does look at the problem. [Table and tests](RESULTS.md) · [the twelve methods](../../scripts/closed_loop/strong.py)

## Answer

- **Eleven of the twelve are not shown to be better.** In seven jobs both methods finish all 50 scenes.
- **C19 is better:** 50 of 50 written orders, against 25 for visiting places in the order of the text. The orders contain "after" and "do not enter", which C19 was written to read.
- **C09 finishes no more often, but sooner:** 39 s against 74 s, and it was faster in 48 of 50 scenes. The simple method lets one robot cross at a time. Time was described, not tested.
- C05 touched the person in 3 of 50 scenes. Stopping at 1 m never did. The difference is not significant.
- C18 and its simple rival sometimes stand still before a pillar for the rest of the time. Neither touched one.

So these jobs need a method for their problem, but most do not need the one of the contribution.

## Read this with care

- **Not shown is not the same as equal.** When both finish 50 of 50, a real difference of a few percent can stay hidden.
- **The jobs may be too easy.** They were written for the first series. A harder job could still separate the methods. Nobody has shown one yet.
- The simple methods know which problem the scene contains. So do the contributions.
- C11 uses a stand-in for a vision-language model, and C06 a model of a battery. Simulation only.

## What follows

A claim that one of these contributions improves navigation needs a job in which the simple method fails. For C05, C06, C08, C10, C11, C13, C14, C18, C25 and C26 there is none so far.

## Repeat it

```bash
python scripts/closed_loop/strong.py --ids C18 --seeds 1-3 --show        # a few scenes
python scripts/closed_loop/strong.py --out my_trials.jsonl               # all 1,200 drives, an hour on two cores
python scripts/closed_loop/report_strong.py                              # rebuild the table
```

It needs the same programs as the [first series](../../scripts/closed_loop/README.md#run-it).
