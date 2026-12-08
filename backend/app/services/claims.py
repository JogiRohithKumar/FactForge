"""Deterministic candidate extraction baseline; not a truth classifier."""
import re
import hashlib
from app.services.documents import Chunk

def extract_candidates(chunks: list[Chunk]) -> list[dict]:
    claims = {}
    for chunk in chunks:
        for match in re.finditer(r"[^.!?\n]+(?:[.!?]+|$)", chunk.text):
            raw = match.group()
            text = raw.strip()
            if len(text.split()) < 4:
                continue
            start = match.start() + len(raw) - len(raw.lstrip())
            normalized = " ".join(re.findall(r"\w+", text.casefold()))
            key = hashlib.sha256(normalized.encode()).hexdigest()
            occurrence = {"locator":chunk.locator,"start":start,"end":start+len(text)}
            if key in claims:
                claims[key]["occurrences"].append(occurrence)
                continue
            years = re.findall(r"\b(?:19|20)\d{2}\b", text)
            score = 0.3 + (0.3 if re.search(r"\d",text) else 0) + (0.2 if years else 0)
            claims[key] = {"id":key,"text":text,"checkworthiness_heuristic":round(score,2),
                           "years":sorted(set(years)),"occurrences":[occurrence]}
    return list(claims.values())
