from app.services.verification_scope import components,scope_flags,temporal_profile

def test_components():
    assert components("The sky is blue and the grass is green")==["The sky is blue","the grass is green"]
    assert len(components("If the sky is blue and the grass is green"))==1

def test_scope():
    assert "different_year_scope" in scope_flags("Population in 2020","Population in 2021")
    assert not scope_flags("India gained independence in 1947","India became independent in 1947")
    assert temporal_profile("The current population in 2020")["requires_review"]
