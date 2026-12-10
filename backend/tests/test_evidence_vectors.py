import numpy as np
import pytest
from app.services.evidence_vectors import vector_literal

def test_vector_validation():
    assert len(__import__("json").loads(vector_literal(np.ones(384))))==384
    for invalid in (np.ones(3),np.zeros(384),np.full(384,np.nan)):
        with pytest.raises(ValueError):
            vector_literal(invalid)
