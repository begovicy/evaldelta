"""Seeded Monte Carlo: optional stopping under a fair bounded null.

Compare a fixed-time normal approximation applied repeatedly against a
mixture e-process. No real model evaluation or guarantee from simulation.
"""
import json,math,random,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from sequential_gate import Gate

def simulate(trials=2000,horizon=400,seed=9472):
    rng=random.Random(seed)
    checkpoints=[20,50,100,200,400]
    cases={}
    for name,p in [("null",.5),("positive",.65),("negative",.35)]:
        naive=[0]*len(checkpoints);seq=[0]*len(checkpoints)
        for _ in range(trials):
            g=Gate(0,.05);total=0;cross=False;idx=0
            for n in range(1,horizon+1):
                d=1 if rng.random()<p else -1
                total+=d;g.update(d)
                # One-sided fixed-time normal test, improperly reused at every n>=20.
                if n>=20 and total/math.sqrt(n)>=1.6448536269514722:cross=True
                if n==checkpoints[idx]:
                    naive[idx]+=cross;seq[idx]+=g.first_up is not None
                    idx+=1
        cases[name]={"p_positive":p,"naive_crossing":[x/trials for x in naive],
                     "e_crossing":[x/trials for x in seq]}
    return {"schema":1,"trials_per_condition":trials,"horizon":horizon,"seed":seed,"alpha":.05,
            "checkpoints":checkpoints,"conditions":cases}
if __name__=="__main__":
    r=simulate();(ROOT/"docs/sequential-benchmark.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(r,indent=2))
