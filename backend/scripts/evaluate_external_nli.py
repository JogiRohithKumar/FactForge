"""Evaluate published SciFact validation claims against annotated abstracts.
This is an evidence-conditioned diagnostic, not end-to-end retrieval accuracy.
"""
import hashlib
import io
import tarfile
import json
import os
import urllib.request
from app.services.stance_model import configured_stance_engine
from app.services.calibration_report import evaluate

DATA_URL="https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz"
def load_dataset():
    with urllib.request.urlopen(DATA_URL,timeout=90) as response:
        raw=response.read(60_000_001)
    if len(raw)>60_000_000:
        raise ValueError("Dataset archive exceeds size limit")
    result={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as archive:
        for member in archive:
            name=member.name.rsplit("/",1)[-1]
            if name not in {"corpus.jsonl","claims_dev.jsonl"}:
                continue
            if not member.isfile() or member.size>100_000_000 or name in result:
                raise ValueError("Invalid dataset member")
            data=archive.extractfile(member).read()
            result[name]=([json.loads(line) for line in data.splitlines() if line.strip()],hashlib.sha256(data).hexdigest())
    return result

def selective_metrics(rows):
    accepted=[r for r in rows if max(r["scores"],key=r["scores"].get)!="neutral" and max(r["scores"].values())>=0.85]
    correct=sum(max(r["scores"],key=r["scores"].get)==r["expected"] for r in accepted)
    contradictions=[r for r in accepted if max(r["scores"],key=r["scores"].get)=="contradiction"]
    true_positive=sum(r["expected"]=="contradiction" for r in contradictions)
    actual_positive=sum(r["expected"]=="contradiction" for r in rows)
    return {"accepted_contradictions":len(contradictions),"correct_accepted_contradictions":true_positive,"contradiction_recall":true_positive/max(1,actual_positive),"accepted":len(accepted),"coverage":len(accepted)/max(1,len(rows)),"accepted_accuracy":correct/max(1,len(accepted)),"contradiction_precision":sum(r["expected"]=="contradiction" for r in contradictions)/max(1,len(contradictions))}

def main():
    dataset=load_dataset()
    corpus,ch=dataset["corpus.jsonl"]
    claims,dh=dataset["claims_dev.jsonl"]
    docs={str(d["doc_id"]):d for d in corpus}
    pairs=[]
    for claim in claims:
        for doc_id,annotations in sorted(claim["evidence"].items()):
            for annotation in annotations:
                label={"SUPPORT":"entailment","CONTRADICT":"contradiction"}[annotation["label"]]
                abstract=docs[doc_id]["abstract"]
                quote=" ".join(abstract[i] for i in annotation["sentences"])
                if os.getenv("EVIDENCE_CONTEXT")=="abstract":
                    quote=" ".join(abstract)
                elif os.getenv("EVIDENCE_CONTEXT")=="rationale_first":
                    selected=set(annotation["sentences"])
                    quote=quote+" "+" ".join(sentence for i,sentence in enumerate(abstract) if i not in selected)
                pairs.append((quote,claim["claim"],label,claim["id"]))
    if len({p[3] for p in pairs})<100:
        raise ValueError("Insufficient external labelled claims")
    engine=configured_stance_engine()
    if engine is None:
        raise RuntimeError("Missing pinned models")
    rows=[]
    raw_rows=[]
    for start in range(0,len(pairs),16):
        batch=pairs[start:start+16]
        inputs=[(p[0],p[1]) for p in batch]
        raw_scores=engine.nli.raw_predict(inputs)
        scores=engine.predict(inputs,raw_scores=raw_scores)
        print(f"Evaluated {min(start+len(batch),len(pairs))}/{len(pairs)} evidence pairs",flush=True)
        raw_rows.extend({"expected":p[2],"scores":score,"claim_id":p[3]} for p,score in zip(batch,raw_scores))
        rows.extend({"expected":p[2],"scores":score,"claim_id":p[3]} for p,score in zip(batch,scores))
    report=evaluate(rows)
    report["raw_nli"]=evaluate(raw_rows)
    report["raw_rows"]=raw_rows
    report["selective_metrics"]=selective_metrics(rows)
    report.update(dataset="SciFact dev",corpus_sha256=ch,claims_sha256=dh,unique_claims=len({p[3] for p in pairs}),rows=rows,limitations=["Gold evidence only","No neutral examples","No independent training-overlap audit","Not production calibration"])
    report["evidence_context"]=os.getenv("EVIDENCE_CONTEXT","rationale")
    report["model_id"]=os.getenv("EVALUATION_MODEL_ID","baseline")
    with open("external-nli-report.json","w") as out:
        json.dump(report,out,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k not in {"rows","raw_rows"}}))

if __name__=="__main__":
    main()
