"""Flag comparable explicit year/value statements for human review."""
import re
from collections import defaultdict

PATTERN = re.compile(r"^(?P<subject>.+?)\s+(?:was|were|is|are)\s+(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>%|million|billion|people|dollars)?\s+in\s+(?P<year>(?:19|20)\d{2})[.!]?$",re.I)

def compare_temporal(claims):
    groups = defaultdict(list)
    for c in claims:
        m = PATTERN.fullmatch(c["text"])
        if m:
            groups[(m["subject"].casefold().strip(), (m["unit"] or "").casefold(), m["year"])].append((c,float(m["value"])))
    for group in groups.values():
        if len({value for _,value in group})>1:
            for claim,_ in group:
                claim["temporal_flags"].append("same_year_value_conflict_candidate")
