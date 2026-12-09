"""Conservative scope checks; ambiguous evidence is retained for review."""
import re
from datetime import date

def years(text):
    return set(re.findall(r"\b(?:19|20)\d{2}\b",text))

def scope_flags(claim,quote):
    a,b=years(claim),years(quote)
    flags=[]
    if a and b and not a.intersection(b):
        flags.append("different_year_scope")
    if len(b)>1:
        flags.append("multiple_evidence_years")
    if re.search(r"\b(if|might|could|allegedly|fictional|hypothetical)\b",quote,re.I):
        flags.append("qualified_evidence")
    return flags

def components(claim):
    if re.search(r'\b(if|unless|according to|said|claimed|either|neither|because|although|despite|not only)\b|["“”]',claim,re.I):
        return [claim]
    parts=re.split(r";|\s+and\s+(?=(?:the\s+)?[\w-]+(?:\s+[\w-]+){0,3}?\s+(?:is|are|was|were|has|have|gained|released|became|contains|contains|orbits|increased|decreased)\b)",claim,flags=re.I)
    parts=[p.strip() for p in parts]
    return parts if 1<len(parts)<=5 and all(len(p.split())>=3 and not re.match(r"^(?:it|they|he|she|this|that|these|those)\b",p,re.I) for p in parts) else [claim]

def temporal_profile(claim):
    return {"explicit_years":sorted(years(claim)),"future_year":any(int(y)>date.today().year for y in years(claim)),"requires_review":bool(years(claim) or re.search(r"\b(currently|today|latest|now)\b",claim,re.I))}

def numeric_profile(text):
    return sorted(set(re.findall(r"\b\d+(?:\.\d+)?\s*(?:%|percent|million|billion|km|kg)?",text,re.I)))

def proposition_profile(claim,quote):
    return {"claim_numbers":numeric_profile(claim),"evidence_numbers":numeric_profile(quote),
            "claim_years":sorted(years(claim)),"evidence_years":sorted(years(quote)),
            "scope_flags":scope_flags(claim,quote)}

def quantity_pairs(text):
    from decimal import Decimal
    scales={"million":1000000,"billion":1000000000,"thousand":1000}
    pairs=[]
    for m in re.finditer(r"(?<![\w.])(\d+(?:,\d{3})*(?:\.\d+)?)\s*(million|billion|thousand|percent|%|kilograms?|kg|kilometers?|km)(?!\w)",text,re.I):
        n=Decimal(m[1].replace(",",""))
        unit=m[2].lower()
        if unit in scales:
            n*=scales[unit]
            unit="count"
        unit={"percent":"%","kilogram":"kg","kilograms":"kg","kilometer":"km","kilometers":"km"}.get(unit,unit)
        pairs.append((unit,n))
    return pairs

def alignment_flags(claim,quote,stance):
    flags=[]
    if stance=="entailment":
        a,b=quantity_pairs(claim),quantity_pairs(quote)
        if a and not all(pair in b for pair in a):
            flags.append("quantity_not_confirmed")
        if years(claim) and not years(claim).issubset(years(quote)):
            flags.append("claim_year_not_confirmed")
    return flags

def temporal_alignment(claim,quote,as_of=None):
    """Retrieval time is not publication time or the date of the asserted fact."""
    as_of=as_of or date.today()
    relative=bool(re.search(r"\b(currently|today|latest|now|incumbent|current)\b",claim,re.I))
    claim_years=years(claim)
    evidence_years=years(quote)
    flags=[]
    if relative:
        flags.append("current_fact_requires_dated_source_review")
    if any(int(y)>as_of.year for y in claim_years):
        flags.append("future_claim_requires_review")
    if claim_years and evidence_years and not claim_years.intersection(evidence_years):
        flags.append("event_date_mismatch")
    return {"as_of":as_of.isoformat(),"relative_time":relative,"claim_years":sorted(claim_years),"evidence_years":sorted(evidence_years),"flags":flags}
