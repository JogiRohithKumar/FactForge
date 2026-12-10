from pathlib import Path
import sys
from huggingface_hub import snapshot_download

root=Path(sys.argv[1] if len(sys.argv)>1 else "models").resolve()
for model,revision,name in [
    ("sentence-transformers/all-MiniLM-L6-v2","c9745ed1d9f207416be6d2e6f8de32d1f16199bf","encoder"),
    ("cross-encoder/nli-deberta-v3-small","fa2804872c3b4bd748f38c0185cc85775361e735","nli"),
]:
    snapshot_download(model,revision=revision,local_dir=root/name,allow_patterns=["*.json","*.txt","*.model","*.safetensors"])
