"""Fixed-weight exploratory fusion on aligned development predictions."""
import json
from pathlib import Path
from app.services.calibration_report import evaluate
def selective_metrics(rows):
    accepted=[r for r in rows if max(r["scores"].values())>=0.85 and max(r["scores"],key=r["scores"].get)!="neutral"]
    contradictions=[r for r in accepted if max(r["scores"],key=r["scores"].get)=="contradiction"]
    tp=sum(r["expected"]=="contradiction" for r in contradictions)
    return dict(coverage=len(accepted)/len(rows),accepted_accuracy=sum(max(r["scores"],key=r["scores"].get)==r["expected"] for r in accepted)/max(1,len(accepted)),contradiction_precision=tp/max(1,len(contradictions)),contradiction_recall=tp/max(1,sum(r["expected"]=="contradiction" for r in rows)))

def main():
    paths=[Path("general/neutral-nli-report.json"),Path("scientific/neutral-nli-report.json")]
    a,b=[json.loads(p.read_text()) for p in paths]
    for key in ("dataset","corpus_sha256","claims_sha256"):
        if a[key]!=b[key]:
            raise ValueError("Dataset mismatch")
    def index(report):
        rows=report["rows"]
        result={(r["claim_id"],r["document_id"]):r for r in rows}
        if len(result)!=len(rows):
            raise ValueError("Duplicate evidence pair")
        return result
    x,y=index(a),index(b)
    if x.keys()!=y.keys():
        raise ValueError("Evidence pair mismatch")
    results=[]
    for weight in (0.5,0.75,0.9):
        rows=[]
        for key,r in x.items():
            s=y[key]
            if r["expected"]!=s["expected"]:
                raise ValueError("Label mismatch")
            rows.append(dict(r,scores={label:weight*value+(1-weight)*s["scores"][label] for label,value in r["scores"].items()}))
        results.append(dict(general_weight=weight,**evaluate(rows),selective_metrics=selective_metrics(rows)))
    report=dict(results=results,limitations=["Exploratory development comparison only","Provisional neutral labels","No independent calibration or production approval"])
    Path("fusion-report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
if __name__=="__main__":
    main()
