import itertools
import math
import unittest
from sequential_gate import Gate, evaluate, FRACTIONS

def rows(values,k="quality"):
    return [{"slice":k,"id":str(i),"baseline":float(d<0),"candidate":float(d>0)} for i,d in enumerate(values)]

class SequentialTests(unittest.TestCase):
    def test_exact_mixture(self):
        g=Gate(.1,.05)
        ds=[1.,-.2,.4]
        for d in ds:g.update(d)
        expected=sum(math.prod(1+f*(d-.1)/1.1 for d in ds) for f in FRACTIONS)/len(FRACTIONS)
        self.assertAlmostEqual(math.exp(g.report()["log_e_above"]),expected)
    def test_exact_null_crossing_enumeration(self):
        # Exhaustively count the probability of either crossing under fair +/-1.
        crossing=0
        for ds in itertools.product((-1.,1.),repeat=12):
            g=Gate(0,.05)
            for d in ds:g.update(d)
            crossing+=g.report()["status"]!="inconclusive"
        self.assertLessEqual(crossing/2**12,.1)
    def test_slice_gate_fail_closed(self):
        p={"alpha":.05,"slices":{"quality":0,"safety":-.05}}
        self.assertEqual(evaluate(p,rows([1]*100))["decision"],"inconclusive")
        self.assertEqual(evaluate(p,rows([1]*100)+rows([1]*100,"safety"))["decision"],"pass")
        self.assertEqual(evaluate(p,rows([1]*100)+rows([-1]*100,"safety"))["decision"],"block")
    def test_conflict_and_prefix(self):
        g=Gate(0,.05)
        for _ in range(50):g.update(1)
        before=g.report()
        for _ in range(500):g.update(-1)
        after=g.report()
        self.assertEqual(before["first_pass"],after["first_pass"])
        self.assertEqual(after["status"],"conflict")
        self.assertLessEqual(after["anytime_p_above"],before["anytime_p_above"])
    def test_invalid_and_ordered_digest(self):
        p={"alpha":.05,"slices":{"quality":0}}
        r=rows([1,-1])
        self.assertNotEqual(evaluate(p,r)["ordered_input_sha256"],evaluate(p,r[::-1])["ordered_input_sha256"])
        for bad in [r+r,[dict(r[0],slice="unknown")],[dict(r[0],candidate=True)],[dict(r[0],baseline=float("nan"))]]:
            with self.assertRaises(ValueError):evaluate(p,bad)
        self.assertNotEqual(evaluate(p,r)["policy_sha256"],evaluate({"alpha":.04,"slices":{"quality":0}},r)["policy_sha256"])
if __name__=="__main__":unittest.main()
