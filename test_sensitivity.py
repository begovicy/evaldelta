import unittest
from evaldelta import evaluate
class SensitivityTests(unittest.TestCase):
    def test_leave_one_unit_out(self):
        rows=[{"id":"a","baseline":0,"candidate":1},{"id":"b","baseline":1,"candidate":0},{"id":"c","baseline":0,"candidate":0}]
        r=evaluate(rows,100)["sensitivity"]
        self.assertEqual(r["units"],3)
        self.assertAlmostEqual(r["leave_one_out_min"],-.5)
        self.assertAlmostEqual(r["leave_one_out_max"],.5)
    def test_cluster_weighting(self):
        rows=[{"id":"a","cluster":"x","baseline":0,"candidate":1},{"id":"b","cluster":"x","baseline":0,"candidate":1},{"id":"c","cluster":"y","baseline":1,"candidate":0}]
        for w in ("case","cluster"):
            r=evaluate(rows,100,clustered=True,weighting=w)["sensitivity"]
            self.assertEqual(r["units"],2)
            self.assertEqual(r["leave_one_out_min"],-1)
            self.assertEqual(r["leave_one_out_max"],1)
