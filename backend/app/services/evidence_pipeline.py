import os
import json
from app.services.evidence_search import discover,SearxProvider,BraveProvider
from app.services.evidence_retrieval import FactCheckProvider,retrieve,rank
from app.services.claim_similarity import encoder

def configured_providers():
    providers=[]
    for env,cls in (("SEARXNG_URL",SearxProvider),("BRAVE_SEARCH_KEY",BraveProvider),("FACT_CHECK_API_KEY",FactCheckProvider)):
        if os.getenv(env):
            providers.append(cls(os.environ[env]))
    return providers

def pipeline(claim,providers=None,model=None):
    discovery=discover(claim,configured_providers() if providers is None else providers)
    records=retrieve(discovery["hits"])
    if model is None and os.getenv("CLAIM_ENCODER_PATH"):
        model=encoder()
    return {"search_status":discovery["status"],"search_runs":discovery["runs"],"records":records,"ranked":rank(claim,records,model)}
