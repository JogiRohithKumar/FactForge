from datetime import date
from app.services.verification_scope import temporal_alignment

def test_historical_event_alignment():
    assert not temporal_alignment("India gained independence in 1947","India gained independence in 1947",date(2026,12,9))["flags"]
    assert "event_date_mismatch" in temporal_alignment("India gained independence in 1947","India became a republic in 1950")["flags"]

def test_current_and_future_claims():
    assert "current_fact_requires_dated_source_review" in temporal_alignment("The current population is 2 million","The population was 2 million in 2020")["flags"]
    assert "future_claim_requires_review" in temporal_alignment("Revenue will double in 2028","Revenue will double in 2028",date(2026,12,9))["flags"]
