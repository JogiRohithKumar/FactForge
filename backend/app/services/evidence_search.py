"""Bounded provider adapters. Search snippets are discovery metadata, not proof."""
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit, urlunsplit
import json
import re
import httpx

@dataclass(frozen=True)
class SearchHit:
    url: str
    title: str
    snippet: str
    provider: str
    query: str

def queries_for(claim):
    clean=" ".join(claim.split())[:500]
    words=re.findall(r"\w+",clean)
    compact=" ".join(words[:18])
    return list(dict.fromkeys(q for q in (clean,compact) if q))

def canonical_url(url):
    try:
        p=urlsplit(url)
        if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None:
            return None
        if p.port not in (None,443 if p.scheme=="https" else 80):
            return None
        if any(ord(c)<=32 or ord(c)==127 for c in url) or len(url)>2048:
            return None
        return urlunsplit((p.scheme,p.netloc.lower(),p.path or "/",p.query,""))
    except ValueError:
        return None

def bounded_json(client,url,params,headers=None):
    with client.stream("GET",url,params=params,headers=headers) as response:
        response.raise_for_status()
        data=bytearray()
        for chunk in response.iter_bytes():
            data.extend(chunk)
            if len(data)>1024*1024:
                raise ValueError("Search response too large")
    return json.loads(data)

class SearxProvider:
    name="searxng"
    def __init__(self,endpoint):
        self.endpoint=endpoint.rstrip("/")+"/search"
    def search(self,query,client):
        data=bounded_json(client,self.endpoint,{"q":query,"format":"json"})
        return [SearchHit(str(r.get("url","")),str(r.get("title",""))[:500],str(r.get("content",""))[:2000],self.name,query) for r in data.get("results",[])[:10]]

class BraveProvider:
    name="brave"
    def __init__(self,key):
        self.key=key
    def search(self,query,client):
        data=bounded_json(client,"https://api.search.brave.com/res/v1/web/search",{"q":query,"count":10},{"X-Subscription-Token":self.key})
        return [SearchHit(str(r.get("url","")),str(r.get("title",""))[:500],str(r.get("description",""))[:2000],self.name,query) for r in data.get("web",{}).get("results",[])[:10]]

def discover(claim,providers,client=None):
    if not providers:
        return {"hits":[],"runs":[],"status":"not_configured"}
    own=client is None
    client=client or httpx.Client(timeout=8,follow_redirects=False,trust_env=False)
    tasks=[(p,q) for p in providers[:3] for q in queries_for(claim)]
    def run(task):
        p,q=task
        try:
            return p.search(q,client),{"provider":p.name,"query":q,"status":"ok"}
        except Exception:
            return [],{"provider":p.name,"query":q,"status":"failed"}
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(run,tasks))
    finally:
        if own:
            client.close()
    hits={}
    runs=[]
    for found,record in results:
        runs.append(record)
        for hit in found:
            url=canonical_url(hit.url)
            if not url:
                continue
            entry=hits.setdefault(url,{"url":url,"title":hit.title,"snippet":hit.snippet,"discovery":[]})
            provenance={"provider":hit.provider,"query":hit.query}
            if provenance not in entry["discovery"]:
                entry["discovery"].append(provenance)
    return {"hits":list(hits.values())[:30],"runs":runs,"status":"ok" if all(r["status"]=="ok" for r in runs) else "partial" if any(r["status"]=="ok" for r in runs) else "failed"}
