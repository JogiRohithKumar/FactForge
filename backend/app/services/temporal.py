"""Conservative numeric conflicts: same explicit subject, unit and year."""
import re
from decimal import Decimal
from collections import defaultdict

PATTERN = re.compile(r"^(?P<subject>.+?)\s+(?:was|were|is|are)\s+(?P<value>\d[\d,]*(?:\.\d+)?)\s*(?P<scale>million|billion|thousand)?\s*(?P<unit>%|people|dollars)?\s+in\s+(?P<year>(?:19|20)\d{2})[.!]?$",re.I)
SCALES={"":1,"thousand":1000,"million":1000000,"billion":1000000000}

def compare_temporal(claims):
    groups=defaultdict(list)
    for c in claims:
        m=PATTERN.fullmatch(c["text"])
        if not m:
            continue
        subject=m["subject"].casefold().strip()
        if re.search(r"\b(if|forecast|projected|estimated|expected|approximately|about|not)\b",subject):
            continue
        value=Decimal(m["value"].replace(",",""))*SCALES[(m["scale"] or "").lower()]
        groups[(subject,(m["unit"] or "").lower(),m["year"])].append((c,value))
    for group in groups.values():
        if len({v for _,v in group})>1:
            for claim,_ in group:
                claim["temporal_flags"].append("same_year_value_conflict_candidate")
