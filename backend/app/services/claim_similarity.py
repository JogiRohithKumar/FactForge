"""Optional semantic candidate ranking; never merge claims automatically."""
import os
from functools import lru_cache
import numpy as np

@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(os.environ["CLAIM_ENCODER_PATH"], local_files_only=True, trust_remote_code=False)

def semantic_candidates(claims, model=None):
    if not claims:
        return
    if model is None and not os.getenv("CLAIM_ENCODER_PATH"):
        return
    vectors = np.asarray((model or encoder()).encode([c["text"] for c in claims], normalize_embeddings=True))
    scores = vectors @ vectors.T
    for i, claim in enumerate(claims):
        ranked = sorted((j for j in range(len(claims)) if j != i and scores[i,j]>=0.85), key=lambda j:float(scores[i,j]), reverse=True)[:5]
        claim["semantic_candidates"] = [{"id":claims[j]["id"],"similarity":round(float(scores[i,j]),4)} for j in ranked]
