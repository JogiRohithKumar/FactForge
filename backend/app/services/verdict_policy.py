"""Explicit reviewed-source policy; automated NLI alone is not a truth authority."""
from app.services.citation_integrity import source_identity

def aggregate(citations,reviewed_sources=(),calibrated=False):
    if not calibrated:
        return "insufficient_evidence"
    approved=set(reviewed_sources)
    groups={"entailment":set(),"contradiction":set()}
    for c in citations:
        if c.get("integrity_valid") and c.get("url") in approved and c.get("stance") in groups:
            groups[c["stance"]].add(source_identity(c["url"]))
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
