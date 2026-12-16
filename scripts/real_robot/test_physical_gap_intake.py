import json
import tempfile
from pathlib import Path
import unittest
import hashlib
from physical_gap_intake import energy,rl,paired,inspect
from independent_semantic_failure import annotation_report

SOURCE={"s":{"session_id":"session","robot_id":"robot","site_id":"site","clock_basis":"hardware"}}
def common():
    return dict(source_id="s",session_id="session",robot_id="robot",site_id="site",record_locator="fixture")

class Contracts(unittest.TestCase):
    def test_energy_units_and_gap(self):
        rows=[]
        for t in (0,1_000_000_000,4_000_000_000):
            rows.append(dict(common(),clock_basis="hardware",measurement_kind="measured_voltage_current_rssi",
                stamp_ns=t,voltage_stamp_ns=t,current_stamp_ns=t,rssi_stamp_ns=t,
                voltage_V=12.,discharge_current_A=3.,rssi_dBm=-60.))
        r=energy(rows,SOURCE)["sessions"][0]
        self.assertAlmostEqual(r["integrated_discharge_Wh"],.01)
        self.assertEqual(r["gaps_excluded"],1)
        rows[0]["rssi_stamp_ns"]=1
        with self.assertRaises(ValueError):energy(rows,SOURCE)

    def test_rl_missing_reward_rejected(self):
        row=dict(common(),action_origin="logged_command",reward_origin="derived")
        with self.assertRaises(ValueError):rl([row],SOURCE)

    def test_return_censoring(self):
        row=dict(common(),pair_id="p",trial_id="t",protocol_id="p",reviewer_a="a",reviewer_b="b",
                 matched_setup_id="m",intervention_log_locator="x",ground_truth_locator="y",
                 arm="control",observed=False,outcome="failure",start_ns=0,end_ns=1,
                 safe_region_reference="safe",return_attempt_observed=False)
        with self.assertRaises(ValueError):paired([row],SOURCE,"paired_return")
        row["outcome"]="censored"
        other=dict(row,trial_id="u",arm="intervention",observed=True,outcome="success",return_attempt_observed=True)
        self.assertEqual(paired([row,other],SOURCE,"paired_return")["censored_pairs"],1)

    def test_annotation_source_contract(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"annotations.json"
            p.write_text(json.dumps({
                "rosbag2_2024_05_15-01_10_46":{"task_instruction":"fixture","failures":[{"timestamp":"0;29","failure_explanation":"fixture","recovery_description":"fixture"}]},
                "rosbag2_2024_05_16-01_10_46":{"task_instruction":"fixture","failures":[]}
            }))
            r=annotation_report(p)
            self.assertEqual(r["annotated_events"],1)
            self.assertEqual(len(r["format_anomalies"]),1)
            self.assertEqual(len(r["day_disjoint_folds"]),2)

    def test_original_plural_explanation_key(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"annotations.json"
            row={"timestamp":"2:58","failure_explanations":"fixture","recovery_description":"fixture"}
            data={"rosbag2_2024_05_15-01_10_46":{"task_instruction":"fixture","failures":[row]},
                  "rosbag2_2024_05_16-01_10_46":{"task_instruction":"fixture","failures":[]}}
            p.write_text(json.dumps(data))
            r=annotation_report(p)
            self.assertEqual(r["annotated_events"],1)
            self.assertEqual(r["format_anomalies"][0]["original_key"],"failure_explanations")
            row["failure_explanation"]="conflicting fixture"
            p.write_text(json.dumps(data))
            with self.assertRaises(ValueError):annotation_report(p)
