import os
import pytest
from app.services.claim_similarity import encoder
from app.services.evidence_retrieval import rank

@pytest.mark.skipif(not os.getenv("CLAIM_ENCODER_PATH"),reason="Local encoder required")
def test_real_evidence_ranking():
    records=[{"url":"https://example.org/a","status":"retrieved","excerpt":"The population of the city grew in 2020."},{"url":"https://example.org/b","status":"retrieved","excerpt":"Chocolate cake requires flour and butter."}]
    result=rank("The city's population increased in 2020.",records,encoder())
    assert result[0]["url"].endswith("/a")
    assert result[0]["semantic_score"]>result[1]["semantic_score"]
