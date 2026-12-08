import os
import pytest
from app.services.claim_similarity import semantic_candidates

@pytest.mark.skipif(not os.getenv("CLAIM_ENCODER_PATH"),reason="Local encoder not provisioned")
def test_real_encoder():
    claims=[{"id":"a","text":"The city population increased in 2020."},{"id":"b","text":"The city's population grew in 2020."},{"id":"c","text":"A recipe for chocolate cake."}]
    semantic_candidates(claims)
    assert any(c["id"]=="b" for c in claims[0]["semantic_candidates"])
    assert all(c["id"]!="c" for c in claims[0]["semantic_candidates"])
