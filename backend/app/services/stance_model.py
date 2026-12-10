"""Optional local NLI model. Never download weights at request time."""
import os
from functools import lru_cache

class LocalNLI:
    def __init__(self,path):
        from transformers import AutoTokenizer,AutoModelForSequenceClassification
        self.tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
        self.model=AutoModelForSequenceClassification.from_pretrained(path,local_files_only=True,trust_remote_code=False,use_safetensors=True).eval()
        self.labels={int(i):str(label).lower() for i,label in self.model.config.id2label.items()}
        if set(self.labels.values())!={"entailment","contradiction","neutral"}:
            raise ValueError("NLI model must expose explicit stance labels")

    def raw_predict(self,pairs):
        import torch
        results=[]
        for start in range(0,len(pairs),8):
            batch=pairs[start:start+8]
            inputs=self.tokenizer([p[0] for p in batch],[p[1] for p in batch],padding=True,truncation="only_first",max_length=512,return_tensors="pt")
            with torch.inference_mode():
                scores=self.model(**inputs).logits.softmax(dim=-1).tolist()
            results.extend({self.labels[i]:v for i,v in enumerate(row)} for row in scores)
        return results

class RelevanceGatedNLI:
    """Abstain on unrelated passages; thresholds are provisional, not calibrated."""
    def __init__(self,nli,encoder,minimum_similarity=0.35):
        self.nli=nli
        self.encoder=encoder
        self.minimum_similarity=minimum_similarity

    def predict(self,pairs,raw_scores=None):
        if raw_scores is not None and len(raw_scores)!=len(pairs):
            raise ValueError("Raw score count mismatch")
        if not pairs:
            return []
        import numpy as np
        vectors=np.asarray(self.encoder.encode([text for pair in pairs for text in pair],normalize_embeddings=True))
        similarities=np.sum(vectors[::2]*vectors[1::2],axis=1)
        admitted=[i for i,s in enumerate(similarities) if np.isfinite(s) and s>=self.minimum_similarity]
        results=[{"entailment":0.0,"contradiction":0.0,"neutral":1.0} for _ in pairs]
        if admitted:
            scores=([raw_scores[i] for i in admitted] if raw_scores is not None
                    else self.nli.raw_predict([pairs[i] for i in admitted]))
            for i,score in zip(admitted,scores):
                results[i]=score
        return results

@lru_cache(maxsize=1)
def configured_stance_engine():
    path=os.getenv("NLI_MODEL_PATH")
    if not path or not os.getenv("CLAIM_ENCODER_PATH"):
        return None
    from app.services.claim_similarity import encoder
    return RelevanceGatedNLI(LocalNLI(path),encoder())
