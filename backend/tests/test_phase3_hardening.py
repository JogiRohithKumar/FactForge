from io import BytesIO
from docx import Document
from app.services.parse_isolated import parse_isolated
from app.services.claims import extract_candidates
from app.services.documents import Chunk
from app.services.temporal import compare_temporal

def test_isolated_docx():
    doc=Document()
    doc.add_paragraph("The population increased in 2020.")
    buf=BytesIO()
    doc.save(buf)
    assert parse_isolated(buf.getvalue(),"docx")[0].locator=="paragraph:1"

def test_conditional_not_split():
    claims=extract_candidates([Chunk("If the population increased in 2020; the economy was strong in 2021.","line:1")])
    assert len(claims)==1

def test_equivalent_scales_and_different_years():
    claims=extract_candidates([Chunk("The population was 1 million in 2020. The population was 1000000 in 2020. The population was 2 million in 2021.","line:1")])
    compare_temporal(claims)
    assert all("same_year_value_conflict_candidate" not in c["temporal_flags"] for c in claims)
