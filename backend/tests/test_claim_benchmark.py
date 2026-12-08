"""Small curated regression corpus, not a real-world accuracy benchmark."""
import pytest
from app.services.claims import extract_candidates
from app.services.documents import Chunk
from app.services.temporal import compare_temporal

@pytest.mark.parametrize("text,count",[
    ("The city population increased in 2020; the economy decreased in 2021.",2),
    ("If the population increased in 2020; the economy was strong in 2021.",1),
    ("The city population increased in 2020.",1),
])
def test_clause_regression(text,count):
    claims=extract_candidates([Chunk(text,"line:1")])
    assert len(claims)==count
    for claim in claims:
        for span in claim["occurrences"]:
            assert text[span["start"]:span["end"]]==claim["text"]

@pytest.mark.parametrize("text,conflict",[
    ("The population was 1 million in 2020. The population was 1000000 in 2020.",False),
    ("The population was 1 million in 2020. The population was 2 million in 2020.",True),
    ("The population was 1 million in 2020. The population was 2 million in 2021.",False),
    ("The population was 1 million people in 2020. The population was 2 million dollars in 2020.",False),
])
def test_temporal_regression(text,conflict):
    claims=extract_candidates([Chunk(text,"line:1")])
    compare_temporal(claims)
    assert any("same_year_value_conflict_candidate" in c["temporal_flags"] for c in claims)==conflict
