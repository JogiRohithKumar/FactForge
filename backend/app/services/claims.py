"""Conservative rule-based claim candidates and lexical similarity suggestions."""
import re
import hashlib
from datetime import date
from app.services.documents import Chunk

def extract_candidates(chunks: list[Chunk]) -> list[dict]:
    claims = {}
    # Split only explicit independent clauses with a repeated subject and finite verb.
    boundary = re.compile(r";|\s+and\s+(?=(?:the\s+)?[\w-]+(?:\s+[\w-]+){0,3}?\s+(?:is|are|was|were|has|have|had|increased|decreased|reported)\b)", re.I)
    for chunk in chunks:
        for sentence in re.finditer(r"[^.!?\n]+(?:[.!?]+|$)", chunk.text):
            raw = sentence.group()
            starts = [0]
            ends = []
            for sep in boundary.finditer(raw):
                # Avoid splitting reported speech, conditions and quotations.
                if re.search(r"\b(if|unless|said|claimed|reported that|according to)\b|[\"“”]", raw, re.I):
                    continue
                ends.append(sep.start())
                starts.append(sep.end())
            ends.append(len(raw))
            for a,b in zip(starts,ends):
                part = raw[a:b]
                text = part.strip()
                if len(text.split()) < 4:
                    continue
                start = sentence.start()+a+len(part)-len(part.lstrip())
                normalized = " ".join(text.casefold().split())
                key = hashlib.sha256(normalized.encode()).hexdigest()
                occurrence = {"locator":chunk.locator,"start":start,"end":start+len(text)}
                if key in claims:
                    claims[key]["occurrences"].append(occurrence)
                    continue
                years = sorted(set(re.findall(r"\b(?:19|20)\d{2}\b",text)))
                score = 0.2 + 0.25*bool(re.search(r"\d",text)) + 0.2*bool(years) + 0.2*bool(re.search(r"\b(is|are|was|were|has|have|reported|increased|decreased)\b",text,re.I))
                if text.endswith("?"):
                    score *= 0.2
                flags = ["future_year_mentioned"] if any(int(y)>date.today().year for y in years) else []
                if len(years)>1:
                    flags.append("multiple_years_require_review")
                claims[key] = {"id":key,"text":text,"checkworthiness_heuristic":round(score,2),"years":years,"temporal_flags":flags,"occurrences":[occurrence],"similar_candidates":[]}
                if len(claims)>=500:
                    break
            if len(claims)>=500:
                break
        if len(claims)>=500:
            break
    result = list(claims.values())
    tokens = [set(re.findall(r"\w+",c["text"].casefold())) for c in result]
    for i,left in enumerate(tokens):
        for j in range(i+1,len(tokens)):
            right = tokens[j]
            similarity = len(left & right)/max(1,len(left | right))
            if similarity>=0.8:
                result[i]["similar_candidates"].append(result[j]["id"])
                result[j]["similar_candidates"].append(result[i]["id"])
    return result
