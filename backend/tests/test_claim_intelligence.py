import numpy as np
from app.services.claim_similarity import semantic_candidates
from app.services.temporal import compare_temporal
from app.services.claims import extract_candidates
from app.services.documents import Chunk

def test_semantic_ranking():
    class Encoder:
        def encode(self,texts,normalize_embeddings):
            return np.array([[1.,0.],[1.,0.],[0.,1.]])
    claims=[{"id":str(i),"text":str(i)} for i in range(3)]
    semantic_candidates(claims,Encoder())
    assert claims[0]["semantic_candidates"][0]["id"]=="1"
    assert claims[2]["semantic_candidates"]==[]

def test_temporal_conflict():
    claims=extract_candidates([Chunk("The population was 10 million in 2020. The population was 20 million in 2020.","line:1")])
    compare_temporal(claims)
    assert len(claims)==2
    assert all("same_year_value_conflict_candidate" in c["temporal_flags"] for c in claims)
