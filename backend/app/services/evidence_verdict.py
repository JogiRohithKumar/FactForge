"""Conservative evidence gate. Relevance alone cannot establish truth."""

def evidence_assessment(records):
    usable=[r for r in records if r.get("status")=="retrieved" and r.get("excerpt") and r.get("content_hash") and r.get("url")]
    return {"verdict":"insufficient_evidence","reason":"No validated entailment or contradiction assessment is available" if usable else "No retrieved source content is available","source_count":len(usable),"citations":[]}
