from app.services.evidence_verdict import evidence_assessment

def test_relevance_is_not_verification():
    record={"status":"retrieved","excerpt":"Earth orbits the Sun","content_hash":"a"*64,"url":"https://example.org","relevance_score":1.0}
    result=evidence_assessment([record])
    assert result["verdict"]=="insufficient_evidence"
    assert result["source_count"]==1
    assert result["citations"]==[]

def test_missing_content():
    assert evidence_assessment([{"status":"unavailable"}])["source_count"]==0
