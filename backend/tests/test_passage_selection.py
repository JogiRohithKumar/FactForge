from app.services.verification import passages,relevance,verify
from app.services.citation_integrity import digest

def test_sentence_offsets():
    text="India gained independence in 1947. The republic was established in 1950."
    record={"url":"https://example.org","status":"retrieved","excerpt":text,"content_hash":digest(text),"excerpt_hash":digest(text)}
    parts=passages(record)
    assert len(parts)==2
    assert all(text[i:i+len(q)]==q for i,q in parts)
    assert relevance("India gained independence in 1947",parts[0][1])>relevance("India gained independence in 1947",parts[1][1])

def test_unrelated_contradiction_abstains():
    text="The company seized control of regions."
    record={"url":"https://example.org","status":"retrieved","excerpt":text,"content_hash":digest(text),"excerpt_hash":digest(text)}
    class Engine:
        def predict(self,pairs):
            return [{"entailment":0.01,"contradiction":0.98,"neutral":0.01} for _ in pairs]
    result=verify("India gained independence in 1947",[record],Engine())
    assert result["candidate_verdict"]=="insufficient_evidence"
    assert "weak_proposition_alignment" in result["citations"][0]["scope_flags"]
