import httpx
import numpy as np
from app.services.evidence_retrieval import retrieve,rank,FactCheckProvider

def test_retrieval_and_rank():
    def fetch(url):
        if url.endswith("/bad"):
            raise ValueError()
        return "Population increased in 2020." if url.endswith("/a") else "Unrelated sports news."
    records=retrieve([{"url":"https://example.org/"+p} for p in ("a","b","bad")],fetch)
    assert records[0]["content_hash"]
    assert records[2]["status"]=="unavailable"
    assert rank("Population increased in 2020",records)[0]["url"].endswith("/a")
    class Model:
        def encode(self,texts,normalize_embeddings):
            return np.array([[1.,0.],[1.,0.],[0.,1.]])
    assert rank("Population increased in 2020",records,Model())[0]["semantic_score"]==1

def test_factcheck_provider():
    def respond(request):
        return httpx.Response(200,json={"claims":[{"text":"Claim","claimReview":[{"url":"https://example.org/review","title":"Review"}]}]})
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        hits=FactCheckProvider("test").search("Claim",client)
    assert hits[0].provider=="google_fact_check"
