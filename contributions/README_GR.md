<h1 align="center">DynNav · Ερευνητικό πρόγραμμα</h1>
<p align="center">Σχεδιασμός · Μάθηση · Αντίληψη · Αυτόνομη ρομποτική</p>

[English](README.md) · [Κεντρικό έργο](../README_GR.md) · [Αναλυτικά τεκμήρια](PROGRAMME_RECORD_GR.md)

![Ερευνητικός χάρτης](../assets/readme/dynnav_living_map.svg)

## Επιστημονικό αντικείμενο

Το πρόγραμμα συνδέει σχεδιασμό, αντίληψη, μάθηση και συνεργατική ρομποτική. Η κεντρική δημοσιευτική κατεύθυνση DynNav-R αφορά την επιστροφή υπό μεταβολές τοπολογίας που ενεργοποιούνται από ενέργειες. Ο κατάλογος περιλαμβάνει 27 καταχωρισμένες κατευθύνσεις: 26 υπολογιστικές συνεισφορές και τη θεωρητική πρόταση C27. Οι κατευθύνσεις δεν αποτελούν ισοδύναμα επικυρωμένους επιστημονικούς ισχυρισμούς.

## Πώς να χρησιμοποιήσεις τον κατάλογο

| Αν θέλεις να… | Άνοιξε |
|---|---|
| Διαβάσεις την επιστημονική περίληψη | Το README της μεθόδου στη στήλη **Μέθοδος** |
| Ελέγξεις ρομπότ ή προσομοίωση | Το README **Ρομπότ** της ίδιας γραμμής |
| Εκτελέσεις τον υπολογιστικό κατάλογο | Το [registry C01–C26](../configs/contributions/registry.yaml) |
| Ελέγξεις ωριμότητα και όρια τεκμηρίωσης | Το [αρχείο τεκμηρίων](PROGRAMME_RECORD_GR.md) και τον [πίνακα ωριμότητας](../docs/CONTRIBUTION_MATURITY_MATRIX.md) |

Οι C01–C26 είναι εκτελέσιμες υπολογιστικές συνεισφορές· η C27 είναι θεωρητική πρόταση και δεν ανήκει στο executable registry.

## Ερευνητικές κατευθύνσεις

### Αναζήτηση, αβεβαιότητα και ασφάλεια αποστολής

| ID | Μέθοδος | Πλατφόρμα |
|---|---|---|
| C01 | [Μαθημένη ευρετική A*](01_learned_astar/README.md) | [Ρομπότ](01_learned_astar/robot/README.md) |
| C02 | [Βαθμονόμηση αβεβαιότητας](02_uncertainty_calibration/README.md) | [Ρομπότ](02_uncertainty_calibration/robot/README.md) |
| C03 | [Σχεδιασμός υπό κίνδυνο](03_belief_risk_planning/README.md) | [Ρομπότ](03_belief_risk_planning/robot/README.md) |
| C04 | [Μη αναστρεψιμότητα και επιστροφή](04_irreversibility_returnability/README.md) | [Ρομπότ](04_irreversibility_returnability/robot/README.md) |
| C05 | [Εποπτικός έλεγχος](05_safe_mode_navigation/README.md) | [Ρομπότ](05_safe_mode_navigation/robot/README.md) |
| C06 | [Ενέργεια και συνδεσιμότητα](06_energy_connectivity/README.md) | [Ρομπότ](06_energy_connectivity/robot/README.md) |
| C07 | [Ενεργή εξερεύνηση](07_next_best_view/README.md) | [Ρομπότ](07_next_best_view/robot/README.md) |

### Ασφαλής, συνεργατική και ανθρωποκεντρική αυτονομία

| ID | Μέθοδος | Πλατφόρμα |
|---|---|---|
| C08 | [Ανίχνευση εισβολών](08_security_ids/README.md) | [Ρομπότ](08_security_ids/robot/README.md) |
| C09 | [Συντονισμός ρομπότ](09_multi_robot/README.md) | [Ρομπότ](09_multi_robot/robot/README.md) |
| C10 | [Ανθρωποκεντρική πλοήγηση](10_human_language_ethics/README.md) | [Ρομπότ](10_human_language_ethics/robot/README.md) |
| C11 | [Πλοήγηση όρασης και γλώσσας](11_vlm_navigation_agent/README.md) | [Ρομπότ](11_vlm_navigation_agent/robot/README.md) |

### Μάθηση, αντίληψη και αναπαράσταση περιβάλλοντος

| ID | Μέθοδος | Πλατφόρμα |
|---|---|---|
| C12 | [Μοντέλα διάχυσης κατάληψης](12_diffusion_occupancy/README.md) | [Ρομπότ](12_diffusion_occupancy/robot/README.md) |
| C13 | [Λανθάνοντα μοντέλα κόσμου](13_latent_world_model/README.md) | [Ρομπότ](13_latent_world_model/robot/README.md) |
| C14 | [Αιτιώδης απόδοση κινδύνου](14_causal_risk_attribution/README.md) | [Ρομπότ](14_causal_risk_attribution/robot/README.md) |
| C15 | [Νευρομορφική αντίληψη](15_neuromorphic_sensing/README.md) | [Ρομπότ](15_neuromorphic_sensing/robot/README.md) |
| C16 | [Ομοσπονδιακή μάθηση](16_federated_nav_learning/README.md) | [Ρομπότ](16_federated_nav_learning/robot/README.md) |
| C17 | [Τοπολογικοί σημασιολογικοί χάρτες](17_topological_semantic_maps/README.md) | [Ρομπότ](17_topological_semantic_maps/robot/README.md) |

### Ασφάλεια, συλλογιστική και ενισχυτική μάθηση

| ID | Μέθοδος | Πλατφόρμα |
|---|---|---|
| C18 | [Τυπικές ασπίδες ασφάλειας](18_formal_safety_shields/README.md) | [Ρομπότ](18_formal_safety_shields/robot/README.md) |
| C19 | [Σχεδιασμός αποστολής με LLM](19_llm_mission_planner/README.md) | [Ρομπότ](19_llm_mission_planner/robot/README.md) |
| C20 | [Πολυτροπική εξήγηση αποτυχίας](20_multimodal_failure_explainer/README.md) | [Ρομπότ](20_multimodal_failure_explainer/robot/README.md) |
| C21 | [Πλοήγηση PPO](21_ppo_navigation_agent/README.md) | [Ρομπότ](21_ppo_navigation_agent/robot/README.md) |
| C22 | [Σταδιακή ενισχυτική μάθηση](22_curriculum_rl/README.md) | [Ρομπότ](22_curriculum_rl/robot/README.md) |

### Τρισδιάστατη αναπαράσταση και συλλογική ανθεκτικότητα

| ID | Μέθοδος | Πλατφόρμα |
|---|---|---|
| C23 | [Gaussian splatting](23_gaussian_splatting_mapper/README.md) | [Ρομπότ](23_gaussian_splatting_mapper/robot/README.md) |
| C24 | [Αβεβαιότητα NeRF](24_nerf_uncertainty/README.md) | [Ρομπότ](24_nerf_uncertainty/robot/README.md) |
| C25 | [Ανθεκτικότητα σε επιθέσεις](25_adversarial_attack_simulator/README.md) | [Ρομπότ](25_adversarial_attack_simulator/robot/README.md) |
| C26 | [Συναίνεση σμήνους](26_swarm_consensus/README.md) | [Ρομπότ](26_swarm_consensus/robot/README.md) |

### Θεωρητική έρευνα

| ID | Μέθοδος | Πλατφόρμα |
|---|---|---|
| C27 | [Θεωρία ανακτησιμότητας](27_Recoverability_Theory/README.md) | Θεωρητική πρόταση |

## Μεθοδολογία αξιολόγησης

Διακρίνονται οι συνθετικοί έλεγχοι, η αξιολόγηση καταγραφών, η προσομοίωση και η φυσική επικύρωση. Για κάθε κατεύθυνση, τα αναλυτικά αποτελέσματα και οι περιορισμοί διατηρούνται στο [αρχείο τεκμηρίων](PROGRAMME_RECORD_GR.md) και στον [δίγλωσσο κατάλογο](../docs/AUTHENTIC_CONTRIBUTION_INDEX.md).

## Αναπαραγωγή

```bash
python scripts/run_contribution_suite.py --output-dir results/contribution_suite/c01-c26  # C01–C26 · η C27 είναι θεωρητική
```

Η C27 είναι θεωρητική πρόταση εκτός του εκτελέσιμου μητρώου. [Μητρώο](../configs/contributions/registry.yaml) · [Πίνακας ωριμότητας](../docs/CONTRIBUTION_MATURITY_MATRIX.md).

---

## Navigation

- [DynNav project root](../README.md)
- [Parent directory guide](README.md)
