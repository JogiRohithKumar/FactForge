"""Retrieve bounded evidence excerpts; relevance is not a truth verdict."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import re
from app.services.scraper import extract_text_from_url
from app.services.evidence_search import bounded_json, canonical_url, SearchHit

class FactCheckProvider:
    name="google_fact_check"
    def __init__(self,key):
        self.key=key
    def search(self,query,client):
        data=bounded_json(client,"https://factchecktools.googleapis.com/v1alpha1/claims:search",{"query":query,"key":self.key,"pageSize":10})
        return [SearchHit(str(review.get("url","")),str(review.get("title",""))[:500],str(claim.get("text",""))[:2000],self.name,query)
                for claim in data.get("claims",[])[:10] for review in claim.get("claimReview",[])[:3]]

def retrieve(hits,fetch=extract_text_from_url):
    def one(hit):
        record=dict(hit)
        record["retrieved_at"]=datetime.now(timezone.utc).isoformat()
        try:
            url=canonical_url(hit["url"])
            if not url:
                raise ValueError("Invalid URL")
            content=fetch(url)
            if not content.strip():
                raise ValueError("Empty content")
            record.update(status="retrieved",content_hash=hashlib.sha256(content.encode()).hexdigest(),excerpt=content[:12000],excerpt_hash=hashlib.sha256(content[:12000].encode()).hexdigest())
        except Exception:
            record.update(status="unavailable",content_hash=None,excerpt="")
        return record
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(one,hits[:20]))

def rank(claim,records,model=None):
    terms=set(re.findall(r"\w+",claim.casefold()))
    available=[dict(r) for r in records if r["status"]=="retrieved"]
    if model is not None and available:
        vectors=model.encode([claim]+[r["excerpt"] for r in available],normalize_embeddings=True)
        semantic=[float(vectors[0] @ v) for v in vectors[1:]]
    else:
        semantic=[None]*len(available)
    for record,score in zip(available,semantic):
        words=set(re.findall(r"\w+",record["excerpt"].casefold()))
        lexical=len(terms & words)/max(1,len(terms))
        record.update(lexical_score=lexical,semantic_score=score,relevance_score=lexical if score is None else .4*lexical+.6*max(0,min(1,score)))
    return sorted(available,key=lambda r:(-r["relevance_score"],r["url"]))
