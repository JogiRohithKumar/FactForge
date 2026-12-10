"""Descriptive evaluation only; no automatic production approval."""
def evaluate(rows):
    labels=("entailment","contradiction","neutral")
    matrix={a:{b:0 for b in labels} for a in labels}
    brier=0.0
    for row in rows:
        expected=row["expected"]
        scores=row["scores"]
        predicted=max(scores,key=scores.get)
        matrix[expected][predicted]+=1
        brier+=sum((scores[k]-float(k==expected))**2 for k in labels)
    n=len(rows)
    return {"count":n,"accuracy":sum(matrix[k][k] for k in labels)/max(1,n),"multiclass_brier":brier/max(1,n),"confusion_matrix":matrix,"calibration_approved":False}
