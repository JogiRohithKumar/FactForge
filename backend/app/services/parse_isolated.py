"""Parse untrusted files in a bounded subprocess (Linux resource limits)."""
import json
import subprocess
import sys
import os
import tempfile
from app.services.documents import Chunk

def parse_isolated(data, kind):
    if kind == "text":
        from app.services.documents import parse_document
        return parse_document(data,kind)
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run([sys.executable,"-m","app.services.parser_child",kind],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=20,check=True,env={"PATH":os.defpath,"HOME":tmp,"LANG":"C.UTF-8","PYTHONPATH":os.path.abspath(os.path.join(os.path.dirname(__file__),"../.."))},cwd=tmp)
    return [Chunk(**item) for item in json.loads(result.stdout)]
