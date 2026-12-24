"""Compare paired bounded scores with a deterministic bootstrap interval."""
import argparse
import json
import math
import random
import statistics
import sys

def evaluate(rows, samples=10000, seed=42, confidence=0.95):
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("at least two paired rows are required")
    if not isinstance(samples,int) or not 100 <= samples <= 100000:
        raise ValueError("samples must be between 100 and 100000")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    seen, baseline, candidate = set(), [], []
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or not row["id"] or row["id"] in seen:
            raise ValueError("rows need unique nonempty string IDs")
        seen.add(row["id"])
        pair = [row.get(k) for k in ("baseline","candidate")]
        if any(type(x) not in (int,float) or not math.isfinite(x) or not 0 <= x <= 1 for x in pair):
            raise ValueError("scores must be finite numbers in [0, 1]")
        baseline.append(pair[0])
        candidate.append(pair[1])
    delta = [b-a for a,b in zip(baseline,candidate)]
    n=len(delta)
    if n*samples > 20_000_000:
        raise ValueError("too many bootstrap draws; reduce samples")
    rng=random.Random(seed)
    dist=sorted(statistics.fmean(delta[rng.randrange(n)] for _ in range(n)) for _ in range(samples))
    alpha=(1-confidence)/2
    def quantile(p):
        pos=p*(samples-1)
        lo=int(pos)
        hi=min(lo+1,samples-1)
        return dist[lo]+(dist[hi]-dist[lo])*(pos-lo)
    return {"n":n,"baseline_mean":statistics.fmean(baseline),"candidate_mean":statistics.fmean(candidate),"mean_delta":statistics.fmean(delta),"wins":sum(d>0 for d in delta),"ties":sum(d==0 for d in delta),"losses":sum(d<0 for d in delta),"interval":{"method":"paired percentile bootstrap","confidence":confidence,"lower":quantile(alpha),"upper":quantile(1-alpha),"samples":samples,"seed":seed}}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    p.add_argument("--samples",type=int,default=10000)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--confidence",type=float,default=.95)
    args=p.parse_args(argv)
    try:
        with open(args.input,encoding="utf-8") as f:
            result=evaluate(json.load(f),args.samples,args.seed,args.confidence)
        print(json.dumps(result,indent=2,allow_nan=False))
        return 0
    except (OSError,ValueError,OverflowError) as exc:
        print(f"evaldelta: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
