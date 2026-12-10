"""Exploratory equal-weight fusion of aligned benchmark reports; never production calibration."""
import json
import sys
from app.services.calibration_report import evaluate
from scripts.evaluate_external_nli import selective_metrics

def fuse(a,b):
    for key in ("dataset","corpus_sha256","claims_sha256","evidence_context"):
        if a[key]!=b[key]:
            raise ValueError("Incompatible benchmark: "+key)
    if len(a["rows"])!=len(b["rows"]) or not a["rows"]:
        raise ValueError("Incompatible row counts")
    rows=[]
    for x,y in zip(a["rows"],b["rows"]):
        if (x["claim_id"],x["expected"])!=(y["claim_id"],y["expected"]):
            raise ValueError("Misaligned evidence rows")
        scores={k:(x["scores"][k]+y["scores"][k])/2 for k in ("entailment","contradiction","neutral")}
        rows.append({**x,"scores":scores})
    return {**evaluate(rows),"selective_metrics":selective_metrics(rows),"models":[a["model_id"],b["model_id"]],"limitations":["Exploratory equal-weight fusion","No independent calibration","No neutral examples"],"rows":rows}

if __name__=="__main__":
    with open(sys.argv[1]) as f: a=json.load(f)
    with open(sys.argv[2]) as f: b=json.load(f)
    result=fuse(a,b)
    with open("hybrid-report.json","w") as f: json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!="rows"}))
