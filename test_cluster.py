import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from evaldelta import evaluate, main, _bootstrap

def row(i,a,b,g):
    return {"id":str(i),"baseline":a,"candidate":b,"cluster":g}

class ClusterTests(unittest.TestCase):
    def setUp(self):
        self.rows=[row(1,0,1,"a"),row(2,0,1,"a"),row(3,1,0,"b")]
    def test_case_vs_cluster_weighting(self):
        pooled=evaluate(self.rows,100,clustered=True)
        equal=evaluate(self.rows,100,clustered=True,weighting="cluster")
        self.assertAlmostEqual(pooled["mean_delta"],1/3)
        self.assertEqual(equal["mean_delta"],0)
        self.assertEqual(equal["baseline_mean"],.5)
        self.assertEqual(equal["candidate_mean"],.5)
        self.assertEqual(pooled["resampling"],{"unit":"cluster","units":2,"weighting":"case","min_unit_size":1,"max_unit_size":2})
    def test_exact_two_unit_distribution_extremes(self):
        for weighting in ("case","cluster"):
            self.assertEqual(_bootstrap([(2,2),(-1,1)],1000,42,.95,weighting),(-1,1))
    def test_constant_within_clusters(self):
        result=evaluate([row(1,0,.5,"x"),row(2,0,.5,"x"),row(3,.25,.75,"y")],100,clustered=True)
        self.assertEqual(result["interval"]["lower"],.5)
        self.assertEqual(result["interval"]["upper"],.5)
    def test_order_independence(self):
        self.assertEqual(evaluate(self.rows,100,clustered=True),evaluate(self.rows[::-1],100,clustered=True))
    def test_hash_changes_for_changed_data(self):
        other=[dict(r) for r in self.rows]
        other[0]["candidate"]=.5
        self.assertNotEqual(evaluate(self.rows,100,clustered=True)["input_sha256"],evaluate(other,100,clustered=True)["input_sha256"])
    def test_cluster_validation(self):
        for data in ([row(1,0,1,"a"),row(2,0,1,"a")],[row(1,0,1,"a"),{"id":"2","baseline":0,"candidate":1}],[row(1,0,1,""),row(2,0,1,"b")]):
            with self.assertRaises(ValueError): evaluate(data,100,clustered=True)
        with self.assertRaises(ValueError): evaluate(self.rows,100,weighting="cluster")
    def test_ignored_clusters_warning(self):
        self.assertTrue(any("ignored" in w for w in evaluate(self.rows,100)["warnings"]))
    def test_ci_gate(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"scores.json"
            path.write_text(json.dumps([row(1,0,1,"x"),row(2,0,1,"y")]),encoding="utf-8")
            for threshold,expected in (("0",0),("1",0),("nan",2)):
                with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(main([str(path),"--samples","100","--clustered","--fail-below",threshold]),expected)
            path.write_text(json.dumps([row(1,1,0,"x"),row(2,1,0,"y")]),encoding="utf-8")
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main([str(path),"--samples","100","--fail-below","0"]),1)
            self.assertFalse(json.loads(out.getvalue())["gate"]["passed"])
