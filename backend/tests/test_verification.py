import pytest
from app.services.citation_integrity import digest
from app.services.verification import verify

class Engine:
    def __init__(self,labels): self.labels=labels
    def predict(self,pairs):
        return [{k:0.98 if k==label else 0.01 for k in ("entailment","contradiction","neutral")} for label in self.labels]

def record(i):
    return {"url":f"https://example.org/{i}","status":"retrieved","excerpt":"Evidence text","content_hash":"a"*64,"excerpt_hash":digest("Evidence text")}

@pytest.mark.parametrize("labels,expected",[ (["entailment"],"supported"),(["contradiction"],"contradicted"),(["neutral"],"insufficient_evidence"),(["entailment","contradiction"],"conflicting")])
def test_candidate_stances(labels,expected):
    result=verify("Claim",[record(i) for i in range(len(labels))],Engine(labels))
    assert result["candidate_verdict"]==expected
    assert result["verdict"]=="insufficient_evidence"
    assert all(c["quote"]=="Evidence text" and c["excerpt_offset"]==0 for c in result["citations"])

def test_missing_engine():
    assert verify("Claim",[record(0)])["verdict"]=="insufficient_evidence"
