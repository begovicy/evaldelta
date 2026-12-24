import unittest,json
from pathlib import Path
from local_model_eval import score,summarize,MODELS

class LocalModelTests(unittest.TestCase):
    def test_strict_scores(self):
        for s in ['{"answer":true}','{"answer":1.0}','{"answer":1,"extra":0}','{"answer":0,"answer":1}','{"answer":NaN}','not JSON']:
            self.assertFalse(score(s,{"answer":1})["exact"])
        self.assertTrue(score(' {"answer":1} ',{"answer":1})["exact"])
        self.assertTrue(score('{"b":2,"a":[1,true]}',{"a":[1,True],"b":2})["exact"])
    def test_dataset(self):
        p=Path(__file__).parent/"examples/local-models/cases.json"
        cases=json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(len(cases),12)
        self.assertEqual(len({r["id"] for r in cases}),12)
        for r in cases:
            self.assertTrue(score(json.dumps(r["expected"]),r["expected"])["exact"])
    def test_summary(self):
        model=next(iter(MODELS))
        rows=[{"model":model,"slice":"x","exact":True,"valid_json":True,"wall_seconds":1.,"eval_count":10,"eval_duration_ns":500000000},
              {"model":model,"slice":"x","exact":False,"valid_json":True,"wall_seconds":3.,"eval_count":20,"eval_duration_ns":500000000}]
        r=summarize(rows)[model]
        self.assertEqual(r["exact"],1)
        self.assertEqual(r["median_wall_seconds"],2.)
        self.assertEqual(r["median_generation_tokens_per_second"],30.)
if __name__=="__main__":unittest.main()
