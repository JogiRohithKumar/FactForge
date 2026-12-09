"""Evaluate published SciFact validation claims against annotated abstracts.
This is an evidence-conditioned diagnostic, not end-to-end retrieval accuracy.
"""
import hashlib
import json
import urllib.request
from app.services.stance_model import configured_stance_engine
from app.services.calibration_report import evaluate

BASE="https://raw.githubusercontent.com/allenai/scifact/master/data/"
def load(name):
    with urllib.request.urlopen(BASE+name,timeout=60) as response:
        raw=response.read(30_000_001)
    if len(raw)>30_000_000:
        raise ValueError("Dataset exceeds size limit")
    return [json.loads(line) for line in raw.splitlines() if line.strip()],hashlib.sha256(raw).hexdigest()

def main():
    corpus,ch=load("corpus.jsonl")
    claims,dh=load("claims_dev.jsonl")
    docs={str(d["doc_id"]):d for d in corpus}
    pairs=[]
    for claim in claims:
        for doc_id,annotations in sorted(claim["evidence"].items()):
            for annotation in annotations:
                label={"SUPPORT":"entailment","CONTRADICT":"contradiction"}[annotation["label"]]
                abstract=docs[doc_id]["abstract"]
                quote=" ".join(abstract[i] for i in annotation["sentences"])
                pairs.append((quote,claim["claim"],label,claim["id"]))
    if len({p[3] for p in pairs})<100:
        raise ValueError("Insufficient external labelled claims")
    engine=configured_stance_engine()
    if engine is None:
        raise RuntimeError("Missing pinned models")
    rows=[]
    for start in range(0,len(pairs),16):
        batch=pairs[start:start+16]
        scores=engine.predict([(p[0],p[1]) for p in batch])
        rows.extend({"expected":p[2],"scores":score,"claim_id":p[3]} for p,score in zip(batch,scores))
    report=evaluate(rows)
    report.update(dataset="SciFact dev",corpus_sha256=ch,claims_sha256=dh,unique_claims=len({p[3] for p in pairs}),rows=rows,limitations=["Gold evidence only","No neutral examples","No independent training-overlap audit","Not production calibration"])
    with open("external-nli-report.json","w") as out:
        json.dump(report,out,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!="rows"}))

if __name__=="__main__":
    main()
