import pytest
from app.services.documents import parse_document, Chunk
from app.services.claims import extract_candidates

def test_text_mapping_and_deduplication():
    text = "  The population increased in 2020."
    chunks = parse_document((text+"\n"+text).encode(),"text")
    claims = extract_candidates(chunks)
    assert len(claims) == 1
    assert len(claims[0]["occurrences"]) == 2
    span = claims[0]["occurrences"][0]
    assert text[span["start"]:span["end"]] == claims[0]["text"]
    assert claims[0]["years"] == ["2020"]

def test_invalid_pdf():
    with pytest.raises(ValueError):
        parse_document(b"not pdf","pdf")

def test_empty_document():
    with pytest.raises(ValueError):
        parse_document(b"  ","text")
