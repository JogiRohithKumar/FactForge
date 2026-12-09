"""Explicit reviewed-source policy; automated NLI alone is not a truth authority."""
from app.services.citation_integrity import source_identity

def aggregate(citations,reviewed_sources=(),calibrated=False,source_reviews=None):
    if not calibrated:
        return "insufficient_evidence"
    approved=set(reviewed_sources)
    if source_reviews is not None:
        approved={url for url in approved if valid_review(source_reviews.get(url))}
    groups={"entailment":set(),"contradiction":set()}
    for c in citations:
        if c.get("integrity_valid") and c.get("url") in approved and c.get("stance") in groups:
            groups[c["stance"]].add(source_reviews[c["url"]]["ownership_group"] if source_reviews is not None else source_identity(c["url"]))
    support,oppose=groups["entailment"],groups["contradiction"]
    if support and oppose: return "conflicting"
    if len(support)>=2: return "supported"
    if len(oppose)>=2: return "contradicted"
    return "insufficient_evidence"

def combine_components(components,checkable=True,temporal_review=None):
    """Components and temporal review must be independently established."""
    if not checkable: return "not_checkable"
    if temporal_review and temporal_review.get("reviewed") is True and temporal_review.get("previously_supported") is True and temporal_review.get("superseded") is True:
        return "outdated"
    if not components: return "insufficient_evidence"
    states=set(components)
    if "conflicting" in states: return "conflicting"
    if states=={"supported"}: return "supported"
    if states=={"contradicted"}: return "contradicted"
    if "supported" in states and states<= {"supported","contradicted","insufficient_evidence"}: return "partially_supported"
    return "insufficient_evidence"

def valid_review(review):
    if not isinstance(review,dict):
        return False
    return all(review.get(k) is True for k in ("publisher_verified","expertise_verified","claim_relevance_verified","independence_verified")) and all(isinstance(review.get(k),str) and review[k].strip() for k in ("ownership_group","reviewer","reviewed_at","rationale"))
