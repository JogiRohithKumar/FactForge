from app.services.verification_scope import proposition_profile

def test_numeric_scope():
    p=proposition_profile("Revenue was 10 million in 2020","Revenue was 12 million in 2021")
    assert "different_year_scope" in p["scope_flags"]
    assert "10 million" in p["claim_numbers"]
    assert "12 million" in p["evidence_numbers"]
