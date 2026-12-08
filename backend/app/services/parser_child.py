import sys
import json
from dataclasses import asdict

def main():
    import resource
    resource.setrlimit(resource.RLIMIT_CPU,(10,10))
    resource.setrlimit(resource.RLIMIT_AS,(768*1024*1024,768*1024*1024))
    from app.services.documents import parse_document, MAX_BYTES
    data=sys.stdin.buffer.read(MAX_BYTES+1)
    print(json.dumps([asdict(c) for c in parse_document(data,sys.argv[1])]))

if __name__=="__main__":
    main()
