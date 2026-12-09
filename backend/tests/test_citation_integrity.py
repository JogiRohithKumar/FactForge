from app.services.citation_integrity import digest,validate_citation

def test_integrity_and_tampering():
    record={"url":"https://example.org","status":"retrieved","excerpt":"A verified excerpt","content_hash":"a"*64,"excerpt_hash":digest("A verified excerpt")}
    citation={"url":record["url"],"content_hash":record["content_hash"],"quote":"verified","excerpt_offset":2,"quote_hash":digest("verified")}
    assert validate_citation(citation,record)
    for key,value in [("quote","invented"),("excerpt_offset",3),("url","https://other.org"),("quote_hash","bad")]:
        assert not validate_citation(dict(citation,**{key:value}),record)
    assert not validate_citation(citation,dict(record,excerpt="A verified excerpt altered"))
