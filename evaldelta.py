"""Paired evaluation with reproducible case- or cluster-level bootstrap."""
import argparse
import hashlib
import json
import math
import random
import statistics
import sys

VERSION = "0.2.0"
MAX_DRAWS = 20_000_000

def _score(x):
    return type(x) in (int,float) and 0 <= x <= 1 and math.isfinite(x)

def _prepare(rows, clustered):
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("at least two paired rows are required")
    seen = set()
    prepared = []
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or not row["id"] or row["id"] in seen:
            raise ValueError("rows need unique nonempty string IDs")
        seen.add(row["id"])
        a,b = row.get("baseline"),row.get("candidate")
        if not _score(a) or not _score(b):
            raise ValueError("scores must be finite numbers in [0, 1]")
        cluster = row.get("cluster") if clustered else row["id"]
        if not isinstance(cluster,str) or not cluster:
            raise ValueError("cluster mode requires a nonempty string cluster for every row")
        prepared.append((row["id"],float(a),float(b),cluster))
    return sorted(prepared)

def _units(rows):
    groups = {}
    for _,a,b,cluster in rows:
        groups.setdefault(cluster,[]).append(b-a)
    return [(math.fsum(groups[k]),len(groups[k])) for k in sorted(groups)]

def _bootstrap(units, samples, seed, confidence, weighting):
    count=len(units)
    if count < 2:
        raise ValueError("at least two independent resampling units are required")
    if count*samples > MAX_DRAWS:
        raise ValueError("too many bootstrap draws; reduce samples")
    rng=random.Random(seed)
    distribution=[]
    if weighting=="cluster":
        means=[total/n for total,n in units]
        for _ in range(samples):
            distribution.append(math.fsum(means[rng.randrange(count)] for _ in range(count))/count)
    else:
        for _ in range(samples):
            chosen=[units[rng.randrange(count)] for _ in range(count)]
            distribution.append(math.fsum(x[0] for x in chosen)/sum(x[1] for x in chosen))
    distribution.sort()
    alpha=(1-confidence)/2
    def quantile(p):
        pos=p*(samples-1)
        lo=int(pos)
        hi=min(lo+1,samples-1)
        return distribution[lo]+(distribution[hi]-distribution[lo])*(pos-lo)
    return quantile(alpha),quantile(1-alpha)

def evaluate(rows, samples=10000, seed=42, confidence=0.95, *, clustered=False, weighting="case"):
    if type(samples)!=int or not 100 <= samples <= 100000:
        raise ValueError("samples must be between 100 and 100000")
    if type(seed)!=int:
        raise ValueError("seed must be an integer")
    if type(confidence) not in (int,float) or not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    if type(clustered)!=bool or weighting not in ("case","cluster") or (weighting=="cluster" and not clustered):
        raise ValueError("cluster weighting requires cluster mode")
    data=_prepare(rows,clustered)
    units=_units(data)
    lower,upper=_bootstrap(units,samples,seed,confidence,weighting)
    a=[r[1] for r in data]
    b=[r[2] for r in data]
    delta=[y-x for x,y in zip(a,b)]
    if weighting=="cluster":
        groups={}
        for _,x,y,g in data:
            groups.setdefault(g,[]).append((x,y))
        baseline_mean=statistics.fmean(statistics.fmean(x for x,_ in group) for group in groups.values())
        candidate_mean=statistics.fmean(statistics.fmean(y for _,y in group) for group in groups.values())
        mean_delta=statistics.fmean(total/n for total,n in units)
    else:
        baseline_mean=statistics.fmean(a)
        candidate_mean=statistics.fmean(b)
        mean_delta=statistics.fmean(delta)
    # Leave one independent unit out; a descriptive influence diagnostic, not a CI.
    parts=[(total/n,1) if weighting=="cluster" else (total,n) for total,n in units]
    total=math.fsum(v for v,_ in parts)
    size=sum(n for _,n in parts)
    loo=[(total-v)/(size-n) for v,n in parts]
    sensitivity={"units":len(parts),"leave_one_out_min":min(loo),"leave_one_out_max":max(loo),
                 "sign_counts":{"positive":sum(v>0 for v in loo),"zero":sum(v==0 for v in loo),"negative":sum(v<0 for v in loo)},
                 "max_absolute_shift":max(abs(v-mean_delta) for v in loo)}
    canonical=json.dumps(data,ensure_ascii=True,separators=(",",":"),allow_nan=False)
    warnings=[]
    if len(units)<30:
        warnings.append("Fewer than 30 independent units: percentile intervals may be unstable; this threshold is a heuristic, not a validity test.")
    if lower==upper:
        warnings.append("Degenerate bootstrap interval: the observed resamples do not reveal uncertainty beyond these data.")
    if not clustered and any(isinstance(r,dict) and "cluster" in r for r in rows):
        warnings.append("Cluster labels are present but ignored; use cluster mode if cases within clusters are dependent.")
    return {"version":VERSION,"n":len(data),"input_sha256":hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
            "baseline_mean":baseline_mean,"candidate_mean":candidate_mean,"mean_delta":mean_delta,
            "wins":sum(d>0 for d in delta),"ties":sum(d==0 for d in delta),"losses":sum(d<0 for d in delta),
            "resampling":{"unit":"cluster" if clustered else "case","units":len(units),"weighting":weighting,"min_unit_size":min(n for _,n in units),"max_unit_size":max(n for _,n in units)},
            "interval":{"method":"paired cluster percentile bootstrap" if clustered else "paired percentile bootstrap","confidence":confidence,"lower":lower,"upper":upper,"samples":samples,"seed":seed},
            "sensitivity":sensitivity,"warnings":warnings}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    p.add_argument("--samples",type=int,default=10000)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--confidence",type=float,default=.95)
    p.add_argument("--clustered",action="store_true",help="resample whole clusters")
    p.add_argument("--weighting",choices=["case","cluster"],default="case")
    p.add_argument("--fail-below",type=float,metavar="DELTA",help="exit 1 if lower confidence bound is below this threshold")
    args=p.parse_args(argv)
    try:
        if args.fail_below is not None and (not math.isfinite(args.fail_below) or not -1 <= args.fail_below <= 1):
            raise ValueError("fail-below must be finite and within [-1, 1]")
        with open(args.input,encoding="utf-8") as f:
            result=evaluate(json.load(f),args.samples,args.seed,args.confidence,clustered=args.clustered,weighting=args.weighting)
        if args.fail_below is not None:
            result["gate"]={"threshold":args.fail_below,"passed":result["interval"]["lower"]>=args.fail_below}
        print(json.dumps(result,indent=2,allow_nan=False))
        return 1 if result.get("gate",{}).get("passed") is False else 0
    except (OSError,ValueError,OverflowError) as exc:
        print(f"evaldelta: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
