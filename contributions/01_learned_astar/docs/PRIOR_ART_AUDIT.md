# Prior-art audit: oracle equivalence and publication claim boundary

## Corrêa, Pereira and Ritt (IJCAI 2018), Theorem 1

Source: [publisher full text, section 5](https://ijcai.org/Proceedings/2018/655), DOI 10.24963/ijcai.2018/655. Theorem 1 establishes optimal expansion for consistent admissible primary heuristic using the cost-adapted exact-distance tie-breaker g + h*epsilon. The authors also explicitly discuss overhead and non-admissible secondary heuristics.

On a unit-cost graph, adding epsilon to each edge gives h*epsilon(v) = (1+epsilon)d(v,t). Therefore g(v)+h*epsilon(v) = g(v)+d(v,t)+epsilon*d(v,t). With a finite graph, choose epsilon small enough that the last term never reverses ordering across different integer g+d values. This is equivalent to the lexicographic key (g+d,d) used by the C01 diagnostic oracle. Thus the oracle ordering is **not a new optimal-expansion strategy**. C01's formula |M|+C-m is a scoped, goal-counting unit-cost diagnostic of that established result. Do not claim a new general theorem. The contribution candidate is the use of this diagnostic to assess actual learned vs cheap tertiary ranking and its cost on recorded grids.

## Other direct overlap

- [Fukunaga, Expansion Counts under Standard A* Tie-Breaking Strategies on the Final Plateau, arXiv:2609.23293 (September 2026)](https://arxiv.org/abs/2609.23293): abstract reports pairwise incomparability of nine standard tie strategies even for positive-cost instances and consistent heuristics. Full text unavailable through the current retrieval route; do not infer theorem details or claim superiority of Euclidean in general.
- [Tolpin et al., IJCAI 2013](https://ijcai.org/proceedings/2013/106) and [Karpas et al., AIJ 2018](https://www.sciencedirect.com/science/article/pii/S0004370217301261) establish lazy and rational heuristic evaluation. C01 only defers finite deterministic secondary scores inside exact integer (f,h) buckets. The idea of selective computation is not novel; benchmark its implementation and failure modes.
- [Yonetani et al., ICML 2021](https://proceedings.mlr.press/v139/yonetani21a.html): differentiable search using learned guidance maps, with a different movement graph and learning role in the official example. See [comparator audit](NEURAL_ASTAR_COMPARATOR.md); official experiments are still unexecuted.

## Publication positioning

Do not claim first learned A*, first optimal tie-breaker, first lazy neural search, or guaranteed learned advantage. A defensible candidate is an empirical diagnostic and negative/mixed result study for consistent ALT grids, with transparent oracle headroom, strong classical baselines, exact path certificates, controlled future experiments and native runtime. A literature search cannot establish absence of other similar work; complete systematic review, preregistration and independent sites remain release gates.
