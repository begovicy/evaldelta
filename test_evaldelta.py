import unittest
from evaldelta import evaluate

def row(i,a,b):
    return {"id":str(i),"baseline":a,"candidate":b}

class EvaluationTests(unittest.TestCase):
    def test_constant_improvement(self):
        r=evaluate([row(1,0,1),row(2,0,1)],100)
        self.assertEqual(r["mean_delta"],1)
        self.assertEqual(r["interval"]["lower"],1)
        self.assertEqual(r["interval"]["upper"],1)
        self.assertEqual(r["wins"],2)
    def test_determinism_and_pairing(self):
        data=[row(1,0,1),row(2,1,0),row(3,.5,.5)]
        a=evaluate(data,200,42)
        self.assertEqual(a,evaluate(data,200,42))
        self.assertEqual((a["wins"],a["ties"],a["losses"]),(1,1,1))
        self.assertAlmostEqual(a["mean_delta"],0)
    def test_invalid(self):
        for data in [[row(1,0,1)],[row(1,0,1),row(1,0,1)],[row(1,0,1),row(2,0,float("nan"))],[row(1,0,1),row(2,True,0)]]:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    evaluate(data,100)
    def test_invalid_parameters(self):
        data=[row(1,0,1),row(2,1,0)]
        for samples,confidence in [(99,.95),(100,1),(100,0)]:
            with self.assertRaises(ValueError):
                evaluate(data,samples,confidence=confidence)
    def test_identical(self):
        r=evaluate([row(1,.7,.7),row(2,.2,.2)],100)
        self.assertEqual(r["interval"]["lower"],0)
        self.assertEqual(r["interval"]["upper"],0)
if __name__=="__main__":
    unittest.main()
