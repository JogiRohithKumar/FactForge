from app.services.citation_integrity import source_profile
from app.services.verdict_policy import aggregate

def test_metadata_is_not_approval():
    p=source_profile({"url":"https://science.nasa.gov/example","content_hash":"abc"})
    assert p["institutional_domain"] and p["transport_https"]
    assert p["credibility"]=="unreviewed"

def test_www_alias_not_independent():
    urls=["https://example.org/a","https://www.example.org/b"]
    citations=[{"url":u,"stance":"entailment","integrity_valid":True} for u in urls]
    assert aggregate(citations,urls,True)=="insufficient_evidence"
