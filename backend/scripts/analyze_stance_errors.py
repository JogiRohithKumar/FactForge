import json, sys
from collections import Counter
from pathlib import Path

def analyze(report):
    raw={(r["claim_id"],r["document_id"]):r for r in report["raw_rows"]}
    errors=[]
    for r in report["rows"]:
        prediction=max(r["scores"],key=r["scores"].get)
        if prediction==r["expected"]:
            continue
        before=max(raw[(r["claim_id"],r["document_id"])]["scores"],key=raw[(r["claim_id"],r["document_id"])]["scores"].get)
        errors.append(dict(claim_id=r["claim_id"],document_id=r["document_id"],expected=r["expected"],predicted=prediction,raw_prediction=before,category="gate_changed_prediction" if before!=prediction else "raw_model_error",confidence=max(r["scores"].values())))
    return dict(errors=len(errors),categories=dict(Counter(e["category"] for e in errors)),confusions=dict(Counter(e["expected"]+" -> "+e["predicted"] for e in errors)),examples=errors,limitations=["Categories identify observed pipeline behavior, not semantic root causes","Neutral labels are provisional"])
if __name__=="__main__":
    result=analyze(json.loads(Path(sys.argv[1]).read_text()))
    Path("stance-errors.json").write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!="examples"}))
