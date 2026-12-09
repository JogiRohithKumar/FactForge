import numpy as np
from app.services.stance_model import RelevanceGatedNLI

def test_unrelated_evidence_abstains():
    class Encoder:
        def encode(self,texts,**kwargs):
            return np.array([[1.,0.],[0.,1.],[1.,0.],[1.,0.]])
    class NLI:
        def raw_predict(self,pairs):
            assert pairs==[("related premise","related claim")]
            return [{"entailment":0.01,"contradiction":0.98,"neutral":0.01}]
    engine=RelevanceGatedNLI(NLI(),Encoder())
    result=engine.predict([("unrelated premise","unrelated claim"),("related premise","related claim")])
    assert result[0]["neutral"]==1
    assert result[1]["contradiction"]==0.98
