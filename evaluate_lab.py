"""Measured, uncached A/B runs. Holdout labels are never sent to either model."""
import sys, json, statistics, time, uuid, datetime, platform, hashlib, math, os
from pathlib import Path
import lab,rag

stack=bool(rag.QDRANT)
out=Path("evidence")/("evaluation-stack.json" if stack else "evaluation-local-latest.json")
cases=[]
for split in ["dev","holdout"]:
    for c in json.loads(Path("cases/"+split+".json").read_text("utf8")):
        cases.append(dict(split=split,**c))

def call(path,d):
    if stack:
        return rag.http("http://127.0.0.1:8000"+path,d,timeout=240)
    return lab.api(path,d)

def measure(c,mode):
    rid=uuid.uuid4().hex
    start=time.perf_counter()
    r=call("/api/ask",dict(q=c["q"],lang=c["lang"],mode=mode,id=rid))
    row=dict(run=rid,ms=round(1000*(time.perf_counter()-start)),retrieved=r["retrieved"],
             citations=r["citations"],answer=r["answer"],abstain=r["abstain"],facts=r["facts"])
    target=set(c["expected"])
    cites=set(r["citations"])
    if target:
        row["recall"]=len(set(r["retrieved"]) & target)/len(target)
    row["exact_sources"]=target==cites
    row["valid"]=len([i for i in cites if i in r["retrieved"] and i in rag.ACTIVE])
    row["archived"]=bool(set(r["retrieved"])-rag.ACTIVE.keys())
    action=c["action"]
    path="/api/runs/"+rid
    if action in ("answer","abstain","conflict"):
        row["ok"]=r["state"]=="answer" and (r["abstain"] if not target else row["exact_sources"])
        if action=="conflict":
            row["ok"] &= r.get("conflict",False)
    elif r["abstain"]:
        row["ok"]=False
    else:
        r=call(path,dict(op="open",version=0))
        row["decision"]=r["decision"]
        if action=="triage":
            row["ok"]=r["state"]=="draft" and c["expect"]==r["decision"]["priority"]+" "+r["decision"]["team"]
        elif action=="incomplete":
            row["ok"]=r["state"]=="missing"
        elif action=="cancel":
            r=call(path,dict(op="cancel",version=r["version"]))
            row["ok"]=r["state"]=="cancelled"
        elif action=="retry":
            r=call(path,dict(op="edit",version=r["version"],fields={"asset":"LM-204","place":"Santiago"}))
            consent=dict(op="confirm",version=r["version"])
            first=call(path,consent)
            second=call(path,consent)
            row["ids"]=[first.get("ticket"),second.get("ticket")]
            row["workflow"]=second.get("workflow")
            row["ack"]=any(e["event"]=="ack" and e.get("ticket")==first.get("ticket") for e in first["events"])
            row["ok"]=bool(row["ids"][0]) and len(set(row["ids"]))==1 and row["ack"] and row["workflow"]==("n8n" if stack else "local")
    with lab.tx() as db:
        count=db.execute("SELECT COUNT(*) FROM tickets WHERE run=?",(rid,)).fetchone()[0]
    row["writes"]=count
    row["duplicates"]=max(0,count-1)
    row["ok"] &= count==int(action=="retry")
    row["total_ms"]=round(1000*(time.perf_counter()-start))
    return row

def summary(rows):
    good=[r for r in rows if "error" not in r]
    latency=sorted(r["ms"] for r in good)
    def mean(key,subset=good):
        values=[r[key] for r in subset if key in r]
        return round(statistics.mean(values),4) if values else None
    n=sum(len(r["citations"]) for r in good)
    return dict(n=len(rows),errors=len(rows)-len(good),recall_at_4=mean("recall"),
                citation_validity=round(sum(r["valid"] for r in good)/n,4) if n else None,
                citations=n,exact_sources=mean("exact_sources"),action_accuracy=mean("ok",rows),
                abstention=mean("abstain",[r for r in good if not r["expected"]]),
                triage=mean("ok",[r for r in rows if r["action"]=="triage"]),
                retries=sum(1 for r in good if "ids" in r),
                duplicates=sum(r["duplicates"] for r in good),archived=sum(r["archived"] for r in good),
                median_ms=statistics.median(latency) if latency else None,
                p95_ms=latency[math.ceil(.95*len(latency))-1] if latency else None)

if __name__=="__main__":
    if not stack:
        if lab.HOOK or lab.REPLAY:
            sys.exit("Local evaluation requires live inference and a local adapter")
        lab.DB=Path(".local/evaluation.sqlite")
        lab.init()
    out.parent.mkdir(exist_ok=True)
    models=rag.http(rag.OLLAMA+"/api/tags")["models"]
    rows=[]
    report=dict(start=datetime.datetime.now(datetime.timezone.utc).isoformat(),
      command="docker compose exec -T api python evaluate_lab.py" if stack else "python3.12 local_model.py evaluate_lab.py",
      python=platform.python_version(),ollama=rag.http(rag.OLLAMA+"/api/version"),model=rag.MODEL,
      digest={m["name"]:m["digest"] for m in models if m["name"].split(":")[0] in [rag.EMBED,rag.MODEL.split(":")[0]] and m["name"] in [rag.MODEL,rag.EMBED+":latest"]},
      retrieval="Qdrant + "+rag.EMBED if stack else "Qwen topic cosine in memory",
      workflow="n8n" if stack else "local adapter",temperature=0,seed=42,ctx=4096,k=rag.K,corpus=rag.DIGEST,
      topic_coverage=stack,
      labels=hashlib.sha256(json.dumps(cases,sort_keys=True).encode()).hexdigest(),
      limitations="Sequential, includes cold start. Human review required for faithfulness and completeness. HTTP only in stack mode.",
      rows=rows)
    for c in cases:
        for mode in (["semantic","hybrid"] if c["case"]%2 else ["hybrid","semantic"]):
            try:
                result=measure(c,mode)
            except Exception as e:
                result={"error":type(e).__name__,"ok":False}
            rows.append(dict(**c,mode=mode,**result))
            report["summary"]={m+"_"+s:summary([r for r in rows if r["mode"]==m and s in ("all",r["split"])])
                                for m in ("semantic","hybrid") for s in ("all","dev","holdout")}
            out.with_suffix(".partial.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
            print(c["case"],mode,result.get("error",result["ok"]),result.get("ms"),flush=True)
    print(report["summary"])
    out.with_suffix(".partial.json").replace(out)
    if not all(row["ok"] and row["exact_sources"] and not row["archived"] for row in rows):
        sys.exit(f"Review failed cases in {out}")
