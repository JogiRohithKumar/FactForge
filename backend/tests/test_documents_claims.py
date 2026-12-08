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


def test_independent_clause_mapping():
    text = "The population increased in 2020; the economy decreased in 2021."
    claims = extract_candidates([Chunk(text,"line:1")])
    assert len(claims)==2
    for claim in claims:
        span=claim["occurrences"][0]
        assert text[span["start"]:span["end"]]==claim["text"]

def test_docx_table():
    from docx import Document
    from io import BytesIO
    doc=Document()
    doc.add_paragraph("The population increased in 2020.")
    doc.add_table(rows=1,cols=1).cell(0,0).text="Recorded population"
    out=BytesIO()
    doc.save(out)
    chunks=parse_document(out.getvalue(),"docx")
    assert [c.locator for c in chunks]==["paragraph:1","table:1:row:1"]
