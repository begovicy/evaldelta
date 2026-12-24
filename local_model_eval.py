"""Local, non-executing model contract evaluation through Ollama.
Only loopback HTTP; no cloud service, no generated code execution.
"""
import argparse,json,math,statistics,time,urllib.request,urllib.error,hashlib,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
BASE="http://127.0.0.1:11434"
MODELS={
 "qwen2.5-coder:7b":"dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364",
 "qwen3-vl:4b-instruct":"84f7ed8042fa7cdbd902f7dcb7d0370e032095047cc3244179f263b77b5bc318"
}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("Redirect forbidden")
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("Duplicate key")
        d[k]=v
    return d
def parse(raw):
    def invalid(x):raise ValueError("Nonfinite JSON")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
def equal(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b
def score(raw,expected):
    try:a=parse(raw)
    except (ValueError,TypeError,RecursionError):return {"valid_json":False,"exact":False}
    return {"valid_json":True,"exact":equal(a,expected)}
def request(path,data=None):
    body=None if data is None else json.dumps(data,allow_nan=False).encode("utf-8")
    req=urllib.request.Request(BASE+path,data=body,headers={"Content-Type":"application/json"})
    with OPENER.open(req,timeout=90) as r:
        raw=r.read(2_000_001)
        if len(raw)>2_000_000:raise ValueError("Response too large")
    return parse(raw)
def identities():
    available={m["name"]:m["digest"] for m in request("/api/tags")["models"]}
    if any(available.get(k)!=v for k,v in MODELS.items()):raise ValueError("Pinned model digest mismatch")
    return {k:available[k] for k in MODELS}
def generate(model,prompt):
    data={"model":model,"prompt":prompt+"\nRespond with the requested JSON object only.","format":"json","stream":False,
          "options":{"temperature":0,"seed":123,"num_predict":128,"num_ctx":2048},"keep_alive":"2m"}
    start=time.perf_counter();r=request("/api/generate",data)
    if r.get("done") is not True or not isinstance(r.get("response"),str):raise ValueError("Incomplete server response")
    return {"response":r["response"],"wall_seconds":time.perf_counter()-start,
            "eval_count":r.get("eval_count"),"eval_duration_ns":r.get("eval_duration"),
            "done_reason":r.get("done_reason")}
def summarize(rows):
    out={}
    for model in MODELS:
        rr=[r for r in rows if r["model"]==model]
        if not rr:continue
        speeds=[r["eval_count"]*1e9/r["eval_duration_ns"] for r in rr if type(r.get("eval_count")) is int and isinstance(r.get("eval_duration_ns"),int) and r["eval_duration_ns"]>0]
        out[model]={"n":len(rr),"exact":sum(r["exact"] for r in rr),"valid_json":sum(r["valid_json"] for r in rr),
                    "median_wall_seconds":statistics.median(r["wall_seconds"] for r in rr),
                    "median_generation_tokens_per_second":statistics.median(speeds) if speeds else None,
                    "by_slice":{k:{"n":len([r for r in rr if r["slice"]==k]),"exact":sum(r["exact"] for r in rr if r["slice"]==k)} for k in sorted({r["slice"] for r in rr})}}
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise ValueError("Refusing to overwrite output")
    raw=(ROOT/"examples/local-models/cases.json").read_bytes()
    cases=parse(raw);pins=identities();version=request("/api/version")
    rows=[]
    for model in MODELS:
        for task in cases:
            r=generate(model,task["prompt"]);s=score(r["response"],task["expected"])
            rows.append({"model":model,"id":task["id"],"slice":task["slice"],**r,**s})
            print(model,task["id"],s,flush=True)
    if identities()!=pins:raise ValueError("Model changed during run")
    report={"schema":1,"runtime":version,"models":pins,"case_sha256":hashlib.sha256(raw).hexdigest(),"options":{"temperature":0,"seed":123,"num_predict":128,"num_ctx":2048,"format":"json"},"summary":summarize(rows),"rows":rows}
    with a.output.open("x",encoding="utf-8",newline="\n") as f:json.dump(report,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(report["summary"],indent=2),flush=True)
if __name__=="__main__":main()
