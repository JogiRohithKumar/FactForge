from app.services.verification_scope import alignment_flags,quantity_pairs

def test_equivalent_quantities():
    assert quantity_pairs("2 million")==quantity_pairs("2000 thousand")
    assert quantity_pairs("15 percent")==quantity_pairs("15%")

def test_mismatched_units_and_dates():
    assert "quantity_not_confirmed" in alignment_flags("The distance is 15 km","The mass is 15 kg","entailment")
    assert "claim_year_not_confirmed" in alignment_flags("Python was released in 1991","Python was released publicly","entailment")

def test_real_fact_numeric_mismatch():
    assert "quantity_not_confirmed" in alignment_flags("Water covers 90 percent of Earth","Water covers 71 percent of Earth","entailment")
    assert not alignment_flags("Water covers 71 percent of Earth","Water covers 71% of Earth","entailment")
