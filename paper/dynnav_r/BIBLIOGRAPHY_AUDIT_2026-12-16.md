# Bibliography identity and claim-placement audit — 2026-12-16

Scope: all 29 records in the shared bibliography were located in publisher,
institutional, proceedings, bibliographic-index or arXiv records. This is
an identity-level check (title, author identity and date/identifier as
available), plus a selective review of abstract-level relevance and the
citation placement in both drafts. It is not a full-text verification of
all numerical claims, every pagination field, citation exhaustiveness or novelty.

| BibTeX key | External record | Relevance / interpretation |
|---|---|---|
| `guo2023safereturn` | [Record](https://mengguo.github.io/personal_site/research) | High-probability return policy under probabilistic temporal tasks; prior art for safe return. |
| `stephens2024safeexploration` | [Record](https://link.springer.com/article/10.1007/s10514-024-10172-6) | GP-informed safe exploration and return probability; physical Spot trial in that work. Publisher correction changes figure numbering, not the method. |
| `xiao2020risk` | [Record](https://dblp.org/rec/journals/ral/XiaoDM20.html) | History-sensitive locomotion risk; direct constraint on novelty. |
| `jung2025contingency` | [Record](https://proceedings.mlr.press/v283/jung25a.html) | Nominal/contingency planning with nested MPPI; published conference record. |
| `srirangam2026scramppi` | [Record](https://arxiv.org/abs/2603.26995v1) | Version 1 explicitly supports reach-avoid contingency feasibility; preprint, not assumed peer-reviewed. |
| `han2026rcsp` | [Record](https://arxiv.org/abs/2605.26348) | Predictive bottleneck commitment and simulation limits; remove unverified review-status note. |
| `baldes2024fallible` | [Record](https://arxiv.org/abs/2405.11402) | Utilization-driven actuator degradation; precedent for action-dependent uncertainty. |
| `doan2022endogenous` | [Record](https://dblp.uni-trier.de/rec/journals/eor/Doan22.html) | Endogenous uncertainty in optimization; not robotics-specific efficacy. |
| `liu2021door` | [Record](https://researchportal.ip-paris.fr/en/publications/self-protective-motion-planning-for-mobile-manipulators-in-a-dyna/) | Dynamic door-closing workspace; neighboring prior art. |
| `perret1996events` | [Record](https://www.sciencedirect.com/science/article/pii/0921889095000860) | Nondeterministic environmental events and autonomous planning. |
| `kameyama2021active` | [Record](https://www.coord.c.titech.ac.jp/afada/) | Stochastic topology of an active modular environment; direct topology precedent. |
| `tao2024backup` | [Record](https://experts.illinois.edu/en/publications/backup-plan-constrained-model-predictive-control-with-guaranteed-/) | Backup-plan MPC; prior art for fallback feasibility. |
| `frenkel2026selfinduced` | [Record](https://ora.ox.ac.uk/objects/uuid%3A54b3105d-e2f3-408f-81e4-f632460fc835) | Coverage with self-induced obstacles; direct constraint on history/topology novelty. |
| `carmesin2023selfdeleting` | [Record](https://www.sciencedirect.com/science/article/pii/S1877750323002168) | Self-deleting graphs, traversal-dependent edge deletion. |
| `dvorak2025selfdeleting` | [Record](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ISAAC.2025.28) | Pathfinding on traversal-dependent graphs; deterministic deletion precedent. |
| `moldovan2012safe` | [Record](https://arxiv.org/abs/1205.4810) | Returnability and safe exploration in nonergodic MDPs. |
| `zhang2022online` | [Record](https://arxiv.org/abs/2302.05152) | Online uncertain-MDP planning with temporal tasks and safe-return constraints. |
| `papadimitriou1991shortest` | [Record](https://www.sciencedirect.com/science/article/pii/0304397591902632) | Unknown-map/Canadian-traveller precedent; exogenous uncertain topology. |
| `turchetta2016safemdp` | [Record](https://proceedings.neurips.cc/paper_files/paper/2016/hash/9a49a25d845a483fae4be7e341368e36-Abstract.html) | Safe exploration with GP model and returnability. |
| `li2006stateabstraction` | [Record](https://dblp.org/rec/conf/isaim/LiWL06.html) | State abstraction in MDPs; no novelty claim for generic aggregation. |
| `provan1983reliability` | [Record](https://epubs.siam.org/doi/10.1137/0212053) | Classical connectivity complexity. |
| `ball1983networkreliability` | [Record](https://onlinelibrary.wiley.com/doi/abs/10.1002/net.3230130210) | Classical stochastic network reliability bounds. |
| `hakobyan2020wasserstein` | [Record](https://snu.elsevierpure.com/en/publications/wasserstein-distributionally-robust-motion-planning-and-control-w/) | Distributionally robust motion planning with CVaR; extension only. |
| `lathrop2022wasserstein` | [Record](https://laro.lanl.gov/esploro/outputs/journalArticle/Distributionally-Safe-Path-Planning-Wasserstein-Safe/9916361571503761) | Wasserstein Safe RRT; extension only. |
| `zhou2025correlated` | [Record](https://arxiv.org/abs/2509.19559v2) | Correlated obstacle fields and Bayesian updates; primary category stat.ML, extension only. |

| `kaelbling1998pomdp` | [Record](https://www.sciencedirect.com/science/article/pii/S000437029800023X) | Publisher metadata and abstract; foundational POMDP belief-state planning; DOI 10.1016/S0004-3702(98)00023-X verified against University of Bologna record. |
| `blackmore2011chance` | [Record](https://ieeexplore.ieee.org/document/5970128/) | IEEE metadata and abstract, corroborated by MIT institutional record; joint trajectory failure constraints are distinct from snapshot connectivity; DOI 10.1109/TRO.2011.2161160. |

| `hellemo2018decision` | [Record](https://link.springer.com/article/10.1007/s10287-018-0330-0) | Open publisher HTML, sections 2–3 and opening of section 4 inspected; decision-dependent probability versus information revelation taxonomy. |
| `peeta2010predisaster` | [Record](https://www.sciencedirect.com/science/article/abs/pii/S0305054809003311) | Publisher abstract and bibliographic record; first-stage investments change link survival probabilities and post-disaster connectivity; not a full-text review. |

## Metadata corrections

- SCRAMPPI: cite the accessible version 1 explicitly because a secondary
  index lists a different later title and version 2 could not be opened.
- RCSP: remove the unsupported "Under review" designation; cite the
  accessible version 1 as an arXiv preprint.
- Zhou and Ceyhan: correct the primary subject from cs.RO to stat.ML
  and identify version 2.
- Add explicit printable arXiv notes (IEEEtran may omit eprint fields)
  and the PMLR proceedings URL.
- Stephens et al.: the publisher's correction
  [10.1007/s10514-024-10181-5](https://link.springer.com/article/10.1007/s10514-024-10181-5)
  corrects figure numbering only; the original article is updated.

## Remaining prior-art search

A targeted search for stochastic traversal-dependent topology and
action-conditioned return connectivity reconfirmed the self-deleting
graph literature. A further relevant routing paper,
[Stracca et al., Risk-Aware Routing for a Robot in a Shared Dynamic Environment](https://arpi.unipi.it/handle/11568/1345278),
is a candidate for full-text review before expanding the manuscript;
it is not claimed to be an equivalent problem or a validated comparison.
The older
[Provably safe robot navigation with obstacle uncertainty](https://journals.sagepub.com/doi/10.1177/0278364918778338)
also warrants review of the distinction between lifetime collision-risk
accounting and action-activated future safe-return topology.

No first-of-kind claim follows from this search. The existing main
manuscript correctly confines its claim to its declared independent
closure model and restricted ablation; the G1–G5 extension remains separate.
No manuscript metric or experimental artifact was changed.
Final venue-specific literature screening and human review remain required.
