import pytest
from app.services.stance_model import RelevanceGatedNLI

def test_reuse_raw_scores():
    class Encoder:
        def encode(self,texts,normalize_embeddings):
            return [[1,0],[1,0],[1,0],[0,1]]
    class NLI:
        def raw_predict(self,pairs):
            raise AssertionError("Duplicate inference")
    engine=RelevanceGatedNLI(NLI(),Encoder())
    raw=[{"entailment":0.9,"contradiction":0.05,"neutral":0.05}]*2
    assert engine.predict([("a","a"),("a","b")],raw_scores=raw)==[raw[0],{"entailment":0.0,"contradiction":0.0,"neutral":1.0}]
    with pytest.raises(ValueError):
        engine.predict([("a","a")],raw_scores=[])
