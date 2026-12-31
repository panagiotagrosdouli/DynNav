# Literature review

Searched on 2026-12-31 through web search, arXiv and Crossref. New records were checked for title, authors and identifier. Except where noted, abstracts and search extracts were read, not full papers. A search cannot prove novelty.

| Area | What is already known | Relation to this work | What was still open |
|---|---|---|---|
| Autonomous navigation, Nav2 | Behaviour trees with exchangeable planners and controllers ([Macenski et al. 2020](https://doi.org/10.1109/IROS45743.2020.9341207)) | Platform of our earlier plugin | Nothing there models closures caused by the robot |
| Dynamic topology hazards | Edges are blocked by chance and seen on arrival: Canadian traveller problem ([Papadimitriou and Yannakakis 1991](https://doi.org/10.1016/0304-3975(91)90263-2)), PSPACE-complete ([Fried et al. 2013](https://doi.org/10.1016/j.tcs.2013.03.016)); waiting and observing ([Sahak et al. 2026](https://arxiv.org/abs/2609.21008)) | Same random topology | There the blockage does not depend on the robot's own steps |
| Topology changed by the traveller | Self-deleting graphs: edges vanish for certain ([Dvořák et al. 2025](https://doi.org/10.4230/LIPIcs.ISAAC.2025.28)) | Closest graph model | Closures that happen only with some probability, judged by the way back |
| History-dependent planning | Robot risk is not additive and depends on history ([Xiao et al. 2020](https://doi.org/10.1109/LRA.2020.2974434)); non-Markovian rewards are handled by a larger state ([Thiébaux et al. 2006](https://doi.org/10.1613/jair.1676)) | We use the same state augmentation; it is not our contribution | **When the added state changes the chosen path, and a test for it** |
| Safe return | Return as a condition for exploration ([Moldovan and Abbeel 2012](https://arxiv.org/abs/1205.4810)); return constraints in unknown MDPs ([Zhang and Guo 2022](https://doi.org/10.1109/CDC51059.2022.9993378)); dead-end prediction ([Rajagopal et al. 2025](https://arxiv.org/abs/2511.12778)) | Same goal | Which part of the past the return depends on |
| Risk-aware planning | Chance constraints ([Blackmore et al. 2011](https://doi.org/10.1109/TRO.2011.2161160)); axioms for risk measures ([Majumdar and Pavone 2020](https://doi.org/10.1007/978-3-030-28619-4_10)) | We use log-reliability | Loss that is a set function of the triggers |
| Belief-space planning | Planning over uncertain position ([Prentice and Roy 2009](https://doi.org/10.1177/0278364909341659)) | Not needed here: position is known | Uncertain triggers remain open |
| Stochastic shortest path, MDP, POMDP | General theory ([Bertsekas and Tsitsiklis 1991](https://doi.org/10.1287/moor.16.3.580); [Kaelbling et al. 1998](https://doi.org/10.1016/S0004-3702(98)00023-X)) | Our problem is a special case with state (position, active set) | Structure that makes the set unnecessary |
| Active perception | Choosing actions in order to see more ([Bajcsy et al. 2016](https://arxiv.org/abs/1603.02729)) | Future work: observing doors | Not addressed here |
| Uncertainty-aware estimation | Distributions that depend on decisions ([Doan 2022](https://dblp.org/rec/journals/eor/Doan22.html)) | Closure probabilities are learned from counts | How few observations suffice for a useful plan |
| Set-valued path costs | Fewest colours on a path is NP-hard ([Yuan et al. 2005](https://doi.org/10.1109/INFCOM.2005.1498549)); minimum constraint removal ([Hauser 2014](https://doi.org/10.1177/0278364913507795)); bounds for non-additive resources ([Parmentier 2017](https://arxiv.org/abs/1504.07880)) | Source of our hardness proof, and of the search style | A bound from network reliability that also certifies memoryless plans |
| Network reliability | Exact connectivity is hard; cut bounds are classical ([Ball and Provan 1983](https://doi.org/10.1002/net.3230130210)) | Prop. 1 is an elementary bound of this family | Its use as a price on triggers during planning |

## What is new, and what is not

- **Not new:** adding activated hazards to the state, returnability as a goal, topology that depends on the path, cut bounds, A* with dominance.
- **We believe new:** the condition under which the added state never changes the decision; the certificate from one evaluation; the measurement of how often history is needed; the correction of our earlier evidence.
