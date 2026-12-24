"""Anytime-valid paired evaluation gates for predeclared slices.

Each input row is ONE independent sampling unit (e.g. a task-level mean).
Mixture betting e-processes test both sides of each threshold. See docs.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

FRACTIONS=(.025,.05,.1,.2,.4,.65,.9)
MAX_ROWS=500_000
MAX_BYTES=64*1024*1024

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")

def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("Duplicate JSON key")
        out[k]=v
    return out

def read(path):
    with Path(path).open("rb") as f: raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("Input too large")
    return json.loads(raw,object_pairs_hook=unique)

def number(x,lo,hi):
    if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi:
        raise ValueError("Invalid numeric field")
    return float(x)

def identifier(x):
    if not isinstance(x,str) or not x.strip() or len(x)>128 or any(ord(c)<32 for c in x):
        raise ValueError("Invalid identifier")
    return x

def policy(raw):
    if not isinstance(raw,dict) or set(raw)!={"alpha","slices"}:raise ValueError("Invalid policy")
    a=number(raw["alpha"],1e-8,.2)
    if not isinstance(raw["slices"],dict) or not 1<=len(raw["slices"])<=64:
        raise ValueError("Expected 1–64 slices")
    return {"alpha":a,"slices":{identifier(k):number(v,-.999,.999) for k,v in raw["slices"].items()}}

def logmean(logs):
    hi=max(logs)
    return hi+math.log(sum(math.exp(v-hi) for v in logs)/len(logs))

class Gate:
    def __init__(self,threshold,alpha):
        self.threshold=number(threshold,-.999,.999)
        self.alpha=number(alpha,1e-12,.2)
        self.bound=-math.log(alpha)
        self.up=[0.]*len(FRACTIONS)
        self.down=[0.]*len(FRACTIONS)
        self.max_up=self.max_down=0.
        self.first_up=self.first_down=None
        self.n=0;self.total=0.
    def update(self,d):
        d=number(d,-1,1)
        self.n+=1;self.total+=d
        # Under the respective null, each factor has conditional mean <=1.
        u=(d-self.threshold)/(1+self.threshold)
        v=(self.threshold-d)/(1-self.threshold)
        for i,f in enumerate(FRACTIONS):
            self.up[i]+=math.log1p(f*u)
            self.down[i]+=math.log1p(f*v)
        self.max_up=max(self.max_up,logmean(self.up))
        self.max_down=max(self.max_down,logmean(self.down))
        if self.first_up is None and self.max_up>=self.bound:self.first_up=self.n
        if self.first_down is None and self.max_down>=self.bound:self.first_down=self.n
    def report(self):
        status="conflict" if self.first_up and self.first_down else "pass" if self.first_up else "regression" if self.first_down else "inconclusive"
        return {"n":self.n,"mean_delta":self.total/self.n if self.n else None,
                "threshold":self.threshold,"status":status,
                "first_pass":self.first_up,"first_regression":self.first_down,
                "anytime_p_above":math.exp(-self.max_up),"anytime_p_below":math.exp(-self.max_down),
                "log_e_above":logmean(self.up),"log_e_below":logmean(self.down)}

def evaluate(raw_policy,rows):
    p=policy(raw_policy);allocation=p["alpha"]/(2*len(p["slices"]))
    gates={k:Gate(v,allocation) for k,v in p["slices"].items()}
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_ROWS:raise ValueError("Invalid row count")
    seen=set();normalized=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"slice","id","baseline","candidate"}:raise ValueError("Invalid row")
        k=identifier(row["slice"]);unit=identifier(row["id"])
        if k not in gates or (k,unit) in seen:raise ValueError("Unknown slice or duplicate unit")
        seen.add((k,unit))
        b=number(row["baseline"],0,1);c=number(row["candidate"],0,1)
        gates[k].update(c-b);normalized.append({"slice":k,"id":unit,"baseline":b,"candidate":c})
    result={k:g.report() for k,g in gates.items()}
    statuses={v["status"] for v in result.values()}
    overall="block" if statuses & {"conflict","regression"} else "pass" if statuses=={"pass"} else "inconclusive"
    return {"schema":1,"policy":p,"policy_sha256":digest(p),"ordered_input_sha256":digest(normalized),
            "per_direction_alpha":allocation,"decision":overall,"slices":result}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy",type=Path);parser.add_argument("rows",type=Path)
    a=parser.parse_args()
    try:
        r=evaluate(read(a.policy),read(a.rows))
        print(json.dumps(r,indent=2,allow_nan=False))
        return 0 if r["decision"]=="pass" else 1
    except (ValueError,TypeError,OverflowError,OSError) as e:
        print(f"sequential_gate: {e}",file=sys.stderr);return 2

if __name__=="__main__":sys.exit(main())
