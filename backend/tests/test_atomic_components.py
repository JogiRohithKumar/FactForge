from app.services.verification_scope import components

def test_independent_real_fact_clauses():
    assert components("India gained independence in 1947; Python was released in 1991")==["India gained independence in 1947","Python was released in 1991"]

def test_no_unsafe_context_split():
    for claim in ["If India gained independence in 1947; Python was released in 1991","Earth orbits the Sun; it has one moon","Either Earth orbits the Sun or Mars is larger"]:
        assert components(claim)==[claim]
