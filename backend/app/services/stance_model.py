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

    def predict(self,pairs):
        import torch
        results=[]
        for start in range(0,len(pairs),8):
            batch=pairs[start:start+8]
            inputs=self.tokenizer([p[0] for p in batch],[p[1] for p in batch],padding=True,truncation="only_first",max_length=512,return_tensors="pt")
            with torch.inference_mode():
                scores=self.model(**inputs).logits.softmax(dim=-1).tolist()
            results.extend({self.labels[i]:v for i,v in enumerate(row)} for row in scores)
        return results

@lru_cache(maxsize=1)
def configured_stance_engine():
    path=os.getenv("NLI_MODEL_PATH")
    return LocalNLI(path) if path else None
