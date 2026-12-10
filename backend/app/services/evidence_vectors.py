import json
import numpy as np
from sqlalchemy import text

def vector_literal(vector):
    values=np.asarray(vector,dtype=float)
    if values.shape!=(384,) or not np.isfinite(values).all() or not np.linalg.norm(values):
        raise ValueError("Invalid embedding")
    return json.dumps(values.tolist())

def store_vectors(db,run_id,records,model,claim):
    if db.bind.dialect.name!="postgresql" or not records:
        return []
    vectors=model.encode([claim]+[r["excerpt"] for r in records],normalize_embeddings=True)
    for record,vector in zip(records,vectors[1:]):
        db.execute(text("INSERT INTO evidence_vectors(run_id,url,embedding) VALUES (:id,:url,CAST(:v AS vector)) ON CONFLICT (run_id,url) DO UPDATE SET embedding=EXCLUDED.embedding"),{"id":run_id,"url":record["url"],"v":vector_literal(vector)})
    return [dict(row) for row in db.execute(text("SELECT url, 1-(embedding <=> CAST(:v AS vector)) AS similarity FROM evidence_vectors WHERE run_id=:id ORDER BY embedding <=> CAST(:v AS vector) LIMIT 20"),{"id":run_id,"v":vector_literal(vectors[0])}).mappings()]
