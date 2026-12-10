import httpx
from app.services.evidence_search import SearxProvider, BraveProvider, discover, canonical_url

def test_parallel_discovery_and_provenance():
    def respond(request):
        if request.url.host=="search.test":
            return httpx.Response(200,json={"results":[{"url":"https://example.org/a#part","title":"Report","content":"A report"}]})
        return httpx.Response(200,json={"web":{"results":[{"url":"https://example.org/a","title":"Report"}]}})
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        result=discover("Population increased in 2020.",[SearxProvider("https://search.test"),BraveProvider("test")],client)
    assert result["status"]=="ok"
    assert len(result["hits"])==1
    assert {p["provider"] for p in result["hits"][0]["discovery"]}=={"searxng","brave"}

def test_partial_failure():
    def respond(request):
        return httpx.Response(503) if request.url.host=="search.test" else httpx.Response(200,json={"web":{"results":[]}})
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        assert discover("A claim",[SearxProvider("https://search.test"),BraveProvider("test")],client)["status"]=="partial"

def test_url_and_unconfigured():
    assert canonical_url("file:///etc/passwd") is None
    assert canonical_url("https://user:pass@example.org/") is None
    assert discover("A claim",[])["status"]=="not_configured"
