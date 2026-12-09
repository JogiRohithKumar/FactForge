import hashlib
from urllib.parse import urlsplit

def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def validate_citation(citation,record):
    try:
        offset=citation["excerpt_offset"]
        quote=citation["quote"]
        return (type(offset) is int and offset>=0 and bool(quote.strip())
            and record["status"]=="retrieved"
            and citation["url"]==record["url"]
            and citation["content_hash"]==record["content_hash"]
            and record["excerpt_hash"]==digest(record["excerpt"])
            and record["excerpt"][offset:offset+len(quote)]==quote
            and citation["quote_hash"]==digest(quote))
    except (KeyError,TypeError,AttributeError):
        return False

def source_identity(url):
    host=urlsplit(url).hostname or ""
    return host.lower().removeprefix("www.")

def source_profile(record):
    # Domain type is descriptive metadata, never proof of reliability.
    host=source_identity(record["url"])
    institutional=host.endswith((".gov",".gov.in",".edu",".ac.uk",".ac.in",".mil"))
    return {"host":host,"institutional_domain":institutional,"credibility":"unreviewed",
            "transport_https":urlsplit(record["url"]).scheme=="https",
            "retrieved_at":record.get("retrieved_at"),
            "content_fingerprint":record.get("content_hash"),
            "review_requirements":["publisher_identity","claim_specific_expertise","primary_source","independent_corroboration"]}
