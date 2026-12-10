from app.services.verdict_policy import aggregate,valid_review

def review(group):
    return dict(publisher_verified=True,expertise_verified=True,claim_relevance_verified=True,independence_verified=True,ownership_group=group,reviewer="test reviewer",reviewed_at="2026-01-01",rationale="Synthetic policy fixture")

def test_ownership_and_review_gate():
    urls=["https://example.org/a","https://example.net/b"]
    citations=[dict(url=u,stance="entailment",integrity_valid=True) for u in urls]
    reviews={u:review("same publisher") for u in urls}
    assert aggregate(citations,urls,True,reviews)=="insufficient_evidence"
    reviews[urls[1]]=review("different publisher")
    assert aggregate(citations,urls,True,reviews)=="supported"
    reviews[urls[1]]["expertise_verified"]=False
    assert aggregate(citations,urls,True,reviews)=="insufficient_evidence"
    assert not valid_review({"publisher_verified":True})
