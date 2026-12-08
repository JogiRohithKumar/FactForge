"""Parse untrusted files in a bounded subprocess (Linux resource limits)."""
import json
import subprocess
import sys
from app.services.documents import Chunk

def parse_isolated(data, kind):
    if kind == "text":
        from app.services.documents import parse_document
        return parse_document(data,kind)
    result = subprocess.run([sys.executable,"-m","app.services.parser_child",kind],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=20,check=True)
    return [Chunk(**item) for item in json.loads(result.stdout)]
