import tempfile
import unittest
from pathlib import Path

from c06_external_observations import battery_report


class BatteryContractTest(unittest.TestCase):
    def test_group_disjoint_and_no_invented_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"source.csv"
            rows=["battery,counter,cycletime,date,mintemperature,maxtemperature,totaldischarge"]
            for i in range(5):
                for counter,value in [(1,10),(2,12),(3,15),(5,30),(6,31),(7,32)]:
                    rows.append(f"B{i},{counter},100,2020-01-01,10,20,{value}")
            p.write_text("\n".join(rows)+"\n")
            r=battery_report(p)
            self.assertFalse(set(r["train_batteries"])&set(r["test_batteries"]))
            self.assertEqual(r["observed_counter_gaps"],5)
            self.assertEqual(r["metrics"]["train_global_median"]["n"],2)
            self.assertEqual(r["metrics"]["previous_observed_increment"]["mae_Ah"],.5)
            self.assertNotIn("energy_Wh",r)
