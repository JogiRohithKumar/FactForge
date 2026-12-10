"""Evidence stance aggregation. Model scores are not calibrated truth probabilities."""
import hashlib
import math
import re
from app.services.verification_scope import scope_flags,proposition_profile,alignment_flags,temporal_alignment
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
    return [(m.start(),m.group()) for m in re.finditer(r"[^\n]+?(?:[.!?](?=\s|$)|\n|$)",text[:12000]) if m.group().strip() and len(m.group())<=1200]

def relevance(claim,quote):
    stop={"the","a","an","in","of","is","was","were","are","to","and","on","at","by","first"}
    tokens=lambda s:set(re.findall(r"[a-z]+",s.lower()))-stop
    terms=tokens(claim)
    return len(terms & tokens(quote))/max(1,len(terms))

def verify(claim,records,engine=None,threshold=0.85,reviewed_sources=(),calibrated=False,source_reviews=None):
    if engine is None:
        return {"verdict":"insufficient_evidence","reason":"Stance engine unavailable","citations":[]}
    candidates=[]
    for record in records[:10]:
        for offset,quote in sorted(passages(record),key=lambda p:relevance(claim,p[1]),reverse=True)[:8]:
            candidates.append((record,offset,quote))
    if not candidates:
        return {"verdict":"insufficient_evidence","reason":"No usable evidence","citations":[]}
    scores=engine.predict([(quote,claim) for _,_,quote in candidates])
    if len(scores)!=len(candidates):
        raise ValueError("Invalid stance output")
    citations=[]
    best={}
    for (record,offset,quote),score in zip(candidates,scores):
        if set(score)!={"entailment","contradiction","neutral"} or not all(math.isfinite(v) and 0<=v<=1 for v in score.values()) or abs(sum(score.values())-1)>0.01:
            raise ValueError("Invalid stance scores")
        stance=max(score,key=score.get)
        if stance=="neutral" or score[stance]<threshold:
            continue
        key=(record["url"],stance,offset)
        best[key]=({"url":record["url"],"quote":quote,"excerpt_offset":offset,"content_hash":record["content_hash"],"quote_hash":hashlib.sha256(quote.encode()).hexdigest(),"stance":stance,"model_score":float(score[stance])})
    citations=list(best.values())
    for citation in citations:
        record=next(r for r in records if r["url"]==citation["url"])
        citation["integrity_valid"]=validate_citation(citation,record)
        citation["source_profile"]=source_profile(record)
    citations=[c for c in citations if c["integrity_valid"]]
    for c in citations:
        c["proposition_profile"]=proposition_profile(claim,c["quote"])
        c["scope_flags"]=c["proposition_profile"]["scope_flags"]+alignment_flags(claim,c["quote"],c["stance"])
        c["temporal_alignment"]=temporal_alignment(claim,c["quote"])
        c["scope_flags"].extend(c["temporal_alignment"]["flags"])
        if c["stance"]=="contradiction" and len(claim.split())>=3 and relevance(claim,c["quote"])<0.6:
            c["scope_flags"].append("weak_proposition_alignment")
    # Prefer an eligible passage over a higher-scoring scope mismatch.
    selected={}
    for c in citations:
        key=(c["url"],c["stance"])
        priority=(not c["scope_flags"],c["model_score"])
        if key not in selected or priority>(not selected[key]["scope_flags"],selected[key]["model_score"]):
            selected[key]=c
    citations=list(selected.values())
    eligible=[c for c in citations if not c["scope_flags"]]
    stances={c["stance"] for c in eligible}
    # A model's stance is a candidate assessment, not an independently established fact.
    candidate="conflicting" if len(stances)==2 else "supported" if "entailment" in stances else "contradicted" if "contradiction" in stances else "insufficient_evidence"
    return {"verdict":aggregate(eligible,reviewed_sources,calibrated,source_reviews),"candidate_verdict":candidate,"stance_engine":type(engine).__name__,"evaluated_passages":len(candidates),"reason":"Candidate stance requires source credibility and calibration validation","citations":citations,"review_required":True}
