"""Evidence stance aggregation. Model scores are not calibrated truth probabilities."""
import hashlib
import math
from app.services.verification_scope import scope_flags
from app.services.verdict_policy import aggregate
from app.services.citation_integrity import validate_citation,source_profile
from urllib.parse import urlsplit

def passages(record):
    text=record.get("excerpt","")
    if record.get("status")!="retrieved" or not record.get("content_hash") or not text:
        return []
    try:
        url=urlsplit(record["url"])
        if url.scheme not in ("http","https") or not url.hostname or url.username:
            return []
    except (ValueError,KeyError):
        return []
    # Exact excerpt offsets, not offsets into the original webpage.
    return [(i,text[i:i+900]) for i in range(0,min(len(text),12000),750) if text[i:i+900].strip()]

def verify(claim,records,engine=None,threshold=0.85,reviewed_sources=(),calibrated=False):
    if engine is None:
        return {"verdict":"insufficient_evidence","reason":"Stance engine unavailable","citations":[]}
    candidates=[]
    for record in records[:10]:
        for offset,quote in passages(record)[:8]:
            candidates.append((record,offset,quote))
    if not candidates:
        return {"verdict":"insufficient_evidence","reason":"No usable evidence","citations":[]}
    scores=engine.predict([(quote,claim) for _,_,quote in candidates])
    if len(scores)!=len(candidates):
        raise ValueError("Invalid stance output")
    citations=[]
    seen=set()
    for (record,offset,quote),score in zip(candidates,scores):
        if set(score)!={"entailment","contradiction","neutral"} or not all(math.isfinite(v) and 0<=v<=1 for v in score.values()) or abs(sum(score.values())-1)>0.01:
            raise ValueError("Invalid stance scores")
        stance=max(score,key=score.get)
        if stance=="neutral" or score[stance]<threshold:
            continue
        key=(record["url"],stance)
        if key in seen:
            continue
        seen.add(key)
        citations.append({"url":record["url"],"quote":quote,"excerpt_offset":offset,"content_hash":record["content_hash"],"quote_hash":hashlib.sha256(quote.encode()).hexdigest(),"stance":stance,"model_score":float(score[stance])})
    for citation in citations:
        record=next(r for r in records if r["url"]==citation["url"])
        citation["integrity_valid"]=validate_citation(citation,record)
        citation["source_profile"]=source_profile(record)
    citations=[c for c in citations if c["integrity_valid"]]
    for c in citations:
        c["scope_flags"]=scope_flags(claim,c["quote"])
    eligible=[c for c in citations if not c["scope_flags"]]
    stances={c["stance"] for c in eligible}
    # A model's stance is a candidate assessment, not an independently established fact.
    candidate="conflicting" if len(stances)==2 else "supported" if "entailment" in stances else "contradicted" if "contradiction" in stances else "insufficient_evidence"
    return {"verdict":aggregate(eligible,reviewed_sources,calibrated),"candidate_verdict":candidate,"stance_engine":type(engine).__name__,"evaluated_passages":len(candidates),"reason":"Candidate stance requires source credibility and calibration validation","citations":citations,"review_required":True}
