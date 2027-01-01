# When Must a Robot Remember What It Triggered?

The current manuscript. It asks when a robot whose actions shut doors behind it must carry that history while it plans.

**Answer:** only when closures that are harmless one by one can cut the way back together. Otherwise a planner that searches positions and prices each trigger is exactly optimal. In simulation the interacting case was rare.

| File | Holds |
|---|---|
| [`main.tex`](main.tex), [`references.bib`](references.bib) | The paper |
| [`make_assets.py`](make_assets.py) | Writes every number, table and figure into [`generated/`](generated/) |
| [`generated/provenance.json`](generated/provenance.json) | Each number of the text and the result field it comes from |
| [`LITERATURE.md`](LITERATURE.md) | Literature review: known results, relation, gap |

```bash
python -m pip install -e ".[dev]"
scripts/reproduce_interaction_paper.sh          # checks, statistics, tables, PDF
scripts/reproduce_interaction_paper.sh --full   # also reruns every world
```

Experiments, protocols and limits: [`research_experiments/interaction`](../../research_experiments/interaction/README.md). Not submitted or peer reviewed.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
