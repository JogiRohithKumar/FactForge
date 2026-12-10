import os
import pytest
from app.services.stance_model import configured_stance_engine
from app.services.verification import verify
from app.services.citation_integrity import digest

@pytest.mark.skipif(not os.getenv("NLI_MODEL_PATH"),reason="Requires local NLI weights")
def test_real_nli():
    engine=configured_stance_engine()
    cases=[
        ("The Earth revolves around the Sun.","The Earth orbits the Sun.","entailment"),
        ("The Earth revolves around the Sun.","The Earth does not orbit the Sun.","contradiction"),
        ("The Earth revolves around the Sun.","The price of bread increased yesterday.","neutral"),
        ("The capital of France is Paris.","Paris is the capital of France.","entailment"),
        ("The capital of France is Paris.","Paris is not the capital of France.","contradiction"),
        ("The capital of France is Paris.","A dog is sleeping on a sofa.","neutral"),
    ]
    raw=engine.nli.raw_predict([(p,h) for p,h,_ in cases])
    print("Raw NLI labels:",[max(s,key=s.get) for s in raw])
    scores=engine.predict([(p,h) for p,h,_ in cases])
    assert [max(s,key=s.get) for s in scores]==[label for _,_,label in cases],scores
    premise,claim,_=cases[0]
    record={"url":"https://example.org/source","status":"retrieved","excerpt":premise,"excerpt_hash":digest(premise),"content_hash":digest(premise)}
    result=verify(claim,[record],engine)
    assert result["candidate_verdict"]=="supported",result
    assert result["citations"][0]["integrity_valid"]
    assert result["verdict"]=="insufficient_evidence"
