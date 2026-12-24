import unittest
from evaldelta import evaluate
class InfluenceTests(unittest.TestCase):
    def test_leave_out_sign_counts(self):
        r=evaluate([{"id":"a","baseline":0,"candidate":1},{"id":"b","baseline":1,"candidate":0},{"id":"c","baseline":0,"candidate":0}],100)["sensitivity"]
        self.assertEqual(r["sign_counts"],{"positive":1,"zero":1,"negative":1})
        self.assertAlmostEqual(r["max_absolute_shift"],.5)
