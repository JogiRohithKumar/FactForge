"""SciFact annotated abstract diagnostic with explicitly unlabelled cited abstracts.
Neutral labels are provisional: absence of annotation is not proof of neutrality.
"""
import json
from scripts.evaluate_external_nli import load_dataset, selective_metrics
from app.services.stance_model import configured_stance_engine
from app.services.calibration_report import evaluate

def main():
    dataset=load_dataset()
    corpus,ch=dataset["corpus.jsonl"]
    claims,dh=dataset["claims_dev.jsonl"]
    docs={str(d["doc_id"]):d for d in corpus}
    pairs=[]
    for claim in claims:
        evidence=claim["evidence"]
        for doc_id,annotations in sorted(evidence.items()):
            labels={a["label"] for a in annotations}
            if len(labels)!=1:
                continue
            label={"SUPPORT":"entailment","CONTRADICT":"contradiction"}[next(iter(labels))]
            pairs.append((" ".join(docs[doc_id]["abstract"]),claim["claim"],label,claim["id"],doc_id))
        for doc_id in sorted(set(map(str,claim.get("cited_doc_ids",[])))-set(evidence)):
            if doc_id in docs:
                pairs.append((" ".join(docs[doc_id]["abstract"]),claim["claim"],"neutral",claim["id"],doc_id))
    counts={label:sum(p[2]==label for p in pairs) for label in ("entailment","contradiction","neutral")}
    if min(counts.values())<20:
        raise ValueError(f"Insufficient label coverage: {counts}")
    engine=configured_stance_engine()
    if engine is None:
        raise RuntimeError("Missing pinned models")
    rows=[]
    raw_rows=[]
    for start in range(0,len(pairs),16):
        batch=pairs[start:start+16]
        inputs=[(p[0],p[1]) for p in batch]
        raw=engine.nli.raw_predict(inputs)
        gated=engine.predict(inputs,raw_scores=raw)
        for output,scores in ((rows,gated),(raw_rows,raw)):
            output.extend(dict(expected=p[2],scores=s,claim_id=p[3],document_id=p[4]) for p,s in zip(batch,scores))
        print(f"Evaluated {min(start+16,len(pairs))}/{len(pairs)}",flush=True)
    report=evaluate(rows)
    report.update(dataset="SciFact dev cited abstracts",corpus_sha256=ch,claims_sha256=dh,label_counts=counts,raw_nli=evaluate(raw_rows),selective_metrics=selective_metrics(rows),rows=rows,raw_rows=raw_rows,limitations=["Unannotated cited abstracts are provisional neutral labels","Development set previously evaluated","Training overlap not audited","Evidence-conditioned diagnostic, not end-to-end accuracy","Not independent calibration"])
    with open("neutral-nli-report.json","w") as out:
        json.dump(report,out,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k not in ("rows","raw_rows")}))
if __name__=="__main__":
    main()
